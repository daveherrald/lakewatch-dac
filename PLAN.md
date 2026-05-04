# Plan, lakewatch-detections

A reference Detection-as-Code repo for Lakewatch. Goal: every primitive a
detection-engineering team would expect, modelled in real GitHub
infrastructure, ready to film for the Claude Design deck.

## Pieces

- [x] Five seed detection YAMLs covering credential-access, execution,
      lateral-movement, and exfiltration tactics. Each has MITRE mapping,
      severity, fidelity, category, schedule, and Spark SQL against
      `lakewatch.gold.*`.
- [x] `lib/validate-detection.py`: schema check + summary/context token
      cross-reference against SQL aliases. Catches the most common author
      mistakes pre-merge.
- [x] `lib/render-mitre-coverage.py`: ATT&CK technique coverage table.
- [x] `lib/apply-env.sh`: idempotent deploy of every YAML to a CLI profile.
- [x] `tests/run-tests.py`: fixture replay through DuckDB, with graceful
      fallback for Spark-only SQL features.
- [x] One seed fixture (`password-spraying.json`) with positive + negative
      events.
- [x] `.github/workflows/validate.yml`: PR gate. Runs validator, coverage,
      unit tests. Comments coverage table on the PR.
- [x] `.github/workflows/deploy-dev.yml`: auto-deploy to dev (lakewatch-lab)
      on merge to main.
- [x] `.github/workflows/deploy-prod.yml`: manual workflow_dispatch + the
      `production` environment requires reviewer approval. Snapshots before
      and after, uploads as artifact.
- [x] `.github/CODEOWNERS`: detections + workflows + lib require review.
- [x] `.github/pull_request_template.md`: detection checklist.
- [x] `Makefile`: `make validate / coverage / test / deploy ENV=...`
- [x] `README.md`, `CONTRIBUTING.md`, `tests/README.md`.

## Next iterations

1. More fixtures — every detection should have one.
2. Promote `tests/run-tests.py` from "warn on Spark SQL features" to a real
   replay layer that handles struct paths and Spark built-ins.
3. Add a `lakewatch list rule --output json` drift check in CI: detect
   manual changes in dev/prod and surface them as a "drift" PR.
4. Suppression rules / known false positives: separate YAML kind for
   per-detection allowlists.
5. Generate Mermaid diagrams from MITRE coverage for the deck.
6. Versioned releases (semver) with a CHANGELOG so individual detections
   can be pinned in prod independently of dev.

## Things this repo intentionally does NOT do

- Author detection content. The seed examples are realistic-shape but
  generic; teams should replace them with their own.
- Manage Lakewatch *datasources*. Datasources have a different lifecycle
  (capacity, retention, contracts with data producers) and belong in a
  separate repo.
- Long-term tuning state. False positive tracking belongs in cases or a
  data-warehouse fact table, not in this repo.
