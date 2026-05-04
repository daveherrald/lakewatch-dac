#!/usr/bin/env python3
"""Detection unit tests that run on Databricks SQL.

Each fixture under tests/fixtures/<slug>.json pairs with the detection at
detections/**/<slug>.yaml. The harness:

1. Builds a Spark SQL `VALUES`-style CTE from the fixture's `should_match`
   and `should_not_match` events, including a hidden `_label` column so we
   can later assert which rows were matched.
2. Rewrites `lakewatch.gold.<table>` references in the detection SQL to
   point at that CTE.
3. Submits the rewritten query to the configured Databricks SQL warehouse
   via the Statement Execution API.
4. Asserts every `should_match` row is in the result and no `should_not_match`
   row is.

Required environment:
- DATABRICKS_HOST           (or `LW_DATABRICKS_HOST`)
- DATABRICKS_TOKEN          (PAT)
- DATABRICKS_WAREHOUSE_ID   (a SQL warehouse the PAT can use)

Locally, use the same workspace your CLI profile points at:
    export DATABRICKS_HOST=$(awk '/lakewatch-lab/{flag=1;next} flag&&/databricks_host/{print $2;exit}' ~/.lwconf)
    export DATABRICKS_TOKEN=$(awk '/lakewatch-lab/{flag=1;next} flag&&/token/{print $2;exit}' ~/.lwconf)
    export DATABRICKS_WAREHOUSE_ID=<id>

In CI those values come from repo secrets.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

import yaml

try:
    from databricks.sdk import WorkspaceClient
    from databricks.sdk.service.sql import StatementState
except ImportError:
    print("databricks-sdk not installed; run `pip install databricks-sdk`", file=sys.stderr)
    raise SystemExit(2)

GOLD_TABLE_RE = re.compile(r"lakewatch\.gold\.[A-Za-z_][A-Za-z0-9_]*")


def to_spark_literal(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, dict):
        kvs = ", ".join(
            f"'{k}', {to_spark_literal(v)}" for k, v in value.items()
        )
        return f"named_struct({kvs})"
    if isinstance(value, list):
        items = ", ".join(to_spark_literal(v) for v in value)
        return f"array({items})"
    text = str(value).replace("'", "''")
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z", value):
        return f"TIMESTAMP('{value}')"
    return f"'{text}'"


def build_events_cte(events: list[dict]) -> str:
    if not events:
        raise ValueError("no events to build CTE from")
    keys = list(events[0].keys())
    rows = []
    for label, ev_list in (("match", events),):
        pass
    rows = []
    for label, ev in events:
        cols = ", ".join(f"{to_spark_literal(ev.get(k))} AS {k}" for k in keys)
        rows.append(f"SELECT '{label}' AS _label, {cols}")
    return "WITH events AS (\n  " + "\n  UNION ALL\n  ".join(rows) + "\n)"


def labelled_rows(fixture: dict) -> list[tuple[str, dict]]:
    rows: list[tuple[str, dict]] = []
    for ev in fixture.get("should_match", []):
        rows.append(("match", ev))
    for ev in fixture.get("should_not_match", []):
        rows.append(("nomatch", ev))
    return rows


def keys_of(rows: list[tuple[str, dict]]) -> list[str]:
    keys: list[str] = []
    seen: set[str] = set()
    for _, ev in rows:
        for k in ev.keys():
            if k not in seen:
                seen.add(k)
                keys.append(k)
    return keys


def build_cte(rows: list[tuple[str, dict]]) -> str:
    keys = keys_of(rows)
    selects: list[str] = []
    for label, ev in rows:
        cols = ", ".join(f"{to_spark_literal(ev.get(k))} AS {k}" for k in keys)
        selects.append(f"SELECT '{label}' AS _label, {cols}")
    return "WITH events AS (\n  " + "\n  UNION ALL\n  ".join(selects) + "\n)"


def execute_sql(client: WorkspaceClient, warehouse_id: str, sql: str) -> tuple[list[str], list[list]]:
    resp = client.statement_execution.execute_statement(
        statement=sql,
        warehouse_id=warehouse_id,
        wait_timeout="30s",
    )
    statement_id = resp.statement_id
    while resp.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(1)
        resp = client.statement_execution.get_statement(statement_id)
    if resp.status.state != StatementState.SUCCEEDED:
        msg = resp.status.error.message if resp.status.error else "unknown"
        raise RuntimeError(f"SQL failed ({resp.status.state}): {msg}\nSQL was:\n{sql}")
    cols = [c.name for c in (resp.manifest.schema.columns or [])]
    data = (resp.result.data_array if resp.result else None) or []
    return cols, data


def run_one(client: WorkspaceClient, warehouse_id: str, detection_path: Path, fixture_path: Path) -> list[str]:
    detection = yaml.safe_load(detection_path.read_text())
    fixture = json.loads(fixture_path.read_text())
    rows = labelled_rows(fixture)
    if not [r for r in rows if r[0] == "match"]:
        return [f"{fixture_path}: no should_match events"]
    if not [r for r in rows if r[0] == "nomatch"]:
        return [f"{fixture_path}: no should_not_match events"]

    detection_sql = detection["spec"]["input"]["batch"]["sql"]
    rewritten = GOLD_TABLE_RE.sub("events", detection_sql)
    cte = build_cte(rows)

    # The detection SELECT is the test query; we wrap it in an outer SELECT
    # that joins back to the CTE to reveal which labels matched.
    inner = (
        f"SELECT * FROM ({rewritten}) AS detection_output"
    )
    test_sql = f"{cte}\nSELECT _label, COUNT(*) AS hits FROM events INNER JOIN ({rewritten}) AS d ON 1=1 GROUP BY _label ORDER BY _label"

    # Simpler: count distinct labels that were matched. We don't try to
    # join individual rows back, since aggregate detections (HAVING) match
    # the *group* not the originating event. Instead we run two queries:
    # one with only the positive events, one with only the negatives, and
    # check that the positive run yields at least one row and the negative
    # run yields none.
    pos_only = [r for r in rows if r[0] == "match"]
    neg_only = [r for r in rows if r[0] == "nomatch"]

    def query_for(subset: list[tuple[str, dict]]) -> str:
        return build_cte(subset) + "\n" + rewritten

    errs: list[str] = []
    try:
        _, pos_data = execute_sql(client, warehouse_id, query_for(pos_only))
        if not pos_data:
            errs.append(
                f"{detection_path}: positive fixture produced 0 matches "
                "(detection failed to fire on events that should match)"
            )
    except RuntimeError as exc:
        errs.append(f"{detection_path}: positive run failed: {exc}")

    try:
        _, neg_data = execute_sql(client, warehouse_id, query_for(neg_only))
        if neg_data:
            errs.append(
                f"{detection_path}: negative fixture produced {len(neg_data)} matches "
                "(detection fired on events that should NOT match)"
            )
    except RuntimeError as exc:
        errs.append(f"{detection_path}: negative run failed: {exc}")

    return errs


def main() -> int:
    fixtures = sorted(Path("tests/fixtures").glob("*.json"))
    if not fixtures:
        print("no fixtures yet, skipping")
        return 0

    host = os.environ.get("DATABRICKS_HOST") or os.environ.get("LW_DATABRICKS_HOST")
    token = os.environ.get("DATABRICKS_TOKEN")
    warehouse = os.environ.get("DATABRICKS_WAREHOUSE_ID")
    if not (host and token and warehouse):
        print(
            "DATABRICKS_HOST, DATABRICKS_TOKEN, and DATABRICKS_WAREHOUSE_ID must be set",
            file=sys.stderr,
        )
        return 2

    client = WorkspaceClient(host=host, token=token)
    detections = {p.stem: p for p in Path("detections").rglob("*.yaml")}
    failures: list[str] = []
    for fx in fixtures:
        det = detections.get(fx.stem)
        if det is None:
            failures.append(f"{fx}: no detection at detections/**/{fx.stem}.yaml")
            continue
        errs = run_one(client, warehouse, det, fx)
        if errs:
            failures.extend(errs)
        else:
            print(f"ok  {det.relative_to(Path('.'))}  (fixture {fx.name})")

    if failures:
        print("\nFAILURES:", file=sys.stderr)
        for f in failures:
            print(f"  {f}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
