# PatchPanel · Choose Your Shift

[Watch the 40-second trailer](https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-Trailer.mp4) · [Download all 16 screenshots](https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-Screenshots.zip)

The cut alternates between recorded play, still frames of the game UI and animated typography. The wider shots use the game’s isometric camera, with the HUD hidden for cinematic takes. The room geometry, surrounding district, lights and weather are rendered in Godot 4.7.2 Forward+. The music is an original 120 BPM instrumental, **Crossfade**. The mix contains no sampled alarms or third-party music.

## Cut sheet

| Time | Picture | Story |
| --- | --- | --- |
| 0–5.2 s | Push from the district into the office. Follow the operator carrying a cable. | One tower. A dead link. |
| 5.2–9.8 s | Connection confirmed. Open SW1 and type a status query. | A physical connection has consequences on the network. |
| 9.8–14.6 s | Cyan socket animation, then a descending move over the cooling plant. | Sentinel keeps services online. |
| 14.6–20 s | Dispatch, workstation restore and the Blue debrief. | Bring the support desk back. |
| 20–27.5 s | Magenta title, ride from G to L1 and a pullback over the rainy skyline. | Phantom needs a seal from dispatch. |
| 27.5–33.5 s | Collect at the console, return objective, then the Red debrief. | Get the seal back to reception. |
| 33.5–40 s | Moving split screen and a cable trace into the wordmark. | Choose your shift. |

## Record the game

Use the [source setup](../README.md#run-from-source), a fresh profile and a display large enough for the chosen window. Keep the default controls, lighting, district detail and motion settings. The scripts use an empty progress key. Run from the repository root. Files with the same names under `build/trailer` are replaced.

```sh
godot --headless --path client --import
godot --path client --resolution 2560x1440 --rendering-method forward_plus \
  --script res://tests/capture_trailer.gd
for take in office plant walk rack lift gallery; do
  godot --path client --resolution 1920x1080 --rendering-method forward_plus \
    --fixed-fps 30 --disable-render-loop --audio-driver Dummy \
    --script res://tests/capture_motion.gd -- --take="$take"
done
```

The [stills workflow](../.github/workflows/capture.yml) uses separate sessions to keep long video readbacks out of timed missions. Its six chapters are `brand`, `classic`, `plant`, `sentinel`, `phantom` and `report`. The last chapter plays Visitor in real time, checks for a Phantom win and opens the saved result in the game’s debrief screen for rendering. The gameplay and results are separate runs. Use `-- --rehearse` with the headless stills script to verify the route without writing images.

The [footage workflow](../.github/workflows/motion.yml) records 84 frames per take. For an edit from Actions artifacts, extract the six `stills-*` archives together into `build/trailer/`. Extract each `take-*` artifact into the folder named after the take, for example `build/trailer/lift/000.jpg` through `083.jpg`. Check for a full set before editing. The runners use Vulkan software rendering. A hardware GPU may produce small variations in shadows and glow.

## Rebuild the edit

The press tools are separate from the game build. Use macOS with Swift, Core Graphics, Avenir Next and Menlo, plus Python 3 with NumPy, FFmpeg with libx264, ffprobe and zip.

```sh
bash tools/press/render.sh
```

The [edit](../tools/press/Trailer.swift) uses the native 1080p motion frames and higher-resolution stills. The [score](../tools/press/score.py) is synthesized in stereo at 48 kHz. The renderer writes a 1,200-frame H.264/AAC film and a ZIP containing only the 16 named PNGs to `dist/press/`. To inspect individual frames without a full encode, run `build/trailer/cut 1.4 8.5 23.2 37.5` after compilation. The arguments are seconds.

## Refresh the README preview

The [README](../README.md) embeds the full 40 seconds of [Pulse](#pulse) as a silent loop. The [WebP](media/pulse-40s.webp) and [GIF](media/pulse-40s.gif) cover the same timeline. Select the animation to download the MP4 with sound. Only the MP4 and the downloadable GIF use Git LFS, so the preview works in a source checkout without LFS.

To regenerate the preview and GIF, install FFmpeg, the WebP tools and Git LFS. From the repository root, run

```sh
git lfs pull --include="docs/media/PatchPanel-Pulse.mp4"
bash tools/press/preview.sh
webpmux -info docs/media/pulse-40s.webp | head
git lfs ls-files
```

The [preview script](../tools/press/preview.sh) samples the entire film at 10 fps. It writes 400 frames at 768 × 432 for the page and 640 × 360 for the GIF. When replacing Pulse, copy the finished MP4 to `docs/media/PatchPanel-Pulse.mp4` before rebuilding the previews. The original RC2 video and screenshots remain on the tagged release.

## After Hours · alternate cut

Run `bash tools/press/render.sh after-hours` with the same capture set and the WAV files under `client/audio/`. This creates `dist/press/PatchPanel-After-Hours.mp4` separately from the release trailer and screenshots.

The opening countdown illustrates the full-outage rule from [Last Line](../scenarios/operations/b06-last-line.yaml). The route graphic follows the five checkpoints of [Midnight Protocol](../scenarios/operations/r06-midnight-protocol.yaml). Both are motion graphics. The playable footage and results come from the office tutorial, First Shift and Visitor. The stereo mix layers an original score with in-game footsteps, patching, typing, lift movement and completion sounds.

## Un réseau, deux camps · French gameplay trailer

This 69-second edit combines the original takes with 15 additional 1440p stills. Run the **Trailer captures** workflow with `chapter=showcase` and extract the PNGs from the four artifacts into `build/trailer/` alongside the original captures. The [capture script](../client/tests/capture_showcase.gd) plays through real scenarios with blank progress keys. Use an empty Godot user profile for operator changes.

```sh
bash tools/press/render.sh showcase
```

The output is `dist/press/PatchPanel-Deux-Camps.mp4` (2,070 frames). The opening compares the two roles. The operator sequence crops the in-game settings screen. Small Office demonstrates a workstation connection, wall jack and rack check. First Shift shows recovery. Camera Blind Spot Run shows the camera and its viewing cone. Midnight Protocol supplies the three suspicion readings. Visitor ends with the lift, retrieval and return to reception. The labels, enlarged gauge and cone outline are editorial overlays. The three floors appear together before the closing logo.

The original and After Hours edits remain available via their existing render commands.

## Pulse

[Pulse](../tools/press/Pulse.swift) is a 40-second montage of PatchPanel’s hardware, operators and environments. It combines recorded gameplay and interface crops with [seven cinematic takes](../client/tests/capture_details.gd) staged inside Godot. The close-ups use the game’s models and shaders with a separate camera. The split screens, wardrobe labels, enlarged command lines, surveillance graphics and suspicion meter are editorial overlays. The three readings come from actual Midnight Protocol captures.

Run **Gameplay footage** once with `reel=gameplay` and once with `reel=details`. The latter also supports a single retake via `detail`. Extract each of the 13 motion artifacts to its own directory as described above. Run **Trailer captures** with `chapter=sentinel` and again with `chapter=showcase`. Extract the PNGs into `build/trailer/`. This edit uses `05-restore`, `socket`, `connected`, `cone`, `watch`, `alert` and `critical`.

```sh
bash tools/press/render.sh pulse
```

The [stereo score](../tools/press/pulse.py) runs at 150 BPM, with 12 video frames per beat. It mixes synthesized instruments with original game sounds from `client/audio/`. The outputs are `dist/press/PatchPanel-Pulse.mp4` (1080p, 30 fps, 48 kHz stereo) and `dist/press/PatchPanel-Pulse.png` (full-size thumbnail). To check the thumbnail and individual frames after compilation, run `PATCHPANEL_CUT=pulse build/trailer/cut cover 1.3 7.6 15.8 28.9 38.5`.
