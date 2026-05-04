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
make test
```

`tests/run-tests.py` walks every fixture, finds its companion detection
YAML, replays the events through DuckDB using the detection's SQL (with
`lakewatch.gold.<table>` rewritten to a local in-memory table), and
asserts that:

- Every event in `should_match` is selected by the SQL.
- No event in `should_not_match` is selected.

## Limitations

DuckDB and Spark SQL diverge on a few features:

- `RLIKE` / `array_contains` work in DuckDB, but timezone handling can be
  different. Tests should use UTC ISO timestamps.
- Window functions and `INTERVAL` literals work; CTEs work.
- `lakewatch.gold.*` references are rewritten by the test harness to a
  flat `events` table; struct paths like `actor.user.name` are flattened
  to underscored columns (`actor_user_name`). Detections written for
  Spark gold tables don't need to change.
