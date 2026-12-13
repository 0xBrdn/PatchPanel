# PatchPanel · 40-second trailer

**Concept** — Follow a light from a cable into a support desk, then use the lift doors to cut from Sentinel to Phantom. End on both debriefs. Keep each role's name visible during the cut so the edit reads as two single-player runs.

| Time | Picture and edit | On-screen copy | Sound |
| --- | --- | --- | --- |
| 00–03 | Black for six frames. Cut to **01-office**. Move slowly toward the dark desk. | ONE TOWER | Room tone, one alert. |
| 03–07 | Match the lead in **02-link** to its port in **03-rack**. Hold the link indicator for a beat. | EVERY CONNECTION COUNTS | Cable snap starts the rhythm. |
| 07–11 | Cyan cut into **04-dispatch**. Keep the affected desk name legible. | BLUE TEAM / SENTINEL | Two short dispatch tones. |
| 11–16 | Push into **05-restore**. Cut to **06-sentinel** when the status changes. | KEEP IT ONLINE | Keystrokes, a single confirmation chime. |
| 16–20 | Center the cabin in **07-lift**. Wipe across the join between its doors. Shift from cyan to magenta. | SAME BUILDING | Drop music on the door close. Lift bell on the cut. |
| 20–25 | Open on **08-gallery**. Move across the skyline toward Dispatch. | RED TEAM / PHANTOM | Rain, faster pulse. |
| 25–30 | Hold **09-seal**. Frame the confirmed checkpoint and suspicion meter together. | GET THE SEAL | One low beat with the confirmation. |
| 30–35 | Cut back to the office and then **10-phantom**. Split the two debriefs for the final second. | GET BACK | Accelerating footsteps, then silence. |
| 35–40 | Full [wordmark](../client/brand/patchpanel-logo.png) on navy. Leave the last two seconds still. | PATCHPANEL · CHOOSE YOUR SHIFT | A final connector click and the low tail of the lift bell. |

**Optional voice-over** — “One tower. Four services. When a desk goes dark, every second counts. Keep the network alive. Or take the other shift. Pick up the seal. Watch the clock. Make it back. PatchPanel. Choose your shift.”

## Capture the source frames

Run the [capture script](../client/tests/capture_trailer.gd) in a graphical session after the [source setup](../README.md). Use a fresh profile with default controls, standard motion and the intended operator appearance. Keep the game focused. The script drives the real game and writes ten numbered PNGs to `build/trailer/`. Running it again replaces those ten images. It uses empty progress keys and skips the sandbox.

```sh
godot --path client --resolution 1920x1080 --script res://tests/capture_trailer.gd
```

On a software renderer, add `--disable-render-loop` before `--path` to draw only the requested frames. The [capture workflow](../.github/workflows/capture.yml) uses this option and a virtual 1080p display. Download its **PatchPanel-captures** artifact to retrieve the PNGs.

For a timing check without rendering, run `godot --headless --path client --script res://tests/capture_trailer.gd -- --rehearse`. This checks the route and writes no images. The trailer requires the graphical captures or matching footage supplied by the editor.

## Edit and delivery

- Use a 1920 × 1080 timeline at 30 fps. Keep captions inside a 10% margin and hold terminal text for at least two seconds.
- With stills, limit crops to a slow 4–6% push. Use live clips when showing motion such as packet flow or closing doors. Preserve the actual HUD and score.
- Use the original [audio cues](../client/audio/) under the edit. Duck the room bed during voice-over. Leave the end card free of release dates until the distribution page is live.
- Export H.264 with stereo AAC. For the README, pick short, silent loops showing patching, a Sentinel repair and the Phantom return. The placeholders in the README use `docs/media/patching.gif`, `sentinel.gif` and `phantom.gif`.
