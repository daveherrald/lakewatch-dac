#!/usr/bin/env bash
# Render the workflow diagram from docs/workflow.mmd to docs/workflow.png
# using mermaid-cli. Install with: npm install -g @mermaid-js/mermaid-cli
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v mmdc >/dev/null 2>&1; then
  echo "mmdc (mermaid-cli) not on PATH. Install with: npm install -g @mermaid-js/mermaid-cli"
  exit 2
fi

mmdc -i workflow.mmd -o workflow.png -t dark -b transparent --width 1600
echo "wrote $(pwd)/workflow.png"
