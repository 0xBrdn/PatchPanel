from dataclasses import dataclass
from functools import partial

import pygame

from patchpanel.core.clock import SimClock
from patchpanel.core.detection.suspicion import SuspicionTier
from patchpanel.core.events import AlertRaised, EventBus, FootstepEmitted
from patchpanel.core.npc import BadgeDoorCrossed, BehaviorState, NPC
from patchpanel.ui.render.atlas import SpriteAtlas
from patchpanel.ui.render.pipeline import DrawBuffer, Layer
from patchpanel.ui.theme import BACKGROUND, TEXT

FRAME_SECONDS = {"idle": 0.45, "walk": 0.15, "sneak": 0.22, "run": 0.09}


@dataclass
class Pose:
    direction: str = "south"
    position: tuple[float, float] | None = None
    action: str = ""
    started: float = 0.0
    contact: int = 2
    step_mode: str = ""
    stepped: float = -10.0
    gesture: str = ""
    gesture_started: float = -10.0
    phone_until: float = 0.0


class ActorAnimations:
    def __init__(self, clock: SimClock, events: EventBus) -> None:
        self.clock = clock
        self.events = events
        self.poses: dict[str, Pose] = {}
        events.subscribe(FootstepEmitted, self._step)
        events.subscribe(BadgeDoorCrossed, self._badge)
        events.subscribe(AlertRaised, self._alert)

    def close(self) -> None:
        self.events.unsubscribe(self._step)
        self.events.unsubscribe(self._badge)
        self.events.unsubscribe(self._alert)

    def _step(self, event: FootstepEmitted) -> None:
        pose = self.poses.setdefault(event.source_id, Pose())
        pose.step_mode = event.mode.value
        pose.stepped = self.clock.sim_time
        pose.contact = 2 - pose.contact

    def _badge(self, event: BadgeDoorCrossed) -> None:
        self.gesture(event.npc_id, "badge_swipe")

    def _alert(self, event: AlertRaised) -> None:
        self.poses.setdefault(event.witness_id, Pose()).phone_until = self.clock.sim_time + 1.2

    def gesture(self, actor_id: str, action: str) -> None:
        pose = self.poses.setdefault(actor_id, Pose())
        pose.gesture = action
        pose.gesture_started = self.clock.sim_time

    def frame(self, actor_id: str, skin: str, position: tuple[float, float], action: str,
              bubble: str = "", facing: float | None = None) -> tuple[str, str]:
        now = self.clock.sim_time
        pose = self.poses.setdefault(actor_id, Pose())
        moved = pose.position is not None and pose.position != position
        if facing is not None:
            pose.direction = ("east", "south", "west", "north")[int((facing + 45) % 360 // 90)]
        elif moved and pose.position is not None:
            dx, dy = position[0] - pose.position[0], position[1] - pose.position[1]
            if abs(dx) >= abs(dy):
                pose.direction = "east" if dx > 0 else "west"
            else:
                pose.direction = "south" if dy > 0 else "north"
        pose.position = position
        step_age = now - pose.stepped
        if moved and action == "idle":
            action = "walk"
        if pose.step_mode and step_age < 2 * FRAME_SECONDS[pose.step_mode]:
            action = pose.step_mode
        if now - pose.gesture_started < 0.6:
            action = pose.gesture
        if action != pose.action:
            pose.action, pose.started = action, now
        start = pose.gesture_started if action == pose.gesture and now - pose.gesture_started < 0.6 else pose.started
        phase = int((now - start) / FRAME_SECONDS.get(action, 0.15))
        if action == pose.step_mode:
            phase = pose.contact + int(step_age / FRAME_SECONDS[action])
        index = phase % (2 if action == "idle" else 4)
        return f"{skin}_{action}_{pose.direction}_{index}", "phone" if now < pose.phone_until else bubble

    def npc_frame(self, npc: NPC) -> tuple[str, str]:
        action = {
            BehaviorState.CHASING: "run", BehaviorState.WORKING: "typing",
            BehaviorState.WALKING: npc.movement_mode.value, BehaviorState.PATROLLING: npc.movement_mode.value,
        }.get(npc.state, "idle")
        tier = npc.suspicion.tier
        if npc.state == BehaviorState.CHASING or tier == SuspicionTier.ALERTED:
            bubble = "!"
        elif npc.state == BehaviorState.INVESTIGATING or tier != SuspicionTier.CALM:
            bubble = "?"
        elif npc.state == BehaviorState.ON_BREAK:
            bubble = "coffee"
        else:
            bubble = ""
        return self.frame(npc.id, npc.role.value, npc.position, action, bubble)


def queue_actor(buffer: DrawBuffer, screen: pygame.Surface, atlas: SpriteAtlas, actor_id: str,
                center: tuple[int, int], frame: tuple[str, str], image: pygame.Surface | None = None) -> None:
    sprite_id, bubble = frame
    image = image if image is not None else atlas.get(sprite_id)
    rect = image.get_rect(center=center)
    buffer.add(Layer.ACTORS, actor_id, partial(screen.blit, image, rect))
    if bubble:
        buffer.add(Layer.OVERLAYS, f"{actor_id} status", partial(draw_bubble, screen, rect.midtop, bubble))


def draw_bubble(screen: pygame.Surface, anchor: tuple[int, int], bubble: str) -> None:
    x, y = anchor
    pygame.draw.rect(screen, TEXT, (x - 8, y - 14, 17, 13), border_radius=3)
    pygame.draw.polygon(screen, TEXT, [(x - 2, y - 2), (x, y + 1), (x + 2, y - 2)])
    if bubble == "coffee":
        pygame.draw.rect(screen, BACKGROUND, (x + 2, y - 8, 4, 4), 1)
        screen.fill(BACKGROUND, (x - 4, y - 8, 7, 5))
        screen.fill(BACKGROUND, (x - 2, y - 11, 1, 2))
    elif bubble == "phone":
        pygame.draw.rect(screen, BACKGROUND, (x - 3, y - 12, 7, 10), 2, 2)
    else:
        if bubble == "?":
            pygame.draw.lines(screen, BACKGROUND, False, [(x - 3, y - 9), (x - 2, y - 11),
                              (x + 2, y - 11), (x + 3, y - 9), (x, y - 6)], 2)
        else:
            screen.fill(BACKGROUND, (x, y - 11, 2, 6))
        screen.fill(BACKGROUND, (x, y - 4, 2, 2))
