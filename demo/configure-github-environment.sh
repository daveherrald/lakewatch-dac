#!/usr/bin/env bash
# Configure the 'production' GitHub Environment so deploy-prod.yml requires
# manual approval before any job runs. Idempotent.
#
# Usage:
#   demo/configure-github-environment.sh
#
# Requires the gh CLI authenticated to a user with admin rights on the repo.
set -euo pipefail

REPO="${REPO:-daveherrald/lakewatch-detections}"
ENV_NAME="production"

owner=${REPO%/*}
name=${REPO#*/}

echo "[gh] creating or updating environment '$ENV_NAME' on $REPO"

# Pick a reviewer = the repo owner (the deck author should self-approve in the demo).
reviewer_id=$(gh api "/users/$owner" --jq .id)

gh api -X PUT "repos/$REPO/environments/$ENV_NAME" \
  -f wait_timer=0 \
  -f prevent_self_review=false \
  --input - <<JSON
{
  "wait_timer": 0,
  "prevent_self_review": false,
  "reviewers": [
    { "type": "User", "id": $reviewer_id }
  ],
  "deployment_branch_policy": {
    "protected_branches": false,
    "custom_branch_policies": true
  }
}
JSON

# Allow only main to deploy.
echo "[gh] restricting deploys from this environment to the 'main' branch"
gh api -X POST "repos/$REPO/environments/$ENV_NAME/deployment-branch-policies" \
  -f name=main >/dev/null 2>&1 || true

echo "[gh] done. Set repo secrets next:"
cat <<'NOTE'

  gh secret set DEV_DATABRICKS_HOST  --body "https://<dev-host>.cloud.databricks.com"
  gh secret set DEV_DATABRICKS_PAT   --body "dapi..."
  gh secret set DEV_DATABRICKS_WAREHOUSE_ID --body "<id>"
  gh secret set PROD_DATABRICKS_HOST --body "https://<prod-host>.cloud.databricks.com" --env production
  gh secret set PROD_DATABRICKS_PAT  --body "dapi..." --env production

(--env production scopes the secret to the protected environment.)
NOTE
