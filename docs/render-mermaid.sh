#!/usr/bin/env bash
# Render every .mmd file in this directory to a same-named .png using
# mermaid-cli. Install with: brew install mermaid-cli
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v mmdc >/dev/null 2>&1; then
  echo "mmdc (mermaid-cli) not on PATH. Install with: brew install mermaid-cli"
  exit 2
fi

# mmdc bundles Puppeteer which expects its own Chromium download. On macOS
# we point it at the system Chrome instead so the script works without an
# extra ~150MB browser install.
if [ -z "${PUPPETEER_EXECUTABLE_PATH:-}" ] && [ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]; then
  export PUPPETEER_EXECUTABLE_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
fi

for src in *.mmd; do
  out="${src%.mmd}.png"
  mmdc -i "$src" -o "$out" -t dark -b transparent --width 1600
  echo "wrote $(pwd)/$out"
done
