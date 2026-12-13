<p align="center">
  <img src="client/brand/patchpanel-logo.png" width="510" alt="PatchPanel">
</p>

<h1 align="center">One tower. Two teams. Every connection counts.</h1>

<p align="center">
  <strong>Single-player 3D network simulation · 28 missions · 3 sandbox maps</strong><br>
  <a href="#play-a-desktop-build">Download</a> ·
  <a href="docs/gameplay.md">Field guide</a> ·
  <a href="docs/terminal.md">Terminal commands</a> ·
  <a href="#run-from-source">Run from source</a> ·
  <a href="docs/architecture.md">Architecture</a>
</p>

<p align="center">
  <a href="https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-Trailer.mp4"><img src="docs/media/trailer.webp" width="768" alt="PatchPanel trailer. Connect the office rack, restore a service with Sentinel and ride the lift to the gallery with Phantom."></a>
</p>
<p align="center">
  <strong><a href="https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-Trailer.mp4">▶ Trailer with sound · 1080p MP4 · 40 s</a></strong> ·
  <a href="docs/trailer.md#cut-sheet">Scene guide</a> ·
  <a href="https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-Screenshots.zip">16 screenshots</a><br>
  <sub>The inline preview loops silently. Select the image for the full soundtrack.</sub>
</p>

A support desk goes dark. A sealed assignment waits upstairs. The clock keeps running while you wait for the lift.

In **PatchPanel**, you walk the network. Carry a cable from a workstation to a wall jack, open the rack and watch the link come alive. Change a VLAN and the devices that can reach each other change with it. Your next move depends on whose shift you picked.

## Choose your shift

| | Blue Team · Sentinel | Red Team · Phantom |
| --- | --- | --- |
| Your job | Keep four services online during a cascade of incidents. | Carry a sealed assignment through the tower and return to reception. |
| Your tools | Dispatch, incident reports, local repairs and the `soc` console | Field kit, checkpoint map, limited charges and the `op` console |
| Your trade-off | Isolating a station buys time but lowers uptime. | Running saves time but increases suspicion. |
| First assignment | **First Shift** · Get the support desk back online. | **Visitor** · Retrieve the gallery seal and bring it home. |

Each track has six missions and its own progression. The opposing team is part of the scenario. **Classics** preserves the eight original chapters and eight skirmishes. Prefer to experiment? Take a sandbox apart, save it and try a different layout.

## Play a desktop build

[**1.0.0-rc.2**](https://github.com/0xBrdn/PatchPanel/releases/tag/v1.0.0-rc.2) is the current **prerelease**. Download the archive for your platform below. No GitHub account is required. Godot, Python and the scenarios are bundled. Extract the whole archive into a new folder and keep the files together.

| Download | Start the game |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-1.0.0-rc.2-Windows-x86_64.zip) | Select **Extract All** and open `PatchPanel.exe` inside the PatchPanel folder. |
| [macOS Apple Silicon · ZIP](https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-1.0.0-rc.2-macOS-arm64.zip) | Unzip and open `PatchPanel.app`. |
| [Linux x64 · tar.gz](https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-1.0.0-rc.2-Linux-x86_64.tar.gz) | Extract with your archive manager, enter the PatchPanel directory and run `./PatchPanel.x86_64`. |

Windows builds are unsigned. The macOS build has an ad hoc signature and has not been notarized. Your OS may block a downloaded copy. [Archive checksums](https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/SHA256SUMS) · [Release notes](docs/release-notes.md) · [What was tested](docs/audit.md)

### First five minutes

1. Select **Missions → Classics → Day one** for the wiring tutorial, or **Continue** to start your team's next operation.
2. Walk with **WASD**, **ZQSD** or the arrow keys. Press **E** near the highlighted station. Connect a lead by clicking a port.
3. Press **Tab** to complete a terminal command and **Enter** to run it. **Esc** returns you to the floor. **G** opens the team tools.

Use **Settings** to rebind controls, customize your operator and adjust audio, lighting and accessibility. The [field guide](docs/gameplay.md) covers the lifts, mission clocks and sandbox saves.

## Run from source

Use **Godot 4.7.2 stable** and **Python 3.12**. From the repository root on macOS or Linux, run

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
godot --headless --path client --import
godot --path client
```

On Windows, run these commands in PowerShell with Godot on your PATH.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[test]'
godot --headless --path client --import
godot --path client
```

You can also open [project.godot](client/project.godot) in Godot and press **F5**. The client starts a local simulation for each mission. In-game devices, commands, traffic and files live in the simulation. No external targets or accounts are required.

## Inside the project

Godot draws the cutaway tower, animates the operator and renders traffic on physical cables. The Python simulation owns switching, mission rules, packet captures and scoring. A local bridge sends confirmed changes back to the client.

- [Player guide and all 28 missions](docs/gameplay.md) · [Terminal commands](docs/terminal.md)
- [Architecture and tests](docs/architecture.md) · [Bridge protocol](docs/bridge-protocol.md) · [Rendering](docs/decisions/0001-renderer.md)
- [Release audit](docs/audit.md) · [Build and distribution](docs/releasing.md) · [Release notes](docs/release-notes.md)
- [40-second trailer and capture instructions](docs/trailer.md) · [Brand assets](client/brand/)

## Player license

© 2026 BRODIN Maxime. All rights reserved. You may install, play and back up your copy for personal, non-commercial use. Private play includes the built-in editor and sandbox. Please link to the official release. Redistribution of the game, its assets or modified builds requires written permission. Third-party terms and rights already granted on earlier copies remain in effect.

[PatchPanel Player License](LICENSE) · [Credits and third-party notices](CREDITS.md)
