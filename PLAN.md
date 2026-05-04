# Plan, lakewatch-detections

A reference Detection-as-Code repo for Lakewatch. Goal: every primitive a
detection-engineering team would expect, modelled in real GitHub
infrastructure, with a recorded walkthrough for the Claude Design deck.

## Pieces

- [x] Five seed detection YAMLs covering credential-access, execution,
      lateral-movement, and exfiltration tactics. Each has MITRE mapping,
      severity, fidelity, category, schedule, and Spark SQL against
      `lakewatch.gold.*`.
- [x] `lib/validate-detection.py`: schema check + summary/context token
      cross-reference against SQL aliases.
- [x] `lib/render-mitre-coverage.py`: ATT&CK technique coverage table.
- [x] `lib/apply-env.sh`: deploy every YAML to a profile. Looks up
      existing rules by displayName and injects `metadata.name` so
      re-applying is a real upsert, not a "displayName already exists"
      failure. Snapshots post-apply versions to
      `.lakewatch/applied-versions.json` for touch-check.
- [x] `lib/drift-check.py`: field-level diff between source and workspace.
- [x] `lib/touch-check.py`: workspace `metadata.version` vs the snapshot
      from the last apply.
- [x] `lib/untracked-check.py`: workspace rules without a source YAML.
- [x] `lib/grace.py`: shared helper. Trusted-user edits inside the
      configured window are tolerated by all three checks and skipped
      by `apply-env`.
- [x] `tests/run-tests.py`: fixture replay against a Databricks SQL
      warehouse via the Statement Execution API. Auto-discovers a
      running warehouse and falls back to `~/.lwconf` for host+token
      so `make test` works without env vars in local dev.
- [x] Seed fixtures for `password-spraying` and `credential-stuffing`
      with positive + negative events.
- [x] `.github/workflows/validate.yml`: PR gate. Runs validator, coverage,
      unit tests. Posts ATT&CK coverage as a sticky bot comment.
- [x] `.github/workflows/deploy-dev.yml`: auto-deploy to dev (lakewatch-lab)
      on merge to main.
- [x] `.github/workflows/deploy-prod.yml`: manual workflow_dispatch + the
      `production` environment requires reviewer approval. Snapshots
      before/after as artifact.
- [x] `.github/CODEOWNERS`, `pull_request_template.md`.
- [x] `Makefile`: `make validate / coverage / test / deploy ENV= /
      drift-check ENV= / touch-check ENV= / untracked-check ENV=`.
- [x] `.lakewatch/grace-policy.yaml`: trusted users + window length.
- [x] `.lakewatch/untracked-ignore`: legacy/external rules to skip.
- [x] `docs/workflow.mmd` + `docs/reconciliation.mmd`: deck diagrams.
- [x] `recordings/`: VHS harness, 9 scene tapes, 2 browser screenshots,
      stitched `videos/demo.mp4`.
- [x] `README.md`, `CONTRIBUTING.md`, `tests/README.md`, `DEMO.md`.

## Next iterations

1. More fixtures — every detection should have at least one positive and
   one negative.
2. Bidirectional flow: when touch-check fires for a trusted user,
   automatically open a PR with the workspace state as a proposal.
   Bytebase has this for databases. Non-trivial: identity mapping
   (Lakewatch email vs GitHub login), serialization-noise normalization,
   race conditions when the same rule is edited mid-PR.
3. Stamp a Git SHA into each rule on apply so provenance is readable
   inline (`metadata.tags.git_sha`).
4. Versioned releases (semver) with a CHANGELOG so individual detections
   can be pinned in prod independently of dev.

## Things this repo intentionally does NOT do

- Author detection content. The seed examples are realistic-shape but
  generic; teams should replace them with their own.
- Manage Lakewatch *datasources*. Datasources have a different lifecycle
  (capacity, retention, contracts with data producers) and belong in a
  separate repo.
- Long-term tuning state. False positive tracking belongs in cases or a
  data-warehouse fact table, not in this repo.
- Enforce a paper trail for trusted-user grace edits. The grace window
  trusts the operator; the bidirectional PR flow above would change that.
