# Desktop readiness · RC1 baseline and RC2 checks

**13 December 2026 · Recommendation — internal release candidate.** The source game has working end-to-end paths for both teams and the original campaign. The three RC1 desktop exports each started every mission and sandbox in the [native launch matrix](https://github.com/0xBrdn/PatchPanel/actions/runs/49099330538). This automated run does not cover graphics quality or the final mix on player hardware.

## Evidence

| Area | Result | What this establishes |
| --- | --- | --- |
| Python | 1,094 tests passed | Simulation rules, bridge, scenarios, save handling, data validation and archive checks. |
| Godot 4.7.2 | 121 scripts passed in isolated profiles | Input, menus, UI state, rendering setup, lifts, audio triggers and integration with the simulation. |
| Operations | All 12 routes completed by [simulation tests](../tests/test_operations.py) | The six Sentinel and six Phantom paths can reach victory. Tests also cover mistakes, heat and timeouts. |
| Through the game client | [First Shift and Visitor](../client/tests/test_live_operations.gd) and [Small Office LAN](../client/tests/test_live_mission.gd) reached the debrief | Real scene, movement, wiring, typed commands, lift travel and confirmed mission results. These tests use scripted inputs. |
| Classics | 8 chapters including Day One and 8 skirmishes retained | Progress IDs and prerequisites are preserved. Each map loads. A complete playthrough of all classics through the rendered UI remains unverified. |
| Archive integrity | 3 SHA-256 checks passed | Windows and Linux game executables and bundled runtimes have the expected x64 binary headers. The Linux launchers retain executable permissions. |
| macOS arm64 | Extracted ZIP, local signature verified, 31/31 initial worlds loaded | The shipped PCK can start its bundled simulation away from the checkout, including a path with spaces. The launch check does not play each mission to completion. |
| Windows x64 and Linux x64 | 31/31 initial worlds loaded on each platform | The Windows 2022 and Ubuntu 24.04 runners unpacked and launched the corresponding x64 game with its packaged simulation. |
| Asset audit | Passed | Shipped game assets have manifest entries. The distribution includes game, runtime and engine notices. |
| RC2 press capture | 16 stills and 6 gameplay takes | The capture scripts require the Forward+ rendering path. The Linux runner uses Vulkan. [Reproduction steps](trailer.md). |
| RC2 launch | Shared splash color and shader | A scene assertion checks the panel color and the logo material. Inspect the exported launch frame against the solid navy background. |

RC2 changes the launch presentation, player license and capture pipeline. Use the [desktop workflow runs](https://github.com/0xBrdn/PatchPanel/actions/workflows/release.yml) on the RC2 tag for build-specific evidence. The player license replaces the previous project-wide license on maintained references. Licenses for dependencies and prior grants remain separate.

## Fixed during review

- Standalone exports previously looked for a repository virtual environment and scenario tree. Runtime paths now follow the installed executable. All three builds include the simulation and its data.
- The previous smoke check exchanged messages over a test socket. The replacement extracts an archive and starts the game against all bundled scenarios. A nonzero exit, an engine error or missing completion marker fails the native check.
- The macOS build now carries an arm64 engine and a matching directory-based simulation. This avoids the temporary single-file bootstrap that failed in the local environment.
- Mission cards now display the actual countdown from scenario YAML, including 90-second skirmishes. Existing objectives and unlock conditions stay unchanged.

## Before marking v1.0 stable

| Gate | Acceptance |
| --- | --- |
| Native builds | The three native [workflow](../.github/workflows/release.yml) jobs pass on the same archives that will be distributed. Run the clean-install test again after signing or repacking. |
| Interactive QA | Start on a fresh user account. Complete the tutorial and one mission per team with keyboard and mouse. Check a failed run and retry, lift animation, terminal focus, graphics and audio at 1080p and a smaller window. |
| Persistence | Relaunch after rebinding controls, changing appearance, finishing a mission and saving each sandbox. Confirm old progress still appears using a copied profile. |
| Distribution | Verify a downloaded build on a clean device. Complete Mac signing and notarization for a normal public launch. Decide whether the audience may receive the simulation sources included in the PC archives. |
| Release identity | Review the release audience, update the version, tag the exact tested commit and use matching release notes and checksums. |

[Build and release instructions](releasing.md) · [Test commands](architecture.md)
