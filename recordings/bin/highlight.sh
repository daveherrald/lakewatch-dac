#!/usr/bin/env bash
# Build a ~90s highlight reel: tail-end of each scene's gif (where the
# punchline lives) concatenated into recordings/videos/highlight.mp4.
set -euo pipefail
cd "$(dirname "$0")/.."  # recordings/

mkdir -p videos
work=$(mktemp -d -t lw-highlight.XXXXXX)
trap 'rm -rf "$work"' EXIT

COMMON=(-c:v libx264 -pix_fmt yuv420p -movflags +faststart -preset veryfast -crf 22)

# (name, kind, take_seconds, full_or_tail)
# tail = take the last N seconds of the gif. full = take the whole thing
# (used for placeholders and very short scenes).
plan=(
  "01-overview:gif:7:tail"
  "02-existing-detection:gif:7:tail"
  "03-validate:gif:9:tail"
  "04-test:gif:8:tail"
  "05-coverage:gif:7:full"
  "06-broken-pr:gif:9:tail"
  "07-ci-green:placeholder:7:full"
  "08-merge-deploy:gif:8:tail"
  "09-prod-approval:placeholder:7:full"
  "10-drift:gif:13:tail"
  "10b-untracked:gif:7:tail"
  "11-rollback:gif:8:tail"
)

list="$work/concat.txt"
: > "$list"
i=0
for entry in "${plan[@]}"; do
  IFS=":" read -r name kind take mode <<<"$entry"
  out=$(printf '%s/%02d-%s.mp4' "$work" "$i" "$name")

  case "$kind" in
    gif)
      gif="gifs/${name}.gif"
      [ -f "$gif" ] || { echo "missing $gif"; exit 1; }
      if [ "$mode" = "tail" ]; then
        dur=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$gif")
        start=$(awk -v d="$dur" -v t="$take" 'BEGIN { s=d-t; if(s<0)s=0; print s }')
        ffmpeg -loglevel error -y -ss "$start" -i "$gif" -t "$take" \
          -vf "fps=30,scale=2000:1100:force_original_aspect_ratio=decrease,pad=2000:1100:(ow-iw)/2:(oh-ih)/2:color=0x1e1e2e" \
          "${COMMON[@]}" "$out"
      else
        ffmpeg -loglevel error -y -i "$gif" -t "$take" \
          -vf "fps=30,scale=2000:1100:force_original_aspect_ratio=decrease,pad=2000:1100:(ow-iw)/2:(oh-ih)/2:color=0x1e1e2e" \
          "${COMMON[@]}" "$out"
      fi
      ;;
    placeholder)
      png="placeholders/${name}.png"
      [ -f "$png" ] || { echo "missing $png"; exit 1; }
      ffmpeg -loglevel error -y -loop 1 -t "$take" -i "$png" \
        -vf "scale=2000:1100:force_original_aspect_ratio=decrease,pad=2000:1100:(ow-iw)/2:(oh-ih)/2:color=0x1e1e2e,format=yuv420p" \
        "${COMMON[@]}" -t "$take" "$out"
      ;;
  esac
  echo "file '$out'" >> "$list"
  i=$((i+1))
done

ffmpeg -loglevel error -y -f concat -safe 0 -i "$list" -c copy videos/highlight.mp4
dur=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 videos/highlight.mp4)
size=$(du -h videos/highlight.mp4 | cut -f1)
printf "[highlight] wrote videos/highlight.mp4 (%.1fs, %s)\n" "$dur" "$size"
