# Lakewatch Detection-as-Code

A reference repository showing how a detection-engineering team can manage
Lakewatch detection rules the same way they manage application code: in
version control, behind pull requests, with CI validation, automated
deployment, and reconciliation when the workspace drifts away from Git.

## Forward path: Git is truth

```mermaid
flowchart LR
    A[Engineer<br/>branches] --> B[Edit YAML<br/>in detections/]
    B --> C[Open PR]
    C --> D[validate.yml<br/>schema + lint + tests]
    D --> E{CODEOWNERS<br/>review}
    E -->|approve| F[Merge to main]
    F --> G[deploy-dev.yml<br/>auto apply to dev]
    G --> H[soak window]
    H --> I[workflow_dispatch<br/>deploy-prod.yml]
    I --> J{environment<br/>protection<br/>approval}
    J -->|approve| K[apply to prod]
```

## Reverse path: detect and reconcile drift

```mermaid
flowchart LR
    W["Workspace edited<br/>out-of-band<br/>via UI or API"] --> CK
    subgraph CK [3 checks on PR or cron]
        direction TB
        T["touch-check<br/>version bumped"]
        D["drift-check<br/>field differs"]
        U["untracked-check<br/>no source YAML"]
    end
    T --> G{"Trusted user<br/>+ inside<br/>8h grace?"}
    D --> G
    G -->|yes| GR["Tolerate: note as GRACE,<br/>apply-env skips this rule"]
    G -->|no| RC["Reconcile: fail CI,<br/>apply-env overwrites"]
    U --> OP["Operator triages:<br/>import to detections/<br/>delete from workspace<br/>add to untracked-ignore"]
```

## Repo layout

```
detections/                 # Lakewatch rule YAML, grouped by ATT&CK tactic
  credential-access/
  execution/
  lateral-movement/
  exfiltration/
tests/                      # detection unit tests
  fixtures/                 # synthetic events for replay on Databricks SQL
lib/
  validate-detection.py     # YAML + schema check used by CI
  apply-env.sh              # idempotent deploy of every YAML to a profile
  drift-check.py            # field-level diff between workspace and source
  touch-check.py            # detect rules edited since last apply (version bump)
  untracked-check.py        # workspace rules that have no source YAML
  grace.py                  # shared grace-window helper
  render-mitre-coverage.py  # ATT&CK technique coverage report
.github/
  workflows/
    validate.yml            # PR gate: schema + lint + tests + ATT&CK comment
    deploy-dev.yml          # auto on merge to main
    deploy-prod.yml         # manual + environment approval
  CODEOWNERS
  pull_request_template.md
.lakewatch/
  profiles.yml              # env -> workspace URL mapping
  grace-policy.yaml         # trusted users + grace window
  untracked-ignore          # legacy workspace rules untracked-check should skip
  applied-versions.json     # written by apply-env, consumed by touch-check (gitignored)
docs/
  workflow.mmd              # forward-path diagram for the deck
  reconciliation.mmd        # reverse-path diagram for the deck
Makefile
```

## Local development

```bash
make validate                  # schema + lint every detection
make coverage                  # ATT&CK coverage table to stdout
make test                      # replay every fixture on Databricks SQL
make deploy ENV=dev            # apply every detection to a profile
make drift-check ENV=dev       # diff workspace state against detections/
make touch-check ENV=dev       # flag rules touched since last apply
make untracked-check ENV=dev   # flag workspace rules with no source YAML
```

## Adding a new detection

1. Decide which ATT&CK tactic the detection lives under and create a YAML
   in the matching subdirectory of `detections/`.
2. Fill in the required metadata: `displayName`, `comment`, `severity`,
   `fidelity`, `category`, MITRE technique IDs.
3. Add a fixture under `tests/fixtures/<your-detection>.json`. The schema
   is documented in `tests/README.md`.
4. Open a PR. The validate workflow runs locally as well:
   ```bash
   make validate
   ```
5. Tag the security CODEOWNERS for review.

## Environments

| Env  | Lakewatch profile | When it deploys                                          |
|------|-------------------|----------------------------------------------------------|
| dev  | `lakewatch-lab`   | Automatically on merge to `main`                         |
| prod | `lakewatch-prod`  | Manual `workflow_dispatch` + GitHub Environment approval |

The `dev` profile points at the lab workspace. `prod` is gated by the
`production` GitHub Environment which requires a security-team reviewer.

## Drift, grace, and trust

Three checks watch for drift between the workspace and `detections/`:

- **`drift-check`** walks every field in the source YAML and compares it
  against the workspace state. Server-managed fields (`createdTimestamp`,
  `version`, `rl-*` name, etc.) are not in the source YAML so they are
  never compared. The result is "if the source says it, the workspace
  must match."
- **`touch-check`** uses `metadata.version` as a change counter.
  `apply-env` snapshots each rule's post-apply version into
  `.lakewatch/applied-versions.json`; `touch-check` reports any rule
  whose workspace version is higher. Catches edits even if they were
  later reverted.
- **`untracked-check`** lists workspace rules whose displayName isn't in
  any source YAML. Catches rules created via the UI from scratch.
  `.lakewatch/untracked-ignore` is the escape valve for legacy or
  externally-managed rules.

Strict reconciliation is too rigid for an on-call who needs to disable a
noisy rule at 2am. `.lakewatch/grace-policy.yaml` lists trusted users and
a window (default 8 hours). When a trusted user makes an out-of-band edit,
`drift-check` and `touch-check` report the divergence with a `[GRACE]`
note and exit 0; `apply-env` skips the rule. After the window expires the
checks fail and the next apply reconciles. No paper trail is enforced —
that's the bidirectional follow-up PR flow, deliberately not built.

## What this repo does NOT cover

- Detection content beyond a few seed examples. The repo is a workflow
  template, not a detection library. Replace these examples with your own.
- A bidirectional flow that auto-files PRs for trusted out-of-band edits.
  Possible (Bytebase does this for databases) but not built here.
- Long-term tuning / suppression. Tracking false positives belongs in
  Lakewatch cases or your SIEM; this repo is the *source* of detections.

## See also

- `lakewatch-cli-recordings` — short demos of the underlying CLI primitives
  (`apply`, `get`, `delete`, etc.) that this workflow chains together.
- `recordings/videos/demo.mp4` — stitched walkthrough of every scene in
  this workflow.
- Lakewatch docs: https://docs.lakewatch.com/threat-detection/detection-rules/detection-rules-tabbed
