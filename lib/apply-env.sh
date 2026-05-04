#!/usr/bin/env bash
# Deploy every detection YAML in detections/ to a Lakewatch profile.
# The Lakewatch CLI's `apply` only does an upsert if metadata.name is set on
# the YAML; without it, every re-apply tries to create and fails with
# "displayName already exists". This script looks up existing rules by
# displayName and injects the rl-* identifier before calling apply, so
# re-running is safe.
#
# Usage:
#   lib/apply-env.sh <profile>
set -euo pipefail

profile="${1:?usage: apply-env.sh <profile>}"
cd "$(dirname "$0")/.."

# Build a displayName -> rl-* lookup once, plus the set of displayNames
# currently in grace (trusted-user edits inside the policy window). Rules
# in grace are skipped on apply so the operator's edit isn't overwritten.
existing_json=$(lakewatch --profile "$profile" list rule --output json || echo '{"items":[]}')
existing=$(printf '%s' "$existing_json" \
           | jq -r '.items[]? | "\(.metadata.displayName)\t\(.metadata.name)"' || true)
in_grace=$(printf '%s' "$existing_json" \
           | python3 -c "
import json, sys
sys.path.insert(0, 'lib')
import grace
items = json.load(sys.stdin).get('items', [])
policy = grace.load_policy()
for it in items:
    gs = grace.evaluate(it, policy)
    if gs.in_grace:
        print(it['metadata']['displayName'])
")

upsert_one() {
  local yaml="$1" name display tmp out rc
  display=$(python3 -c "import sys,yaml;print(yaml.safe_load(open('$yaml'))['metadata']['displayName'])")

  if printf '%s\n' "$in_grace" | grep -Fxq "$display"; then
    echo "[skip] '$display' is in grace; preserving the workspace edit"
    return 0
  fi

  name=$(printf '%s\n' "$existing" | awk -F '\t' -v d="$display" '$1 == d {print $2; exit}')

  if [ -n "$name" ]; then
    tmp=$(mktemp -t lakewatch-apply.XXXXXX.yaml)
    python3 -c "
import sys, yaml
src = yaml.safe_load(open('$yaml'))
src.setdefault('metadata', {})['name'] = '$name'
yaml.safe_dump(src, open('$tmp','w'), sort_keys=False)
"
    out=$(lakewatch --profile "$profile" apply "$tmp" 2>&1) || rc=$?
    rm -f "$tmp"
    # If the cached rl-* is stale (e.g., the rule was just deleted), the
    # server rejects the metadata.name. Retry as a fresh create.
    if [ "${rc:-0}" -ne 0 ] && echo "$out" | grep -q "name must not be specified"; then
      lakewatch --profile "$profile" apply "$yaml"
      return $?
    fi
    [ "${rc:-0}" -eq 0 ] && echo "$out" || { echo "$out"; return $rc; }
  else
    lakewatch --profile "$profile" apply "$yaml"
  fi
}

failed=()
for yaml in $(find detections -name '*.yaml' -print | sort); do
  echo "[apply] $yaml -> $profile"
  if ! upsert_one "$yaml"; then
    failed+=("$yaml")
  fi
done

if [ ${#failed[@]} -ne 0 ]; then
  echo
  echo "FAILED to apply:"
  printf '  %s\n' "${failed[@]}"
  exit 1
fi

# Snapshot post-apply versions so touch-check.py can spot UI edits later.
# Only the rules this repo manages — other workspace rules are not our concern.
managed_displays=$(find detections -name '*.yaml' -exec python3 -c "
import sys, yaml
print(yaml.safe_load(open(sys.argv[1]))['metadata']['displayName'])
" {} \; | jq -R -s 'split("\n") | map(select(length > 0))')

state_file=".lakewatch/applied-versions.json"
mkdir -p "$(dirname "$state_file")"
lakewatch --profile "$profile" list rule --output json \
  | jq --argjson managed "$managed_displays" \
       '{ profile: "'"$profile"'",
          generated_at: (now | todate),
          rules: ([.items[]?
                   | select(.metadata.displayName as $d | $managed | index($d))
                   | {(.metadata.displayName): .metadata.version}]
                  | add // {}) }' > "$state_file"
echo "[apply] wrote $state_file"

echo
echo "Applied $(find detections -name '*.yaml' | wc -l | tr -d ' ') detections to '$profile'."
