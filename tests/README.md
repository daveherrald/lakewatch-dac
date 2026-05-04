# Detection unit tests

Each detection should ship with at least one fixture under
`tests/fixtures/<detection-slug>.json`. The slug is the YAML file's basename.

## Fixture shape

```json
{
  "description": "Password spraying from a single src IP across many users",
  "should_match": [
    { "time": "@now-1m",
      "actor": {"user": {"name": "alice"}},
      "src_endpoint": {"ip": "203.0.113.5"},
      "activity_name": "Logon",
      "status": "Failure" },
    "..."
  ],
  "should_not_match": [
    { "time": "@now-2m",
      "actor": {"user": {"name": "alice"}},
      "src_endpoint": {"ip": "10.0.0.5"},
      "activity_name": "Logon",
      "status": "Success" }
  ]
}
```

The `time` field accepts either a strict ISO timestamp
(`2026-04-15T10:00:00Z`) or a relative offset:

| Token        | Spark expression                                       |
|--------------|--------------------------------------------------------|
| `@now`       | `CURRENT_TIMESTAMP()`                                  |
| `@now-30s`   | `CURRENT_TIMESTAMP() - INTERVAL 30 SECOND`             |
| `@now-5m`    | `CURRENT_TIMESTAMP() - INTERVAL 5 MINUTE`              |
| `@now-2h`    | `CURRENT_TIMESTAMP() - INTERVAL 2 HOUR`                |

Use the relative form by default. Detections that filter on recency
(`time > CURRENT_TIMESTAMP() - INTERVAL N MINUTE`) need fixture events
inside that window, and hard-coded ISO timestamps go stale the moment
they're more than N minutes old.

## Running tests locally

```bash
export DATABRICKS_HOST=https://<workspace>.cloud.databricks.com
export DATABRICKS_TOKEN=<pat>
export DATABRICKS_WAREHOUSE_ID=<id>     # any SQL warehouse the PAT can use

make test
```

You can list the warehouses your PAT can reach with:

```bash
curl -s -H "Authorization: Bearer $DATABRICKS_TOKEN" \
     "$DATABRICKS_HOST/api/2.0/sql/warehouses" \
  | jq '.warehouses | map({id, name, state, size})'
```

A small Serverless warehouse is plenty; the harness rebuilds events as a
CTE so there is no table to spin up.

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
