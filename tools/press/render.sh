#!/bin/bash
# Run from the repository root on macOS, with captured media in build/trailer.
set -euo pipefail
export PATCHPANEL_CUT="${1:-original}"
frames=1200
case "$PATCHPANEL_CUT" in
  pulse)
    film=PatchPanel-Pulse.mp4
    title="Pulse"
    score=pulse
    gain=-2.35
    quality=15 ;;
  showcase)
    film=PatchPanel-Deux-Camps.mp4
    title="Un réseau, deux camps"
    score=showcase
    gain=-1.7
    quality=15
    frames=2070 ;;
  original)
    film=PatchPanel-Trailer.mp4
    title="Choose Your Shift"
    score=crossfade
    gain=-3.0
    quality=14 ;;
  after-hours)
    film=PatchPanel-After-Hours.mp4
    title="After Hours"
    score=after-hours
    gain=-1.7
    quality=15 ;;
  *) echo "Usage: $0 [original|after-hours|showcase|pulse]" >&2; exit 2 ;;
esac
out=dist/press
src=build/trailer
mkdir -p "$out" "$src"
takes=(office plant lift walk rack gallery)
if [[ "$PATCHPANEL_CUT" == pulse ]]; then
  takes+=(fabric rotors console plug looks sweep visor)
fi
for take in "${takes[@]}"; do
  for i in {0..83}; do
    frame=$(printf "%s/%s/%03d.jpg" "$src" "$take" "$i")
    test -s "$frame" || { echo "Missing $frame" >&2; exit 1; }
  done
done
stills=(00-launch 01-office 01b-district 01c-overview 02-link 03-rack 03b-cooling 03c-plant
        04-dispatch 05-restore 06-sentinel 07-lift 08-gallery 08b-skyline 09-seal 10-phantom)
if [[ "$PATCHPANEL_CUT" == pulse ]]; then
  stills=(socket connected 05-restore cone watch alert critical)
elif [[ "$PATCHPANEL_CUT" == showcase ]]; then
  stills+=(skin0 skin4 skin1 skin3 port lead socket connected sweep cctv cone watch alert critical kit)
fi
pngs=()
for still in "${stills[@]}"; do
  file="$src/$still.png"
  test -s "$file" || { echo "Missing $file" >&2; exit 1; }
  pngs+=("$file")
done
if [[ "$PATCHPANEL_CUT" == pulse ]]; then
  python3 tools/press/pulse.py
else
  python3 tools/press/score.py
fi
cp tools/press/Trailer.swift "$src/main.swift"
swiftc -module-cache-path build/swift-cache -O "$src/main.swift" tools/press/Pulse.swift -o "$src/cut"
tmp=$(mktemp -d "$out/encode.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
if [[ "$PATCHPANEL_CUT" == pulse ]]; then
  "$src/cut" cover
  cp "$src/preview-cover.png" "$tmp/PatchPanel-Pulse.png"
elif [[ "$PATCHPANEL_CUT" == original ]]; then
  zip -q -j -X -1 "$tmp/PatchPanel-Screenshots.zip" "${pngs[@]}"
fi
"$src/cut" | ffmpeg -y -v warning -nostats -f rawvideo -pixel_format bgra \
  -video_size 1920x1080 -framerate 30 -i pipe:0 -i "$src/$score.wav" \
  -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' \
  -colorspace bt709 -color_trc bt709 -color_primaries bt709 \
  -c:v libx264 -preset fast -crf "$quality" -g 60 -c:a aac -b:a 320k -af "volume=${gain}dB" \
  -movflags +faststart -metadata title="PatchPanel — $title" \
  -metadata comment="Godot Forward+ gameplay. Original score — $score." "$tmp/$film"
test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$tmp/$film")" = "$frames"
mv "$tmp"/PatchPanel-* "$out/"
