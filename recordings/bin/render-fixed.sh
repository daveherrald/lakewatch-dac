#!/usr/bin/env bash
# Re-render the scenes that need fresh state after recent fixes:
#   04: now finds DATABRICKS_HOST/TOKEN from ~/.lwconf via the wrapper shell.
#   08, 10, 11: apply-env.sh now does upsert; baseline rules apply cleanly.
set -euo pipefail
cd "$(dirname "$0")/../.."  # detection-as-code repo root

PROFILE="lakewatch-lab"
export PATH="$PWD/recordings/bin:$PATH"

phase() { echo; echo "=== $* ==="; }

phase "teardown"
./demo/teardown-demo-state.sh "$PROFILE" || true

phase "apply baseline"
./lib/apply-env.sh "$PROFILE"

phase "render 04-test"
vhs recordings/tapes/04-test.tape >/dev/null 2>&1

phase "render 08-merge-deploy"
vhs recordings/tapes/08-merge-deploy.tape >/dev/null 2>&1

phase "stage drift, render 10-drift"
./demo/setup-demo-state.sh "$PROFILE"
vhs recordings/tapes/10-drift.tape >/dev/null 2>&1

phase "render 11-rollback"
vhs recordings/tapes/11-rollback.tape >/dev/null 2>&1

phase "final teardown"
./demo/teardown-demo-state.sh "$PROFILE" || true

phase "done"
ls -lh recordings/gifs/
