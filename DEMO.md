# Detection-as-Code, demo shooting script

This is the per-scene script for the videos that will land in the Claude
Design deck. It assumes:

- The `daveherrald/lakewatch-detections` repo is cloned locally and on
  `main` at a clean state.
- The `lakewatch` CLI is authenticated to the lab workspace (profile
  `lakewatch-lab`).
- `DATABRICKS_HOST`, `DATABRICKS_TOKEN`, `DATABRICKS_WAREHOUSE_ID` are
  exported (lab values from the docs).
- `bat`, `gh`, `jq`, `mmdc` (mermaid-cli) are installed.
- `demo/configure-github-environment.sh` has been run once.

The demo splits into two artifacts:
1. **`gifs/highlight.gif`** — 3-minute walkthrough for the deck slide.
2. **`gifs/deep-dive.gif`** — ~15-minute version linked from the deck.

Both reuse the same scene tapes so corrections in one re-render the other.

---

## Pre-flight, do once before filming

```bash
# Ensure the workspace is in the expected state.
demo/teardown-demo-state.sh lakewatch-lab
demo/setup-demo-state.sh lakewatch-lab

# Render the workflow diagram.
docs/render-mermaid.sh

# Pre-check every scene tape parses.
for t in recordings/tapes/*.tape; do vhs validate "$t"; done
```

---

## Scenes

### 01, repo overview (15s)

`recordings/tapes/01-overview.tape`

Visible commands:
```bash
tree -L 2 -I gifs
bat README.md | head -40
```
Voiceover: "Detection rules live in Git, not in a UI."

### 02, an existing detection (25s)

`recordings/tapes/02-existing-detection.tape`

```bash
bat detections/credential-access/password-spraying.yaml
```
Pause on the `metadata.mitre`, `severity`, and the `summary` template.

### 03, validation, the helpful kind (30s)

`recordings/tapes/03-validate.tape`

Sequence:
```bash
make validate                        # all green
sed -i.bak 's/severity: High/severity: Hi/' detections/credential-access/password-spraying.yaml
make validate                        # red, with a clear pointer
mv detections/credential-access/password-spraying.yaml.bak \
   detections/credential-access/password-spraying.yaml
make validate                        # green again
```

### 04, fixture replay on Databricks SQL (35s)

`recordings/tapes/04-test.tape`

```bash
bat tests/fixtures/password-spraying.json | head -40
make test
```
Voiceover: "Same Spark engine that runs the rule in production. No
dialect divergence between tests and runtime."

### 05, ATT&CK coverage (15s)

`recordings/tapes/05-coverage.tape`

```bash
make coverage
```
Show the coverage table.

### 06, broken PR + linter (40s)

`recordings/tapes/06-broken-pr.tape`

This is the "what does the linter catch" scene. The pre-staged
`demo/broken-detection-example.yaml` has three deliberate problems
(invalid severity, malformed MITRE id, summary token that doesn't match
a SELECT alias).

```bash
git checkout -b demo/broken-detection
cp demo/broken-detection-example.yaml \
   detections/credential-access/impossible-travel.yaml
git add detections/credential-access/impossible-travel.yaml
git -c user.email=demo@example.com -c user.name=demo \
    commit -m "draft: impossible-travel detection"
make validate                        # three pointers
gh pr create -t "demo: broken impossible-travel (do not merge)" \
             -b "Filming take of validate.yml catching common mistakes."
```

### 07, CI green + ATT&CK comment on the PR (35s)

`recordings/tapes/07-ci-green.tape` (split: terminal then browser)

Branch: `demo/impossible-travel-good`. Replace the broken file with the
good version (committed at `demo/impossible-travel-good-example.yaml`,
TBD), push, watch CI:

```bash
git checkout -b demo/impossible-travel-good
cp demo/impossible-travel-good-example.yaml \
   detections/credential-access/impossible-travel.yaml
git add detections/credential-access/impossible-travel.yaml
git -c user.email=demo@example.com -c user.name=demo \
    commit -m "Add impossible-travel detection"
gh pr create -t "Add impossible-travel detection" -b "..."
gh pr checks --watch
```

Cut to a browser shot of the PR with the sticky ATT&CK coverage comment.

### 08, merge → auto-dev deploy (30s)

`recordings/tapes/08-merge-deploy.tape`

```bash
gh pr merge --squash --auto
gh run watch                          # deploy-dev.yml
lakewatch list rule | grep "Impossible Travel"
```

### 09, prod deploy with approval (45s)

`recordings/tapes/09-prod-approval.tape` (split: terminal then browser)

```bash
gh workflow run deploy-prod.yml
gh run watch                          # waits for approval
```
Cut to browser, click approve. Cut back to terminal:
```bash
gh run view --log | tail -30          # snapshot diff lines visible
gh run download <run-id> -n prod-snapshot-<run-id>
ls *.json                             # before.json / after.json
diff <(jq -r '.items[].metadata.displayName' before.json | sort) \
     <(jq -r '.items[].metadata.displayName' after.json | sort)
```

### 10, drift detection on prod (35s)

`recordings/tapes/10-drift.tape`

The pre-flight script left the workspace's credential-stuffing rule
with a manually edited displayName. Show it:

```bash
lakewatch list rule | grep "manually edited"
gh workflow run deploy-prod.yml -f git_sha=$(git rev-parse main)
# After approval and apply:
lakewatch list rule | grep -E "Credential Stuffing|manually edited"
# The 'manually edited' variant is gone; the repo's authoritative copy
# is back.
```

### 11, rollback (30s)

`recordings/tapes/11-rollback.tape`

```bash
gh pr revert <pr-number> --repo daveherrald/lakewatch-detections
gh pr merge --auto
gh run watch                          # deploy-dev applies the previous version
RULE_ID=$(command lakewatch list rule | grep "Impossible Travel" | awk '{print $2}')
lakewatch get rule $RULE_ID --output json | jq '.metadata.version'
```
The version increments on every accepted change, including the revert.

---

## Post-flight, after filming

```bash
demo/teardown-demo-state.sh lakewatch-lab
git branch -D demo/broken-detection demo/impossible-travel-good 2>/dev/null || true
gh pr list --state open --label demo --json number --jq '.[].number' \
  | xargs -n1 gh pr close
```

---

## Capture notes

- Same VHS harness as `lakewatch-cli-recordings`: `Width 2000`,
  `FontSize 16`, OneHalfDark bat theme, `redact.py` over emails. Copy
  `bin/zsh`, `bin/.zshrc`, `bin/redact.py`, `bin/bat-config`,
  `bin/pty-run.py` from that repo into `recordings/bin/` here.
- Browser scenes (CI checks, approval click) need a screen recorder, not
  VHS. Stitch into the same MP4 with ffmpeg.
- Take fresh clones per take (`gh repo clone daveherrald/lakewatch-detections /tmp/dac-take-N`)
  so the working tree is clean.

---

## Outstanding

- [ ] Write `demo/impossible-travel-good-example.yaml` (the *correct*
      version of the detection that scene 07 ships).
- [ ] Copy the `recordings/` harness from `lakewatch-cli-recordings`.
- [ ] Render scene tapes one at a time, sample each end-frame before
      stitching.
- [ ] Decide whether the deck embeds GIF or MP4 (likely MP4 plus a
      poster image).
