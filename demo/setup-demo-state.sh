#!/usr/bin/env bash
# Pre-stage the workspace so the demo's drift-detection scene has
# something realistic to show.
#
# What this does:
#   1. Applies all current detections to the workspace via apply-env.
#   2. Disables one rule's schedule directly via the Lakewatch API. This
#      simulates the most common real-world drift scenario: an analyst
#      pages at 2am, opens the UI, and turns the noisy rule off.
#
# Usage:
#   demo/setup-demo-state.sh <profile>
#
# Run demo/teardown-demo-state.sh after filming to undo.
set -euo pipefail

profile="${1:?usage: setup-demo-state.sh <profile>}"
cd "$(dirname "$0")/.."

echo "[setup] applying every detection to '$profile'"
./lib/apply-env.sh "$profile"

target_display="Credential Access: Credential Stuffing High Failure"
echo "[setup] disabling '$target_display' to simulate an out-of-band edit"

rule_id=$(lakewatch --profile "$profile" list rule --output json \
  | jq -r --arg d "$target_display" '.items[] | select(.metadata.displayName == $d) | .metadata.name')

if [ -z "$rule_id" ]; then
  echo "[setup] could not find '$target_display' to disable; bailing"
  exit 1
fi

tmp=$(mktemp -d)
lakewatch --profile "$profile" get rule "$rule_id" > "$tmp/rule.yaml"
python3 - "$tmp/rule.yaml" <<'PY'
import sys, yaml
p = sys.argv[1]
y = yaml.safe_load(open(p))
y["spec"]["schedule"]["enabled"] = False
# Lakewatch's apply uses metadata.version as an optimistic lock; strip it
# so the edit lands without racing against in-flight changes.
y.get("metadata", {}).pop("version", None)
yaml.safe_dump(y, open(p, "w"), sort_keys=False)
PY

lakewatch --profile "$profile" apply "$tmp/rule.yaml" >/dev/null
echo "[setup] $rule_id is now schedule.enabled=false in the workspace"
echo "[setup] Git still says enabled=true; drift-check will surface this"
rm -rf "$tmp"

echo "[setup] creating an untracked rule via the API (simulates UI click-create)"
lakewatch --profile "$profile" apply demo/rogue-rule-example.yaml >/dev/null
echo "[setup] 'AdHoc: oncall-noisy-suppress-temp' now exists in the workspace"
echo "[setup] no source YAML in detections/; untracked-check will surface this"
