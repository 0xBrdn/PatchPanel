<p align="center">
  <img src="client/brand/patchpanel-logo.png" width="820" alt="PatchPanel">
</p>

<h1 align="center">One tower. Two teams. Every connection counts.</h1>

<p align="center">
  <strong>Isometric network simulation · Single player · 28 missions · 3 sandbox maps</strong><br>
  <a href="https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-Trailer.mp4">Watch the trailer</a> ·
  <a href="https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-Screenshots.zip">Screenshots</a> ·
  <a href="https://github.com/0xBrdn/PatchPanel/releases">Releases</a> ·
  <a href="docs/gameplay.md">Field guide</a> ·
  <a href="docs/terminal.md">Terminal reference</a> ·
  <a href="docs/architecture.md">Architecture</a>
</p>

A support desk goes dark. Upstairs, a courier is waiting for a seal. The clock keeps running while you wait for the lift.

**PatchPanel** puts you on the floor of a working network. Walk a cable from a desk to a wall jack, open the rack and watch the link come alive. A switch setting can change which machines communicate. A workstation taken offline can save an incident response or cost you a checkpoint.

<!-- Gameplay GIF slot 1. Add docs/media/patching.gif and uncomment the image.
![A patch lead clicks into J1 and the rack lights up](docs/media/patching.gif)
-->

## Choose your shift

| | Blue Team · Sentinel | Red Team · Phantom |
| --- | --- | --- |
| Your job | Keep four services online during a cascade of incidents. | Carry a sealed assignment through the tower and return to reception. |
| Your tools | Dispatch, incident reports, local repairs and the `soc` console | Field kit, checkpoint map, limited charges and the `op` console |
| Your trade-off | Isolating a station buys time but lowers uptime. | Running saves time but increases suspicion. |
| First assignment | **First Shift** · Get the support desk back online. | **Visitor** · Retrieve the gallery seal and bring it home. |

Each track has six missions and its own progression. The opposing team is part of the scenario. **Classics** preserves the eight original chapters and eight skirmishes. Prefer to experiment? Take a sandbox apart, save it and try a different layout.

<!-- Gameplay GIF slot 2. Add docs/media/sentinel.gif and docs/media/phantom.gif.
<p align="center">
  <img src="docs/media/sentinel.gif" width="48%" alt="Sentinel restoring a workstation">
  <img src="docs/media/phantom.gif" width="48%" alt="Phantom returning from the gallery">
</p>
-->

## Play a desktop build

**1.0.0-rc.2** is a test build. Choose the archive for your system under [Releases → Assets](https://github.com/0xBrdn/PatchPanel/releases). Extract the entire archive into a new folder. Godot, Python and the scenarios are included. Keep the files together.

| Platform | Archive ending | Launch |
| --- | --- | --- |
| Windows x64 | `Windows-x86_64.zip` | Select **Extract All** and open `PatchPanel.exe`. |
| macOS Apple Silicon | `macOS-arm64.zip` | Unzip and open `PatchPanel.app`. This test build has a local signature only. Gatekeeper may block downloaded copies. |
| Linux x64 | `Linux-x86_64.tar.gz` | Extract with `tar -xzf <archive>`, enter the `PatchPanel` directory and run `./PatchPanel.x86_64`. |

For your first cable, select **Missions → Classics → Day one**. Walk with **WASD**, **ZQSD** or the arrow keys. Press **E** to interact, **Tab** to complete a command and **Esc** to return to the floor. **G** opens the team tools. Configure keys, operator appearance, audio and accessibility under **Settings**.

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
