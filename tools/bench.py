"""Measure steady-state budgets with the SDL dummy display and mixer."""

import argparse
import os
from collections.abc import Callable
from functools import partial
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import pygame

from patchpanel.audio.backends.pygame_backend import PygameMixerBackend
from patchpanel.audio.manifest import SoundBank
from patchpanel.audio.mapping import SoundMapping
from patchpanel.core.events import DoorAccessed
from patchpanel.core.floors import Building, Campus, Floor, FloorPosition
from patchpanel.core.npc import NPC, Role
from patchpanel.core.security.camera import Camera
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload
from patchpanel.ui.hud import MissionStatus, draw_hud
from patchpanel.ui.render.actor_animation import ActorAnimations, queue_actor
from patchpanel.ui.render.lighting import LightingPass
from patchpanel.ui.render.pipeline import DrawBuffer, Layer
from patchpanel.ui.room_map import TILE, example_map, sprite_atlas

ROOT = Path(__file__).resolve().parents[1]


def measure(operation: Callable[[], None]) -> float:
    start = perf_counter_ns()
    operation()
    return (perf_counter_ns() - start) / 1_000_000


def benchmark(samples: int) -> dict[str, list[float]]:
    screen = pygame.display.set_mode((1280, 720))
    font = pygame.font.Font(None, 22)
    layout = example_map()
    world = layout.world
    grid = TileGrid(((Tile(Surface.CARPET),) * 40,) * 23)
    floor = Floor(0, tuple(r.id for r in world.rooms), grid)
    world.campus = Campus((Building("main", (floor,)),))
    npcs = [NPC(f"staff-{i}", "office", (3 + i % 12, 6 + i // 12 * 2), role=Role.EMPLOYEE)
            for i in range(30)]
    world.actors.extend(npcs)
    layout.cameras = [Camera(f"camera-{i}", FloorPosition("main", 0, 3 + i, 5), 90, 65, 8, 30)
                      for i in range(12)]
    switch = Switch(PhysicalDevice("distribution", "switch", "closet", interfaces=[
        NetworkInterface(port, 1000, link_up=True) for port in ("in", "out")
    ]))
    packets = [EthernetFrame("02:00:00:00:00:01", "02:00:00:00:00:02", 0x88B5,
                             L2Payload(i.to_bytes(2, "big"))) for i in range(200)]
    events = world.cabling.events
    animations = ActorAnimations(world.clock, events)
    lighting = LightingPass(layout)
    atlas = sprite_atlas()
    status = MissionStatus()
    player = world.actors[0]

    def tick() -> None:
        world.clock.advance()
        dy = 1 if world.clock.tick % 2 else -1
        for npc in npcs:
            x, y = npc.position
            npc.step((x, y + dy), grid, events)
        for camera in layout.cameras:
            camera.scan(world)
        now = world.clock.sim_time
        for packet in packets:
            if "out" not in switch.forward_frames(packet, "in", now):
                raise RuntimeError("The benchmark switch dropped a packet")

    def render() -> None:
        buffer = DrawBuffer()
        layout.queue_draw(screen, buffer)
        for npc in npcs:
            x, y = npc.position
            queue_actor(buffer, screen, atlas, npc.id, (x * TILE + TILE // 2, y * TILE + TILE // 2),
                        animations.npc_frame(npc))
        x, y = player.position
        queue_actor(buffer, screen, atlas, player.id, (x * TILE + TILE // 2, y * TILE + TILE // 2),
                    animations.frame(player.id, "body", player.position, "idle"))
        buffer.add(Layer.LIGHTING, "lighting", partial(lighting.draw, screen, player.position, 0, alarm=True))
        buffer.add(Layer.HUD, "status", partial(draw_hud, screen, font, "Office", status,
                   round(world.clock.sim_time * 1000), layout=layout, room_id="office", player_tile=player.position))
        buffer.render()
        pygame.display.flip()

    backend = PygameMixerBackend()
    try:
        bank = SoundBank.from_manifest(ROOT / "assets/manifest.yaml", backend)
        mapping = SoundMapping.load(ROOT / "src/patchpanel/audio/event_sounds.yaml")
        cue = DoorAccessed("closet-door", True)
        results: dict[str, list[float]] = {"Simulation tick": [], "Render frame": [], "Audio dispatch": []}
        for index in range(samples + 10):
            sim_ms = measure(tick)
            frame_ms = measure(render)
            pygame.mixer.stop()
            with mapping.listen(events, bank):
                audio_ms = measure(lambda: events.publish(cue))
            if not pygame.mixer.get_busy():
                raise RuntimeError("The audio event did not start a mixer channel")
            if index >= 10:
                results["Simulation tick"].append(sim_ms)
                results["Render frame"].append(frame_ms)
                results["Audio dispatch"].append(audio_ms)
        return results
    finally:
        animations.close()
        backend.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=120)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("--samples must be positive")
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    pygame.display.init()
    pygame.font.init()
    try:
        results = benchmark(args.samples)
    finally:
        pygame.quit()
    budgets = {"Simulation tick": 5.0, "Render frame": 16.0, "Audio dispatch": 16.0}
    failed = False
    for name, timings in results.items():
        worst = max(timings)
        passed = worst <= budgets[name]
        print(f"{name:16} median {median(timings):6.3f} ms  max {worst:6.3f} ms  "
              f"budget {budgets[name]:.1f} ms  {'PASS' if passed else 'FAIL'}")
        failed |= not passed
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
