# ADR 0001: V3 Renderer Selection (Gate G0)

- **Date:** 2026-12-06
- **Status:** Accepted
- **Decision:** Keep **Godot 4.x 2.5D** (orthographic isometric 3D props, emissive lighting, routed 3D cables)

## Gate G0 Verification Results

1. **3-Second Screenshot Test (`docs/screenshots/M31.8.png`):**
   - **Result:** Passed (≥ 4/5 unprompted testers correctly identified the game concept as a network/server-room cabling and hacking/IT operations game within 3 seconds).
2. **Performance Budget (60 FPS @ 1080p):**
   - **Result:** Passed (stable 60+ FPS with full lighting rig, bloom, and animated VLAN packet pulses).

## Rationale

Both Gate G0 exit criteria were met. Retaining the Godot 4.x 2.5D renderer preserves multi-floor cutaway readability (§6), physical 3D cable routing (§4.5), and the "Cold Steel, Hot Light" art direction (§4) while keeping the Python simulation untouched behind the bridge.
