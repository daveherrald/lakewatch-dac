#!/usr/bin/env bash
# Deploy every detection YAML in detections/ to a Lakewatch profile.
# The Lakewatch CLI's `apply` is idempotent: rules with the same displayName
# get updated rather than duplicated, so re-running this script is safe.
#
# Usage:
#   lib/apply-env.sh <profile>
#
# The profile is the Lakewatch CLI profile (see `lakewatch profile list`).
# The CLI must already be authenticated for that profile, either locally
# (`lakewatch profile add`) or in CI through DATABRICKS_HOST + LW_PAT env.
set -euo pipefail

profile="${1:?usage: apply-env.sh <profile>}"
cd "$(dirname "$0")/.."

failed=()
for yaml in $(find detections -name '*.yaml' -print | sort); do
  echo "[apply] $yaml -> $profile"
  if ! lakewatch --profile "$profile" apply "$yaml"; then
    failed+=("$yaml")
  fi
done

if [ ${#failed[@]} -ne 0 ]; then
  echo
  echo "FAILED to apply:"
  printf '  %s\n' "${failed[@]}"
  exit 1
fi

echo
echo "Applied $(find detections -name '*.yaml' | wc -l | tr -d ' ') detections to '$profile'."
