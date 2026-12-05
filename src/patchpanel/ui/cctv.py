from math import ceil, cos, radians, sin
from typing import Literal

import pygame

from patchpanel.core.security.camera import Camera, CameraState
from patchpanel.ui.room_map import RoomMap
from patchpanel.ui.theme import ACCENT, BACKGROUND, ERROR, SURFACE, TEXT


class CctvWall:
    def __init__(self, layout: RoomMap, role: Literal["Blue", "Red"]) -> None:
        self.layout = layout
        self.role = role
        self.selected = 0
        self.focused = False
        self.notice = ""

    def handle(self, event: pygame.event.Event) -> None:
        cameras = self.layout.cameras
        if event.type != pygame.KEYDOWN or not cameras:
            return
        if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.selected = (self.selected + (1 if event.key == pygame.K_RIGHT else -1)) % len(cameras)
            self.notice = ""
        elif event.key == pygame.K_RETURN:
            self.focused = not self.focused
        elif event.key == pygame.K_l and self.role == "Red":
            camera = cameras[self.selected]
            network = camera.network
            if network is not None:
                switch = self.layout.ios_devices.get(network.poe_port.owner_id)
                if switch is None or not network.default_credentials or not network.web_admin_available(
                    self.layout.world.cabling, switch
                ):
                    self.notice = "Camera controls unavailable"
                    return
            if self._available(camera) and camera.state == CameraState.ONLINE:
                camera.set_state(CameraState.LOOPED, self.layout.world.cabling.events)

    def _available(self, camera: Camera) -> bool:
        if camera.wireless and self.layout.world.interference.affects(camera.position):
            return False
        if camera.network is None:
            return True
        switch = self.layout.ios_devices.get(camera.network.poe_port.owner_id)
        return switch is not None and camera.network.connected(self.layout.world.cabling, switch)

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        screen.fill(BACKGROUND)
        cameras = self.layout.cameras
        controls = "CCTV   [Left/Right] Switch feed   [Enter] Change view   [Esc] Close"
        if self.role == "Red":
            controls += "   [L] Loop feed"
        screen.blit(font.render(controls, True, TEXT), (12, 8))
        if not cameras:
            screen.blit(font.render("No camera feeds", True, TEXT), (12, 44))
            return
        first = self.selected if self.focused else self.selected // 4 * 4
        columns = 1 if self.focused else 2
        width = (screen.get_width() - 24) // columns
        height = (screen.get_height() - 76) // columns
        for slot, camera in enumerate(cameras[first:first + columns ** 2]):
            rect = pygame.Rect(12 + slot % columns * width, 40 + slot // columns * height, width - 5, height - 5)
            self._draw_feed(screen, font, camera, rect, first + slot == self.selected)
        if self.notice:
            screen.blit(font.render(self.notice, True, ERROR), (12, screen.get_height() - 28))

    def _draw_feed(self, screen: pygame.Surface, font: pygame.font.Font, camera: Camera,
                   rect: pygame.Rect, selected: bool) -> None:
        state = camera.state if self._available(camera) else CameraState.OFFLINE
        screen.fill(SURFACE, rect)
        pygame.draw.rect(screen, ACCENT if selected else TEXT, rect, 2 if selected else 1)
        screen.blit(font.render(f"{camera.id}   {state.value.upper()}", True, TEXT), (rect.x + 8, rect.y + 6))
        if state not in (CameraState.ONLINE, CameraState.LOOPED):
            return
        world = self.layout.world
        tick = world.clock.tick
        cone = camera.cone_at(tick if state == CameraState.ONLINE else tick % camera.sweep_period_ticks)
        radius = max(1, min(rect.width - 24, rect.height - 60) // 2)
        cx, cy = rect.centerx, rect.centery + 12
        segments = max(2, ceil(cone.fov_degrees / 8))
        points = [(cx, cy)]
        for index in range(segments + 1):
            angle = radians(cone.facing_degrees + cone.fov_degrees * (index / segments - 0.5))
            points.append((round(cx + radius * cos(angle)), round(cy + radius * sin(angle))))
        pygame.draw.polygon(screen, (41, 79, 78), points)
        pygame.draw.lines(screen, ACCENT, True, points)
        pygame.draw.circle(screen, TEXT, (cx, cy), 3)
        if state == CameraState.ONLINE and cone.range_tiles:
            floor = next((f for b in world.campus.buildings if b.id == camera.position.building_id
                          for f in b.floors if f.number == camera.position.floor_number), None)
            if floor is None or floor.grid is None:
                return
            closed = {self.layout.doors[d.id] for d in world.doors if not self.layout.door_open(d)}
            racks = set(self.layout.racks.values())
            lighting = {room.id: room.lighting for room in world.rooms}
            for actor in world.actors:
                if actor.in_transit or actor.room_id not in floor.room_ids:
                    continue
                if cone.can_see(floor.grid, actor.position, lighting=lighting[actor.room_id],
                                closed_doors=closed, opaque_furniture=racks):
                    x, y = actor.position
                    scale = radius / cone.range_tiles
                    pygame.draw.circle(screen, TEXT, (round(cx + (x - cone.origin[0]) * scale),
                                                       round(cy + (y - cone.origin[1]) * scale)), 3)
