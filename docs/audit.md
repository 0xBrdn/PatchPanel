# Desktop readiness

**1.0.0-rc.2 · Private prerelease · 13 December 2026**

The [published candidate](https://github.com/0xBrdn/PatchPanel/releases/tag/v1.0.0-rc.2) was built from `ed365b9`. Its [desktop workflow](https://github.com/0xBrdn/PatchPanel/actions/runs/49129362203) passed the build, three native launch jobs and draft creation. Each launch job checked 28 missions and three sandboxes. These are startup checks. Completing every mission with a player at the keyboard is a separate release gate.

## Evidence for the tagged candidate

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

## Changes on main since RC2

The client now creates rooms and equipment from mission data only. It no longer allocates a hidden office, demo cables and three extra lights. The operator waits for the first snapshot. Production scene tests cover device lighting, room reloads, floor actors, input prompts and movement. Isolated prototype tests were retired with their unused modules. The [resource check](../tests/test_client_resources.py) follows scene and script references from the game entry point.

The [desktop workflow](https://github.com/0xBrdn/PatchPanel/actions/workflows/release.yml) records results per revision. None of these source changes replace the RC2 archives.

## Before marking v1.0 stable

| Gate | Acceptance |
| --- | --- |
| Native builds | The three native [workflow](../.github/workflows/release.yml) jobs pass on the same archives that will be distributed. Run the clean-install test again after signing or repacking. |
| Interactive QA | Start on a fresh user account. Complete the tutorial and one mission per team with keyboard and mouse. Check a failed run and retry, lift animation, terminal focus, graphics and audio at 1080p and a smaller window. |
| Persistence | Relaunch after rebinding controls, changing appearance, finishing a mission and saving each sandbox. Confirm old progress still appears using a copied profile. |
| Distribution | Verify a downloaded build on a clean device. Complete Mac signing and notarization for a normal public launch. Decide whether the audience may receive the simulation sources included in the PC archives. |
| Release identity | Review the release audience, update the version, tag the exact tested commit and use matching release notes and checksums. |

[Build and release instructions](releasing.md) · [Test commands](architecture.md)
