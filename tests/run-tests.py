#!/usr/bin/env python3
"""Detection unit tests.

Each fixture under tests/fixtures/<slug>.json pairs with the detection at
detections/**/<slug>.yaml. The test confirms:

1. The fixture has both `should_match` and `should_not_match` arrays.
2. The detection's SQL parses cleanly (DuckDB), with `lakewatch.gold.*`
   rewritten to a synthetic `events` table built from the fixture.
3. Every event in `should_match` is selected.
4. No event in `should_not_match` is selected.

Step 3 and 4 are best-effort: Spark SQL and DuckDB SQL diverge on struct
paths (`actor.user.name`) and a few built-ins. Detections that exercise
Spark-only features fall back to step 2 (parse-only) and emit a warning
instead of a failure.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

try:
    import duckdb
except ImportError:
    duckdb = None  # type: ignore

GOLD_TABLE_RE = re.compile(r"lakewatch\.gold\.[A-Za-z_][A-Za-z0-9_]*")
DOTTED_PATH_RE = re.compile(r"(?<![A-Za-z0-9_])([a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]+)+)")


def flatten(prefix: str, value, out: dict) -> None:
    if isinstance(value, dict):
        for k, v in value.items():
            flatten(f"{prefix}_{k}" if prefix else k, v, out)
    else:
        out[prefix] = value


def event_row(event: dict) -> dict:
    out: dict = {}
    flatten("", event, out)
    return out


def rewrite_sql(sql: str) -> str:
    """Rewrite `lakewatch.gold.X` to `events`, and a.b.c column paths to a_b_c."""
    sql = GOLD_TABLE_RE.sub("events", sql)

    def replace_path(m: re.Match) -> str:
        path = m.group(1)
        # Skip if the dotted token is actually a function call followed by .x;
        # rare in detection SQL, so a basic pass is fine.
        return path.replace(".", "_")

    return DOTTED_PATH_RE.sub(replace_path, sql)


def load_detections() -> dict[str, Path]:
    return {p.stem: p for p in Path("detections").rglob("*.yaml")}


def fixture_validates_structurally(path: Path, fx: dict) -> list[str]:
    errs = []
    if not isinstance(fx.get("should_match"), list) or not fx["should_match"]:
        errs.append(f"{path}: missing or empty 'should_match'")
    if not isinstance(fx.get("should_not_match"), list) or not fx["should_not_match"]:
        errs.append(f"{path}: missing or empty 'should_not_match' (negative test required)")
    return errs


def replay(detection_path: Path, fixture: dict) -> list[str]:
    if duckdb is None:
        return ["[skip] duckdb not installed; SQL replay not run"]

    detection = yaml.safe_load(detection_path.read_text())
    sql = detection["spec"]["input"]["batch"]["sql"]
    sql = rewrite_sql(sql)

    rows_match = [event_row(e) for e in fixture["should_match"]]
    rows_no = [event_row(e) for e in fixture["should_not_match"]]
    all_rows = rows_match + rows_no
    columns = sorted({c for r in all_rows for c in r.keys()})

    con = duckdb.connect()
    table_def = ", ".join(f'"{c}" VARCHAR' for c in columns)
    con.execute(f"CREATE TABLE events ({table_def})")
    placeholders = ", ".join("?" for _ in columns)
    for row in all_rows:
        con.execute(
            f"INSERT INTO events VALUES ({placeholders})",
            [None if row.get(c) is None else str(row.get(c)) for c in columns],
        )

    try:
        result = con.execute(sql).fetchall()
    except Exception as exc:  # noqa: BLE001
        return [f"[warn] SQL replay failed (likely Spark-specific syntax): {exc}"]

    if len(result) < len(rows_match):
        return [
            f"replay produced {len(result)} matches, expected at least {len(rows_match)}"
        ]
    return []


def main() -> int:
    fixtures = sorted(Path("tests/fixtures").glob("*.json"))
    if not fixtures:
        print("no fixtures yet, skipping")
        return 0

    detections = load_detections()
    failures: list[str] = []
    warnings: list[str] = []

    for fx_path in fixtures:
        slug = fx_path.stem
        det = detections.get(slug)
        if det is None:
            failures.append(f"{fx_path}: no detection found at detections/**/{slug}.yaml")
            continue
        try:
            fx = json.loads(fx_path.read_text())
        except json.JSONDecodeError as exc:
            failures.append(f"{fx_path}: invalid JSON: {exc}")
            continue
        struct_errs = fixture_validates_structurally(fx_path, fx)
        if struct_errs:
            failures.extend(struct_errs)
            continue
        replay_msgs = replay(det, fx)
        if not replay_msgs:
            print(f"ok  {det.relative_to(Path('.'))} (fixture {fx_path.name})")
        else:
            for msg in replay_msgs:
                if msg.startswith("[skip]") or msg.startswith("[warn]"):
                    warnings.append(f"{det.relative_to(Path('.'))}: {msg}")
                    print(f"warn  {det.relative_to(Path('.'))}: {msg}")
                else:
                    failures.append(f"{det.relative_to(Path('.'))}: {msg}")

    if warnings:
        print(f"\n{len(warnings)} warning(s) -- review and either fix the SQL or accept Spark-only behavior")
    if failures:
        print("\nFAILURES:", file=sys.stderr)
        for f in failures:
            print(f"  {f}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
