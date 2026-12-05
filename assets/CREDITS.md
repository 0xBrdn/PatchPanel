# PatchPanel 2.0.0 asset credits

Copyright © 2026 BRODIN Maxime. The [asset manifest](manifest.yaml) records the source and license for each shipped asset, including palettes, tile rules, sprite sheets, sound effects and music. The README screenshots show the running game using these assets.

PatchPanel's audio is procedurally authored in the repository and distributed under the [PatchPanel Player License](../LICENSE).

| Audio | Source |
| --- | --- |
| Footsteps, equipment, doors, gadgets and interface cues | [Sound effect generator](../tools/gen_sfx.py) |
| Server fans, HVAC and open-office murmur | [Audio loop generator](../tools/gen_audio_loops.py) |
| Explore, tension, critical and calm-after music stems | [Audio loop generator](../tools/gen_audio_loops.py) |

The four music stems share a four-bar loop in 4/4 at 120 BPM.

## Environment tiles

PatchPanel authored the office, corridor and server-room tiles, their palettes and their wall connection rules under the [PatchPanel Player License](../LICENSE). The [sprite generator](../tools/gen_sprites.py) renders both palette variants from the same pixel patterns.

## Office decor

The [office pixel drawings](../tools/office_pixels.py) are original PatchPanel artwork under the [PatchPanel Player License](../LICENSE). Both sprite sheets use the environment palettes.

## IT decor

The [IT equipment drawings](../tools/it_pixels.py) are original PatchPanel artwork under the [PatchPanel Player License](../LICENSE). The rack and patch panel include visible patch cords in both palettes.

## Meeting rooms, corridors and security

The [facility pixel drawings](../tools/facility_pixels.py) are original PatchPanel artwork under the [PatchPanel Player License](../LICENSE). The same drawings supply both palette variants.

## Base characters

PatchPanel authored the [movement and action sprites](../tools/character_pixels.py) under the [PatchPanel Player License](../LICENSE). Each sheet uses 32 × 32 frames. Rows face south, west, east and north. Columns play from left to right.

## NPC uniforms

The [character sprite generator](../tools/character_pixels.py) draws five original PatchPanel uniforms under the [PatchPanel Player License](../LICENSE). Each role sheet follows the base movement and action frames, with a collared shirt, reflective technician vest, guard uniform and cap, visitor badge or cleaner overalls.
