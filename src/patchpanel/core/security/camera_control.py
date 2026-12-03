from patchpanel.core.actor import Actor
from patchpanel.core.events import CameraHeartbeatLost, PortRef
from patchpanel.core.security.camera import Camera, CameraState
from patchpanel.core.topology import World
from patchpanel.network.switch import Switch


class CameraControl:
    def __init__(self, camera: Camera, world: World, switch: Switch, *, timeout_ticks: int) -> None:
        if camera.network is None:
            raise ValueError("Camera control requires a network endpoint")
        if type(timeout_ticks) is not int or timeout_ticks < 1:
            raise ValueError("Heartbeat timeout must be a positive number of ticks")
        self.camera = camera
        self.world = world
        self.switch = switch
        self.network = camera.network
        self._timeout = timeout_ticks
        self._last_seen = world.clock.tick
        self._reported = False
        self._active = True
        self._admins: set[str] = set()
        world.clock.schedule(1, self._check_heartbeat)

    def stop(self) -> None:
        self._active = False

    def _check_heartbeat(self) -> None:
        if not self._active:
            return
        clock = self.world.clock
        radio_available = not self.camera.wireless or not self.world.interference.affects(self.camera.position)
        if radio_available and self.camera.state in (CameraState.ONLINE, CameraState.LOOPED) and self.network.connected(
            self.world.cabling, self.switch
        ):
            self._last_seen = clock.tick
            self._reported = False
        elif not self._reported and clock.tick - self._last_seen >= self._timeout:
            self._reported = True
            mount = self.camera.position
            self.world.cabling.events.publish(CameraHeartbeatLost(
                self.camera.id, self.network.device.room_id, (mount.x, mount.y), self._last_seen,
            ))
        clock.schedule(1, self._check_heartbeat)

    def _within_reach(self, actor: Actor) -> bool:
        mount = self.camera.position
        return (not actor.in_transit and actor.room_id == self.network.device.room_id
                and abs(actor.position[0] - mount.x) + abs(actor.position[1] - mount.y) <= 1)

    def cover(self, actor: Actor) -> bool:
        if not self._within_reach(actor) or self.camera.state not in (CameraState.ONLINE, CameraState.LOOPED):
            return False
        self.camera.set_state(CameraState.TAMPERED, self.world.cabling.events)
        return True

    def unplug(self, actor: Actor) -> bool:
        if not self._within_reach(actor):
            return False
        wiring = self.world.cabling
        port = PortRef(self.camera.id, self.network.nic.interface.id)
        cable = wiring.cable_at(port)
        if cable is None:
            return False
        wiring.unplug(cable, port)
        self._admins.clear()
        self.camera.set_state(CameraState.OFFLINE, wiring.events)
        return True

    def claim_admin_access(self, actor: Actor) -> bool:
        if self.camera.wireless and self.world.interference.affects(self.camera.position):
            return False
        if (self.camera.state == CameraState.OFFLINE or not self.network.default_credentials
                or not self.network.web_admin_available(self.world.cabling, self.switch)):
            return False
        self._admins.add(actor.id)
        return True

    def loop_feed(self, actor: Actor) -> bool:
        if self.camera.wireless and self.world.interference.affects(self.camera.position):
            return False
        if (actor.id not in self._admins or self.camera.state != CameraState.ONLINE
                or not self.network.web_admin_available(self.world.cabling, self.switch)):
            return False
        self.camera.set_state(CameraState.LOOPED, self.world.cabling.events)
        return True
