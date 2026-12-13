#!/usr/bin/env bash
# Create a silent, inline version of the published 40-second trailer.
set -euo pipefail
cd "$(dirname "$0")/../.."
source_file=${1:-dist/press/PatchPanel-Trailer.mp4}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# Hold a readable opening frame instead of the black fade-in. Preserve
# the time of every other cut and keep the last title until the loop.
ffmpeg -v error -i "$source_file" \
  -vf "trim=start=0.7:end=39.7,setpts=PTS-STARTPTS,tpad=start_mode=clone:start_duration=0.7:stop_mode=clone:stop_duration=0.3,fps=10,scale=768:432:flags=lanczos" \
  -frames:v 400 "$tmp/%03d.png"
test -f "$tmp/400.png"
img2webp -loop 0 -lossy -q 62 -m 5 -d 100 "$tmp"/*.png -o "$tmp/trailer.webp"
mkdir -p docs/media
mv "$tmp/trailer.webp" docs/media/trailer.webp
