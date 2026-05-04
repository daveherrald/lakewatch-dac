#!/usr/bin/env bash
# Pre-stage the workspace so the demo's drift-detection scene has
# something to show.
#
# What this does:
#   1. Applies all current detections to the workspace via the dev profile.
#   2. Then mutates one rule's displayName by appending " (manually edited)"
#      directly via the Lakewatch API. This simulates an out-of-band change
#      a panicked operator might make at 2am, exactly the scenario the
#      drift check should catch.
#
# Usage:
#   demo/setup-demo-state.sh dev
#
# Run demo/teardown-demo-state.sh after filming to undo.
set -euo pipefail

profile="${1:?usage: setup-demo-state.sh <profile>}"
cd "$(dirname "$0")/.."

echo "[setup] applying every detection to '$profile'"
./lib/apply-env.sh "$profile"

# Find the credential-stuffing rule and rename it in-place so the diff
# shows up.
echo "[setup] introducing a manual displayName change to simulate drift"
rule_id=$(lakewatch --profile "$profile" list rule --output json \
  | jq -r '.items[] | select(.metadata.displayName == "Credential Access: Credential Stuffing High Failure") | .metadata.name')

if [ -z "$rule_id" ]; then
  echo "[setup] could not find credential-stuffing rule to mutate; bailing"
  exit 1
fi

# Pull current state, mutate the displayName, push back.
tmp=$(mktemp -d)
lakewatch --profile "$profile" get rule "$rule_id" > "$tmp/rule.yaml"
sed -i.bak \
  's/displayName: "Credential Access: Credential Stuffing High Failure"/displayName: "Credential Access: Credential Stuffing High Failure (manually edited)"/' \
  "$tmp/rule.yaml"

lakewatch --profile "$profile" apply "$tmp/rule.yaml" >/dev/null
echo "[setup] mutated $rule_id -- displayName now contains '(manually edited)'"
echo "[setup] the drift check in deploy-prod.yml will surface this"
rm -rf "$tmp"
