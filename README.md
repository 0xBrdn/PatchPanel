<p align="center">
  <img src="client/brand/patchpanel-logo.png" width="420" alt="PatchPanel">
</p>

<p align="center">
  <strong>A single-player 3D network simulator built with Godot and Python</strong><br>
  28 missions &nbsp;·&nbsp; 3 sandbox maps &nbsp;·&nbsp; Windows, macOS &amp; Linux
</p>

<p align="center">
  <a href="https://media.githubusercontent.com/media/0xBrdn/PatchPanel/main/docs/media/PatchPanel-Pulse.mp4">
    <picture>
      <source type="image/webp" srcset="docs/media/pulse-40s.webp">
      <img src="docs/media/pulse-40s.gif" width="768" alt="PatchPanel — Pulse. Full 40-second gameplay trailer featuring Sentinel, Phantom, operator customization, patching and surveillance.">
    </picture>
  </a>
</p>

<p align="center">
  <a href="https://media.githubusercontent.com/media/0xBrdn/PatchPanel/main/docs/media/PatchPanel-Pulse.mp4"><strong>↓ Download Pulse · MP4 with sound</strong></a> &nbsp;·&nbsp;
  <a href="#play-a-desktop-build"><strong>Download the game</strong></a> &nbsp;·&nbsp;
  <a href="#inside-the-project"><strong>Explore the code</strong></a><br>
  <sub>Silent loop above · MP4 in 1080p stereo &nbsp; | &nbsp; <a href="https://media.githubusercontent.com/media/0xBrdn/PatchPanel/main/docs/media/pulse-40s.gif">Full GIF · 40 s</a> · <a href="https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-Screenshots.zip">16 screenshots</a></sub>
</p>

## One tower, two shifts

A workstation goes offline. You can trace the cable across the room, follow the wiring through a patch panel and check the switch from its console. In **PatchPanel**, the cable in your hand and the port in your terminal belong to the same simulated network.

| | 🔵 Sentinel · Blue Team | 🔴 Phantom · Red Team |
| --- | --- | --- |
| **Goal** | Keep services running as incidents unfold. | Carry a sealed assignment through the tower and get back out. |
| **Tools** | Dispatch, incident logs, local repairs and the `soc` console | Scout and courier kits, checkpoint map and the `op` console |
| **Trade-off** | Isolating a workstation buys time but cuts uptime. | Sprinting saves time but raises suspicion. |
| **First mission** | *First Shift* — restore the support desk. | *Visitor* — retrieve a seal from the gallery. |

Each role has **six solo operations**. Classics adds eight campaign chapters and eight skirmishes. Three untimed sandboxes let you experiment with layouts, save the network and revisit it later.

[Mission directory](docs/gameplay.md) · [Terminal reference](docs/terminal.md) · [Behind the trailer](docs/trailer.md#pulse)

## Play a desktop build

**[v1.0.0-rc.2](https://github.com/0xBrdn/PatchPanel/releases/tag/v1.0.0-rc.2) · Public prerelease**

The desktop builds include Godot, Python and the scenarios. Extract the entire archive and keep its contents together.

| Download | Start the game |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-1.0.0-rc.2-Windows-x86_64.zip) | Select **Extract All** and open `PatchPanel.exe` inside the PatchPanel folder. |
| [macOS Apple Silicon · ZIP](https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-1.0.0-rc.2-macOS-arm64.zip) | Unzip and open `PatchPanel.app`. |
| [Linux x64 · tar.gz](https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/PatchPanel-1.0.0-rc.2-Linux-x86_64.tar.gz) | Extract with your archive manager, enter the PatchPanel directory and run `./PatchPanel.x86_64`. |

Windows builds are unsigned. The macOS build has an ad hoc signature and has not been notarized. Your OS may block a downloaded copy. [Archive checksums](https://github.com/0xBrdn/PatchPanel/releases/download/v1.0.0-rc.2/SHA256SUMS) · [Release notes](docs/release-notes.md) · [What was tested](docs/audit.md)

**New to networking?** Start with **Missions → Classics → Day one**. Move with **WASD**, **ZQSD** or the arrow keys. Press **E** near a station and click a port to connect a lead. In a terminal, **Tab** completes a command and **Enter** runs it. **Esc** returns to the floor.

## Inside the project

**What happens when you plug in a cable?** Godot sends the selected endpoints to Python. The simulation follows the rear wiring, updates link state and checks the mission objectives. The rack lights, terminal output and score all reflect that decision.

[Follow the wiring model](src/patchpanel/core/cabling.py) → [Read the scenario](scenarios/campaign/01-small-office-lan-and-cabling.yaml) → [Inspect the integration test](tests/test_campaign_chapter_one.py)

| Engineering area | Implementation |
| --- | --- |
| **3D client** | [Godot and GDScript](client/) render the cutaway floors, animated operators and [traffic on routed cables](client/cables/routed_cable.gd). |
| **Network simulation** | [Python models](src/patchpanel/network/) handle switching, VLANs and routing. The [command interpreters](src/patchpanel/cli/) read and modify those same device models. |
| **Client communication** | A [local WebSocket bridge](docs/bridge-protocol.md) sends an initial snapshot and incremental updates at 30 Hz. A pipe transport handles restricted environments. |
| **Scenario design** | [YAML missions](scenarios/operations/) define objectives and layouts. [Role rules](src/patchpanel/core/operations.py) track uptime, checkpoints and suspicion. |

### Release verification

The [RC2 audit](docs/audit.md) records **1,094 passing Python tests** and **121 passing Godot scripts**. The desktop builds launched all 28 missions and three sandbox maps on each target platform. Three scripted playthroughs reached the debrief in the game client.

[Architecture](docs/architecture.md) · [Rendering decisions](docs/decisions/0001-renderer.md) · [Desktop build workflow](.github/workflows/release.yml) · [Release guide](docs/releasing.md)

## Run from source

The game runs locally. Git LFS is only needed to download the full trailer and GIF. To skip those files in a POSIX shell, clone with `GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/0xBrdn/PatchPanel.git`.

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

Open [project.godot](client/project.godot) in the editor and press **F5** to debug. The client starts a local simulation for each mission. Devices, commands and packets stay inside the simulation.

## Player license

© 2026 BRODIN Maxime. All rights reserved. You may install, play and back up your copy for personal, non-commercial use. Private play includes the built-in editor and sandbox. Please link to the official release. Redistribution of the game, its assets or modified builds requires written permission. Third-party terms and rights already granted on earlier copies remain in effect.

[PatchPanel Player License](LICENSE) · [Credits and third-party notices](CREDITS.md)
