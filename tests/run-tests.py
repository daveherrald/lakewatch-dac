#!/usr/bin/env python3
"""Detection unit tests that run on Databricks SQL.

Each fixture under tests/fixtures/<slug>.json pairs with the detection at
detections/**/<slug>.yaml. The harness:

1. Builds a Spark SQL `events` CTE from the fixture's `should_match` and
   `should_not_match` events. Nested fields use `named_struct(...)`.
   Timestamps in the form `@now-<N>(s|m|h)` are emitted as
   `CURRENT_TIMESTAMP() - INTERVAL N <unit>` so detections that filter on
   recency pick them up.
2. Rewrites `lakewatch.gold.<table>` references in the detection SQL to
   point at that CTE.
3. Wraps the rewritten detection SQL as a subquery so the harness's CTE
   and any CTEs inside the detection coexist legally.
4. Submits the query to a Databricks SQL warehouse via the Statement
   Execution API. Runs once with only positive events (must fire) and
   once with only negative events (must NOT fire).

Required environment:
- DATABRICKS_HOST
- DATABRICKS_TOKEN (PAT)
- DATABRICKS_WAREHOUSE_ID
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
RELATIVE_TIME_RE = re.compile(r"^@now(?:-(\d+)([smh]))?$")
UNIT_TO_INTERVAL = {"s": "SECOND", "m": "MINUTE", "h": "HOUR"}


def to_spark_literal(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, dict):
        kvs = ", ".join(f"'{k}', {to_spark_literal(v)}" for k, v in value.items())
        return f"named_struct({kvs})"
    if isinstance(value, list):
        items = ", ".join(to_spark_literal(v) for v in value)
        return f"array({items})"
    if isinstance(value, str):
        m = RELATIVE_TIME_RE.match(value)
        if m:
            n = m.group(1)
            unit = m.group(2)
            if n is None:
                return "CURRENT_TIMESTAMP()"
            return f"CURRENT_TIMESTAMP() - INTERVAL {int(n)} {UNIT_TO_INTERVAL[unit]}"
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z", value):
            return f"TIMESTAMP('{value}')"
        return "'" + value.replace("'", "''") + "'"
    return "'" + str(value).replace("'", "''") + "'"


def labelled(fixture: dict) -> list[tuple[str, dict]]:
    out: list[tuple[str, dict]] = []
    for ev in fixture.get("should_match", []):
        out.append(("match", ev))
    for ev in fixture.get("should_not_match", []):
        out.append(("nomatch", ev))
    return out


def column_order(rows: list[tuple[str, dict]]) -> list[str]:
    cols: list[str] = []
    seen: set[str] = set()
    for _, ev in rows:
        for k in ev.keys():
            if k not in seen:
                cols.append(k)
                seen.add(k)
    return cols


def cte_body(rows: list[tuple[str, dict]]) -> str:
    cols = column_order(rows)
    selects: list[str] = []
    for label, ev in rows:
        cells = ", ".join(f"{to_spark_literal(ev.get(k))} AS {k}" for k in cols)
        selects.append(f"SELECT '{label}' AS _label, {cells}")
    return "\n  UNION ALL\n  ".join(selects)


def rewrite_detection(detection_sql: str) -> str:
    return GOLD_TABLE_RE.sub("events", detection_sql)


def build_query(rows: list[tuple[str, dict]], detection_sql: str) -> str:
    body = cte_body(rows)
    inner = rewrite_detection(detection_sql)
    return f"WITH events AS (\n  {body}\n)\nSELECT * FROM (\n{inner}\n)"


def execute(client: WorkspaceClient, warehouse_id: str, sql: str) -> list[list]:
    resp = client.statement_execution.execute_statement(
        statement=sql, warehouse_id=warehouse_id, wait_timeout="30s"
    )
    statement_id = resp.statement_id
    while resp.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(1)
        resp = client.statement_execution.get_statement(statement_id)
    if resp.status.state != StatementState.SUCCEEDED:
        msg = resp.status.error.message if resp.status.error else "unknown"
        raise RuntimeError(f"SQL failed ({resp.status.state}): {msg}\n--- SQL ---\n{sql}")
    return (resp.result.data_array if resp.result else None) or []


def run_one(client: WorkspaceClient, warehouse_id: str, detection_path: Path, fixture_path: Path) -> list[str]:
    detection = yaml.safe_load(detection_path.read_text())
    fixture = json.loads(fixture_path.read_text())
    rows = labelled(fixture)
    pos = [r for r in rows if r[0] == "match"]
    neg = [r for r in rows if r[0] == "nomatch"]
    if not pos:
        return [f"{fixture_path}: no should_match events"]
    if not neg:
        return [f"{fixture_path}: no should_not_match events (negative test required)"]

    detection_sql = detection["spec"]["input"]["batch"]["sql"]
    errs: list[str] = []

    try:
        result = execute(client, warehouse_id, build_query(pos, detection_sql))
        if not result:
            errs.append(
                f"{detection_path}: positive fixture produced 0 matches "
                "(detection failed to fire on events that should match)"
            )
    except RuntimeError as exc:
        errs.append(f"{detection_path}: positive run failed: {exc}")

    try:
        result = execute(client, warehouse_id, build_query(neg, detection_sql))
        if result:
            errs.append(
                f"{detection_path}: negative fixture produced {len(result)} matches "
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

    host = os.environ.get("DATABRICKS_HOST")
    token = os.environ.get("DATABRICKS_TOKEN")
    warehouse = os.environ.get("DATABRICKS_WAREHOUSE_ID")

    # Local-dev fallback: read host/token from the lakewatch CLI profile, and
    # auto-pick the first running serverless warehouse so devs don't need a
    # third env var. CI sets DATABRICKS_* explicitly and this branch never runs.
    if not (host and token):
        lwconf = Path.home() / ".lwconf"
        if lwconf.exists():
            cfg = yaml.safe_load(lwconf.read_text())
            profile = os.environ.get("LW_PROFILE", cfg.get("default_profile"))
            prof = (cfg.get("profiles") or {}).get(profile, {})
            host = host or prof.get("databricks_host")
            token = token or prof.get("token")

    if not warehouse and host and token:
        try:
            client = WorkspaceClient(host=host, token=token)
            for wh in client.warehouses.list():
                if wh.state and wh.state.value == "RUNNING":
                    warehouse = wh.id
                    break
            if not warehouse:
                for wh in client.warehouses.list():
                    warehouse = wh.id
                    break
        except Exception:
            pass

    if not (host and token and warehouse):
        print(
            "DATABRICKS_HOST, DATABRICKS_TOKEN, and DATABRICKS_WAREHOUSE_ID must be set "
            "(or run `lakewatch profile add` so ~/.lwconf has a host + PAT)",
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
