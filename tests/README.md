# Detection unit tests

Each detection should ship with at least one fixture under
`tests/fixtures/<detection-slug>.json`. The slug is the YAML file's basename.

## Fixture shape

```json
{
  "description": "Password spraying from a single src IP across many users",
  "should_match": [
    { "time": "2026-04-15T10:00:00Z",
      "actor": {"user": {"name": "alice"}},
      "src_endpoint": {"ip": "203.0.113.5"},
      "activity_name": "Logon",
      "status": "Failure" },
    "..."
  ],
  "should_not_match": [
    { "time": "2026-04-15T10:00:00Z",
      "actor": {"user": {"name": "alice"}},
      "src_endpoint": {"ip": "10.0.0.5"},
      "activity_name": "Logon",
      "status": "Success" }
  ]
}
```

## Running tests

```bash
export DATABRICKS_HOST=https://<workspace>.cloud.databricks.com
export DATABRICKS_TOKEN=<pat>
export DATABRICKS_WAREHOUSE_ID=<id>     # any SQL warehouse the PAT can use

make test
```

`tests/run-tests.py` walks every fixture, finds its companion detection
YAML, builds a Spark SQL `WITH events AS (SELECT ... UNION ALL ...)` CTE
from the fixture events (with `named_struct(...)` for nested fields),
rewrites `lakewatch.gold.<table>` in the detection's SQL to point at the
CTE, and runs the result on the Databricks SQL warehouse via the
Statement Execution API.

For each fixture the harness runs the detection twice:

- Once with **only the `should_match` events** -> must produce >=1 row.
- Once with **only the `should_not_match` events** -> must produce 0 rows.

This handles aggregate detections (`HAVING ...`) correctly: the rule
fires on a group, not on a single event, so partitioning the input is
the only way to assert positive vs negative.

## Why Databricks SQL and not DuckDB

The detections target Spark SQL on `lakewatch.gold.*`. Running them on
the same engine in tests means:

- Struct paths like `actor.user.name` work as written.
- `INTERVAL`, `array_contains`, `RLIKE`, `collect_set`, etc. behave
  identically to production.
- A test pass implies the rule will at least parse on the workspace.
- No second SQL dialect to maintain in fixtures.
