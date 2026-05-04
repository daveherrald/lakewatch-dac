# Lakewatch Detection-as-Code

A reference repository showing how a detection-engineering team can manage
Lakewatch detection rules the same way they manage application code: in
version control, behind pull requests, with CI validation, and automated
deployment to a Lakewatch workspace.

## Workflow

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

## Repo layout

```
detections/                 # Lakewatch rule YAML, grouped by ATT&CK tactic
  credential-access/
  execution/
  lateral-movement/
  exfiltration/
tests/                      # detection unit tests
  fixtures/                 # synthetic events for replay
lib/
  validate-detection.py     # YAML + schema check used by CI
  apply-env.sh              # deploy a directory to a Lakewatch profile
  render-mitre-coverage.py  # ATT&CK technique coverage report
.github/
  workflows/
    validate.yml            # PR gate
    deploy-dev.yml          # auto on merge to main
    deploy-prod.yml         # manual + environment approval
  CODEOWNERS
  pull_request_template.md
.lakewatch/
  profiles.yml              # env -> workspace URL mapping
Makefile
```

## Local development

```bash
# Validate every detection without touching a workspace
make validate

# Apply detections to the dev workspace (uses LW_PROFILE=dev)
make deploy ENV=dev

# Show MITRE ATT&CK technique coverage across the repo
make coverage
```

## Adding a new detection

1. Decide which ATT&CK tactic the detection lives under and create a YAML
   in the matching subdirectory of `detections/`.
2. Fill in the required metadata: `displayName`, `comment`, `severity`,
   `fidelity`, `category`, MITRE technique IDs.
3. Add a fixture under `tests/fixtures/<your-detection>.json` with sample
   events. The schema is documented in `tests/README.md`.
4. Open a PR. The validate workflow runs locally as well:
   ```bash
   make validate
   ```
5. Tag the security CODEOWNERS for review.

## Environments

| Env  | Lakewatch profile | When it deploys                                   |
|------|-------------------|---------------------------------------------------|
| dev  | `lakewatch-lab`   | Automatically on merge to `main`                  |
| prod | `lakewatch-prod`  | Manual `workflow_dispatch` + GitHub Environment approval |

The `dev` profile points at the lab workspace. `prod` is gated by the
`production` GitHub Environment which requires a security-team reviewer.

## What this repo does NOT cover

- Detection content beyond a few seed examples. The repo is a workflow
  template, not a detection library. Replace these examples with your own.
- Long-term tuning / suppression. Tracking false positives belongs in
  Lakewatch cases or your SIEM; this repo is the *source* of detections.

## See also

- `lakewatch-cli-recordings` — short demos of the underlying CLI primitives
  (`apply`, `get`, `delete`, etc.) that this workflow chains together.
- Lakewatch docs: https://docs.lakewatch.com/threat-detection/detection-rules/detection-rules-tabbed
