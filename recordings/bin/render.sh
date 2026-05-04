#!/usr/bin/env bash
# Render every detection-as-code tape. Runs serially because several tapes
# mutate either the local detections/ tree or the lakewatch-lab workspace.
#
# Pre-requisites:
#   - lakewatch CLI on PATH, profile 'lakewatch-lab' authenticated.
#   - The 'recordings/bin' wrapper zsh on PATH (this script handles that).
#   - VHS, bat, jq, tree on PATH.
#
# Usage:
#   recordings/bin/render.sh
set -euo pipefail
cd "$(dirname "$0")/../.."  # detection-as-code repo root

PROFILE="lakewatch-lab"
export PATH="$PWD/recordings/bin:$PATH"

phase() { echo; echo "=== $* ==="; }

phase "clean local artifacts so the tree scene is uncluttered"
find . -name __pycache__ -type d -prune -exec rm -rf {} +

phase "teardown any prior demo state"
./demo/teardown-demo-state.sh "$PROFILE" || true

phase "apply baseline detections"
./lib/apply-env.sh "$PROFILE"

# Parallel-safe scenes (read-only against detections/). Each writes its own gif.
phase "render read-only scenes (01, 02, 04, 05) in parallel"
PIDS=()
for tape in recordings/tapes/01-overview.tape \
            recordings/tapes/02-existing-detection.tape \
            recordings/tapes/04-test.tape \
            recordings/tapes/05-coverage.tape; do
  vhs "$tape" >/dev/null 2>&1 &
  PIDS+=($!)
done
wait "${PIDS[@]}"

# Mutating scenes run serially. 03 mutates password-spraying.yaml in place,
# 06 creates impossible-travel.yaml. Both restore at end of tape.
phase "render 03-validate (in-place YAML edit)"
vhs recordings/tapes/03-validate.tape >/dev/null 2>&1

phase "render 06-broken-pr (linter catches mistakes)"
vhs recordings/tapes/06-broken-pr.tape >/dev/null 2>&1

phase "render 08-merge-deploy (apply impossible-travel)"
vhs recordings/tapes/08-merge-deploy.tape >/dev/null 2>&1

phase "stage drift + rogue rule, render 10-drift"
./demo/setup-demo-state.sh "$PROFILE"
vhs recordings/tapes/10-drift.tape >/dev/null 2>&1

# Scene 10's apply-env reconciled the disabled rule but left the
# rogue rule alone. 10b shows untracked-check finding it and the
# operator deleting it.
phase "render 10b-untracked (no rule body has source YAML)"
vhs recordings/tapes/10b-untracked.tape >/dev/null 2>&1
# Trim the eventual-consistency wait between delete and the second
# untracked-check so the viewer doesn't sit through 45s of dead time.
if [ -f recordings/gifs/10b-untracked.gif ]; then
  ffmpeg -loglevel error -i recordings/gifs/10b-untracked.gif -filter_complex \
    "[0:v]trim=0:32,setpts=PTS-STARTPTS[a]; \
     [0:v]trim=32:33,setpts=PTS-STARTPTS[b]; \
     [0:v]trim=77,setpts=PTS-STARTPTS[c]; \
     [a][b][c]concat=n=3:v=1,split[s0][s1]; \
     [s0]palettegen=stats_mode=diff[p]; \
     [s1][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle" \
    -y recordings/gifs/10b-untracked.tmp.gif >/dev/null 2>&1 \
    && mv recordings/gifs/10b-untracked.tmp.gif recordings/gifs/10b-untracked.gif
fi

phase "render 11-rollback (version increments)"
vhs recordings/tapes/11-rollback.tape >/dev/null 2>&1

phase "final teardown"
./demo/teardown-demo-state.sh "$PROFILE" || true

phase "done"
ls -lh recordings/gifs/
