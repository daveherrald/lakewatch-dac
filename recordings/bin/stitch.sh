#!/usr/bin/env bash
# Stitch the 9 terminal scenes + 2 browser placeholders into one MP4 in
# the order DEMO.md describes. Output: recordings/videos/demo.mp4.
set -euo pipefail
cd "$(dirname "$0")/.."  # recordings/

mkdir -p videos
work=$(mktemp -d -t lw-stitch.XXXXXX)
trap 'rm -rf "$work"' EXIT

# Common encoding settings: H.264 yuv420p so the file plays in any browser.
COMMON=(-c:v libx264 -pix_fmt yuv420p -movflags +faststart -preset veryfast -crf 22)

gif_to_mp4() {
  local gif="$1" mp4="$2"
  ffmpeg -loglevel error -y -i "$gif" \
    -vf "fps=30,scale=2000:1100:force_original_aspect_ratio=decrease,pad=2000:1100:(ow-iw)/2:(oh-ih)/2:color=0x1e1e2e" \
    "${COMMON[@]}" "$mp4"
}

png_to_mp4() {
  local png="$1" mp4="$2" seconds="${3:-10}"
  ffmpeg -loglevel error -y -loop 1 -t "$seconds" -i "$png" \
    -vf "scale=2000:1100:force_original_aspect_ratio=decrease,pad=2000:1100:(ow-iw)/2:(oh-ih)/2:color=0x1e1e2e,format=yuv420p" \
    "${COMMON[@]}" -t "$seconds" "$mp4"
}

# Order matches DEMO.md. The two browser scenes (CI green PR comment,
# prod approval click) are filmed separately and stitched in by hand.
order=(
  "01-overview:gif"
  "02-existing-detection:gif"
  "03-validate:gif"
  "04-test:gif"
  "05-coverage:gif"
  "06-broken-pr:gif"
  "07-ci-green:placeholder"
  "08-merge-deploy:gif"
  "09-prod-approval:placeholder"
  "10-drift:gif"
  "10b-untracked:gif"
  "11-rollback:gif"
)

list="$work/concat.txt"
: > "$list"
i=0
for entry in "${order[@]}"; do
  name="${entry%%:*}"; kind="${entry##*:}"
  out=$(printf '%s/%02d-%s.mp4' "$work" "$i" "$name")
  case "$kind" in
    gif)
      gif="gifs/${name}.gif"
      [ -f "$gif" ] || { echo "[stitch] missing $gif"; exit 1; }
      gif_to_mp4 "$gif" "$out"
      ;;
    placeholder)
      png="placeholders/${name}.png"
      [ -f "$png" ] || { echo "[stitch] missing $png"; exit 1; }
      png_to_mp4 "$png" "$out" 10
      ;;
  esac
  echo "file '$out'" >> "$list"
  i=$((i+1))
done

ffmpeg -loglevel error -y -f concat -safe 0 -i "$list" -c copy videos/demo.mp4
echo "[stitch] wrote videos/demo.mp4 ($(du -h videos/demo.mp4 | cut -f1))"
