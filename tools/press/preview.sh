#!/usr/bin/env bash
# Build the README loop from Pulse. Keep the high-resolution master intact.
set -euo pipefail
cd "$(dirname "$0")/../.."
source_file=${1:-docs/media/PatchPanel-Pulse.mp4}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p docs/media
# Cut on bars at 150 BPM. Keep the camera moving during the whole loop.
ffmpeg -v error -i "$source_file" -filter_complex "
  [0:v]fps=10,select='between(n,0,15)+between(n,32,47)+between(n,64,95)+between(n,240,255)+between(n,352,367)',
  setpts=N/(10*TB),scale=768:432:flags=lanczos,split[inline][gif];
  [gif]scale=640:360:flags=lanczos,split[video][colors];
  [colors]palettegen=stats_mode=full[pal];
  [video][pal]paletteuse=dither=bayer:bayer_scale=4[out]" \
  -map '[inline]' "$tmp/%03d.png" \
  -map '[out]' -loop 0 "$tmp/pulse-preview.gif"
test "$(ffprobe -v error -show_entries stream=nb_frames -of csv=p=0 "$tmp/pulse-preview.gif")" = 96
img2webp -loop 0 -lossy -q 64 -m 5 -d 100 "$tmp"/*.png -o "$tmp/trailer.webp"
mv "$tmp/trailer.webp" docs/media/trailer.webp
mv "$tmp/pulse-preview.gif" docs/media/pulse-preview.gif
