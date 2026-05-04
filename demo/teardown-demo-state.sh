#!/usr/bin/env bash
# Undo demo/setup-demo-state.sh: deletes every recording-managed rule
# from the workspace so the next demo run starts from a known state.
set -euo pipefail

profile="${1:?usage: teardown-demo-state.sh <profile>}"
cd "$(dirname "$0")/.."

# Build the list of displayNames this repo manages, plus the rogue
# rule the setup script seeds for the untracked-check scene.
managed=$(find detections -name '*.yaml' -exec python3 -c "
import sys, yaml
print(yaml.safe_load(open(sys.argv[1]))['metadata']['displayName'])
" {} \;)
managed=$(printf '%s\n%s' "$managed" "AdHoc: oncall-noisy-suppress-temp")

while IFS= read -r name; do
  [ -z "$name" ] && continue
  rl=$(lakewatch --profile "$profile" list rule --output json \
       | jq -r --arg n "$name" '.items[] | select(.metadata.displayName == $n) | .metadata.name')
  if [ -n "$rl" ]; then
    echo "[teardown] deleting $rl ($name)"
    lakewatch --profile "$profile" delete rule "$rl" >/dev/null || true
  fi
done <<< "$managed"

echo "[teardown] done"
