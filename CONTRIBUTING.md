# Contributing detections

## TL;DR

```bash
# 1. Branch
git checkout -b detection/credential-access-impossible-travel

# 2. Add a YAML under detections/<tactic>/
# 3. Add a fixture under tests/fixtures/
# 4. Validate
make validate
make test

# 5. Open a PR. Fill out the template.
gh pr create
```

## Detection YAML shape

Every rule must include:

| Field | Required | Notes |
|---|---|---|
| `apiVersion` | yes | Always `v1`. |
| `kind` | yes | Always `Rule`. |
| `metadata.displayName` | yes | Human-readable name. Lakewatch updates by displayName. |
| `metadata.comment` | yes | One-line plain English description. |
| `metadata.name` | NO | Lakewatch assigns the `rl-*` id. Don't commit it. |
| `spec.metadata.severity` | yes | `Informational`, `Low`, `Medium`, `High`, `Critical`. |
| `spec.metadata.fidelity` | yes | `Development`, `Investigative`, `Medium`, `High`. |
| `spec.metadata.category` | yes | `Static Signature`, `Behavioral`, `Threat Intelligence`. |
| `spec.metadata.mitre` | yes | At least one ATT&CK technique. |
| `spec.schedule.atLeastEvery` | yes | e.g. `10m`. |
| `spec.schedule.enabled` | yes | `true` only after the rule has soaked in dev. |
| `spec.input.batch.sql` | yes | Spark SQL query against `lakewatch.gold.*`. |
| `spec.output.summary` | yes | `{token}` references must match SELECT column aliases. |
| `spec.output.context` | recommended | Key-value pairs surfaced on notable events. |

The validator (`lib/validate-detection.py`) enforces all of the above and
will fail the PR if a token in `summary` or `context` doesn't match a
`SELECT ... AS <alias>` in the SQL.

## SQL conventions

- Always select an explicit `time` column. Lakewatch uses it for windowing.
- Reference the `lakewatch.gold.*` tables, not bronze. Gold is the OCSF-
  normalized layer the detections engine expects.
- Filter the time window in SQL too: `WHERE time > CURRENT_TIMESTAMP() - INTERVAL N MINUTE`.
- Alias every column you use in `summary`/`context`.

## Fixtures and tests

A fixture lives at `tests/fixtures/<detection-slug>.json` and contains:

```json
{
  "should_match": [ {"time": "...", "actor": {...}, ...}, ... ],
  "should_not_match": [ {...}, ... ]
}
```

`tests/run-tests.py` loads each fixture, builds a Spark `events` CTE from
the rows, rewrites `lakewatch.gold.<table>` references in the detection
SQL to point at the CTE, and submits the query to a Databricks SQL
warehouse via the Statement Execution API. Same engine that runs the
rule in production, so struct paths and Spark built-ins behave correctly.
The harness runs the rule once with only positive events (must fire) and
once with only negative events (must not).

A detection cannot be merged without at least one positive and one
negative fixture event.

## Lifecycle

1. Open the PR with `enabled: false`.
2. Get a CODEOWNERS approval.
3. Merge to main. `deploy-dev.yml` applies the rule (still disabled).
4. Manually flip `enabled: true` in a follow-up PR after fixture coverage
   is in and you're satisfied with the dry-run output. Auto-deploys to dev
   on merge.
5. Soak in dev for at least 7 days, watch the rule's job in Lakewatch
   for noise.
6. Deploy to prod via the `deploy-prod` workflow once tuned.
