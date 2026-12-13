# Isometric rendering in Godot

Godot draws the active floor in 3D with an orthographic camera. The Python simulation owns room membership, devices, physical links and mission state. The client receives these through the [bridge protocol](../bridge-protocol.md).

## Floor changes

The client filters the world snapshot by floor and merges the bounds of its rooms. The room geometry, equipment, cables and exterior are rebuilt from that view. Lift travel keeps the previous view until the simulation confirms the destination. The camera retains the selected zoom step.

## Readability and rendering cost

Interactive devices use local lighting and labels. Cable geometry follows the route between physical endpoints. Packet activity moves along the jacket, and the accessible palette adds static patterns identified in the terminal.

The exterior uses instanced meshes and shader animation. Its lights use depth-tested materials to preserve the light budget for the playable space. The reduced motion preference freezes distant traffic. The enhanced lighting setting controls extra geometry and particle effects.

## Regression coverage

- [Floor reloads and light lifetime](../../client/tests/test_world_reload.gd)
- [NPC movement and CCTV updates](../../client/tests/test_floor_actors.gd)
- [Door openings and floor bounds](../../client/tests/test_room_geometry.gd)
- [Camera and exterior](../../client/tests/test_architectural_exterior.gd)
- [Live lift round trip](../../client/tests/test_live_lift.gd)
- [Cable routing](../../client/tests/test_routed_cables.gd)
- [VLAN patterns and terminal labels](../../client/tests/test_color_blind_vlan_patterns.gd)
