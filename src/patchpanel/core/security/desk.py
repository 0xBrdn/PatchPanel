from collections.abc import Callable, Iterable

from patchpanel.core.npc import NPC, Role
from patchpanel.core.security.camera import Camera
from patchpanel.core.spatial.grid import Position
from patchpanel.core.topology import World


class SecurityDesk:
    def __init__(
        self, world: World, room_id: str, position: Position, cameras: Iterable[Camera], *,
        staffed_ticks: int, unstaffed_ticks: int,
    ) -> None:
        if room_id not in {room.id for room in world.rooms}:
            raise ValueError(f"Unknown security desk room: {room_id}")
        if (type(staffed_ticks) is not int or type(unstaffed_ticks) is not int
                or not 1 <= staffed_ticks < unstaffed_ticks):
            raise ValueError("Desk delays must be positive whole ticks with a shorter staffed delay")
        self.world = world
        self.room_id = room_id
        self.position = position
        self._staffed_ticks = staffed_ticks
        self._unstaffed_ticks = unstaffed_ticks
        self._feeds: dict[str, Camera] = {}
        for camera in cameras:
            if camera.id in self._feeds:
                raise ValueError(f"Duplicate camera feed: {camera.id}")
            self._feeds[camera.id] = camera
        self._selected = next(iter(self._feeds.values()), None)

    @property
    def selected_feed(self) -> Camera | None:
        return self._selected

    def select_feed(self, camera_id: str) -> None:
        self._selected = self._feeds[camera_id]

    @property
    def staffed(self) -> bool:
        return any(
            isinstance(actor, NPC) and actor.role == Role.SECURITY_GUARD and not actor.in_transit
            and actor.room_id == self.room_id and actor.position == self.position
            for actor in self.world.actors
        )

    def dispatch(self, respond: Callable[[], None]) -> None:
        delay = self._staffed_ticks if self.staffed else self._unstaffed_ticks
        self.world.clock.schedule(delay, respond)
