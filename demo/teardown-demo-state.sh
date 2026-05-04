#!/usr/bin/env bash
# Undo demo/setup-demo-state.sh: deletes every recording-managed rule
# from the workspace so the next demo run starts from a known state.
set -euo pipefail

profile="${1:?usage: teardown-demo-state.sh <profile>}"
cd "$(dirname "$0")/.."

# Build the list of displayNames this repo manages, plus the manually
# edited variant we created during setup, then delete each one.
managed=$(find detections -name '*.yaml' -exec yq '.metadata.displayName' {} \; 2>/dev/null \
          || find detections -name '*.yaml' -exec python3 -c "
import sys, yaml
print(yaml.safe_load(open(sys.argv[1]))['metadata']['displayName'])
" {} \;)
managed_plus_edited=$(printf '%s\n%s' "$managed" "Credential Access: Credential Stuffing High Failure (manually edited)")

while IFS= read -r name; do
  [ -z "$name" ] && continue
  rl=$(lakewatch --profile "$profile" list rule --output json \
       | jq -r --arg n "$name" '.items[] | select(.metadata.displayName == $n) | .metadata.name')
  if [ -n "$rl" ]; then
    echo "[teardown] deleting $rl ($name)"
    lakewatch --profile "$profile" delete rule "$rl" >/dev/null || true
  fi
done <<< "$managed_plus_edited"

echo "[teardown] done"
