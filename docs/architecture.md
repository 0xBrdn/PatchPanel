# Architecture and development

Start with the [source setup](../README.md#run-from-source). See the [renderer design](decisions/0001-renderer.md) and [bridge protocol](bridge-protocol.md) for the boundary between the client and the simulation.

| Location | Responsibility |
| --- | --- |
| [client](../client/) | Godot scenes, actors, consoles, room rendering, sound and player settings |
| [bridge](../src/patchpanel/bridge/) | Python sidecar, game commands, simulation updates and in-memory console sessions |
| [runtime](../src/patchpanel/runtime/) | Scenario state and mission setup shared by the bridge and regression tests |
| [core](../src/patchpanel/core/) | Loads the physical topology, resolves cable and panel connections, publishes link events, evaluates objectives, tracks outcomes, and scores completed missions. |
| [network](../src/patchpanel/network/) | Models hosts, switching, VLANs, routing, firewall rules, port security, and RADIUS admission. |
| [packets](../src/patchpanel/packets/) | Defines structured frames and protocol payloads, bounded interface captures, display filters, and packet summaries. |
| [ad](../src/patchpanel/ad/) | Stores domain accounts and groups, authenticates users, evaluates permissions and policies, and records security events. |
| [cli](../src/patchpanel/cli/) | Parses IOS and Linux commands and applies them to the selected device or host state. |
| [siem](../src/patchpanel/siem/) | Collects telemetry on the simulation clock, evaluates detection rules, correlates incidents, and tracks triage and response. |
| [core/editor](../src/patchpanel/core/editor/) | Stores map elements and edit history. Validates map data and YAML exports. |
| [operations](../scenarios/operations/) and [team rules](../src/patchpanel/core/operations.py) | Model local repairs, incident timers, uptime, ordered checkpoints, equipment and suspicion. |
| [campaign](../scenarios/campaign/) and [skirmish](../scenarios/skirmish/) | Define briefings, time limits, topology paths, layout coordinates, initial settings, and objectives. Each scenario's topology path is relative to its YAML file. |
| [Python tests](../tests/) | Exercise simulation rules, command handlers, packaging, data and documentation. |
| [Godot tests](../client/tests/) | Exercise live UI, scene construction, lifts and playthroughs with the local simulation. Excluded from desktop exports. |

For an end-to-end example, Chapter 1's inventory calls the cabling model when a lead is plugged in. The model follows the patch panel's rear wiring and updates the connected interfaces. IOS reads those interfaces, and the mission monitor evaluates their link state alongside the switch's VLAN configuration. The debrief reads the monitor's final results. [Chapter 1 definition](../scenarios/campaign/01-small-office-lan-and-cabling.yaml) · [Integration test](../tests/test_campaign_chapter_one.py)

## Host-side tools

Run these commands from the repository root with the virtual environment active.

| Tool | Example |
| --- | --- |
| Validate scenario YAML and its referenced files | `patchpanel-validate scenarios/campaign/01-small-office-lan-and-cabling.yaml` |
| Check seeded patrols, detection and SIEM replay outcomes | `python -m pytest -q tests/test_deterministic_replay.py` |

## From the menu to the debrief

1. [MainMenu](../client/menu/main_menu.gd) reads the [campaign index](../client/menu/campaign_pack.json), merges saved progress and checks prerequisites. [MenuSession](../client/menu/menu_session.gd) transfers the track, scenario, role or sandbox options into the game.
2. [Main](../client/scenes/main.gd) resolves the runtime, generates a per-launch token and starts [SidecarLauncher](../client/bridge/sidecar_launcher.gd). The editor looks for a repository virtual environment. Packaged games resolve everything from the executable directory.
3. [Gameplay](../src/patchpanel/bridge/gameplay.py) loads the scenario and its topology, creates actors, consoles and the mission monitor. [BridgeSession](../src/patchpanel/bridge/session.py) starts a loopback WebSocket or falls back to inherited pipes when binding is denied.
4. The first snapshot initializes the [client store](../client/bridge/state_store.gd). Movement, interactions and terminal commands flow to the simulation. World updates return as sequenced differences. A changed floor rebuilds the visible room set. Confirmed cable and device events drive sound, indicators and packet animation.
5. The [mission monitor](../src/patchpanel/core/mission_monitor.py) evaluates objectives, time and failure conditions. [Operation rules](../src/patchpanel/core/operations.py) add ticket timers or ordered checkpoints. The client displays the score breakdown and returns to the selected track. Sandbox saves use separate slots.

## Scene lifetime

[main.tscn](../client/scenes/main.tscn) provides the camera, environment, light budget and overlay. The player stays hidden until the first snapshot. [WorldLoader](../client/world/world_loader.gd) creates the active floor, including doors, equipment, people and cameras. [LightBudget](../client/lighting/light_budget.gd) releases slots when light nodes leave the scene tree. A [reload regression](../client/tests/test_world_reload.gd) checks that rebuilding the same floor does not accumulate lights or leave the old devices alive.

Keep runtime script, scene and shader paths explicit under `res://`. The [resource regression](../tests/test_client_resources.py) follows those paths from `project.godot`. Put standalone fixtures in `client/tests/`. Audio uses named cue lists and has its own manifest.

## Local data

Godot resolves `user://` to the application data directory for PatchPanel. The usual locations are `~/Library/Application Support/Godot/app_userdata/PatchPanel` on macOS, `%APPDATA%\Godot\app_userdata\PatchPanel` on Windows and `~/.local/share/godot/app_userdata/PatchPanel` on Linux. Back up the entire directory before testing a migration.

| Relative path | Contents |
| --- | --- |
| `patchbay_settings.cfg` | Controls, operator choices, accessibility and audio preferences |
| `campaign_progress.json` | Progress and best results keyed by mission ID |
| `sandbox/<preset>/` | Automatic and manual save slots scoped to each sandbox |
| `layout-<timestamp>.yaml` | User exports from the layout editor |

## Change a mission

Keep existing YAML stems stable. They are progress keys. Place a new mission under `scenarios/operations`, `campaign` or `skirmish` and reference its map relative to its own file. Specify the correct role, objectives, briefing and `duration_ms`. The client shows the actual timer. Estimated play time can still influence difficulty.

Run `python tools/build_campaign_pack.py` and review the generated dependencies. Each team progresses separately in filename order. Skirmishes are standalone. Update route-count assertions, the installed-game check in [smoke_clean_install.py](../tools/smoke_clean_install.py) and the [mission directory](gameplay.md) if the roster changes.

## Regressions

Activate the virtual environment from the [setup instructions](../README.md#run-from-source) first. On macOS or Linux, use `source .venv/bin/activate`. Keep the Godot executable on PATH.

```sh
python -m pytest -q
python tools/license_audit.py
godot --headless --path client --import
python tools/run_client_tests.py
```

For a narrow diagnosis, run `python -m pytest -q tests/test_operations.py` or `godot --headless --path client --script res://tests/test_live_operations.gd`. The full Godot runner isolates profiles per test and treats script errors as failures even if Godot exits successfully. Live tests use the real local simulation. The [archive test](releasing.md) uses the installed game without the developer environment.
