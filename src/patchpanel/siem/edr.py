from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from patchpanel.core.events import Event

if TYPE_CHECKING:
    from patchpanel.cli.linux.state import File, ShellState


@dataclass(frozen=True)
class EndpointEvent(Event):
    host: str
    action: str
    subject: str
    exercise: bool = False


class EndpointAgent:
    def __init__(self, host: ShellState) -> None:
        self.host = host
        self.isolated = False
        self.quarantined: dict[str, list[File]] = {}

    def report(self, action: str, subject: str) -> None:
        if self.host.events is not None:
            self.host.events.publish(EndpointEvent(self.host.hostname, action, subject))

    def isolate_host(self) -> None:
        if self.isolated:
            return
        self.isolated = True
        for nic, _ in self.host.interfaces.values():
            nic.interface.admin_up = False
        self.report("host_isolated", self.host.hostname)

    def kill_process(self, pid: int) -> bool:
        if not any(socket.pid == pid for socket in self.host.active_listeners()):
            return False
        self.host.listeners[:] = [socket for socket in self.host.listeners if socket.pid != pid]
        for service in self.host.services.values():
            if any(socket.pid == pid for socket in service.listeners):
                service.active = False
        self.report("process_killed", str(pid))
        return True

    def quarantine(self, path: str) -> None:
        from patchpanel.cli.linux.state import Directory, File

        absolute, node = self.host._resolve(path)
        if not isinstance(node, File):
            raise IsADirectoryError(absolute)
        directory, _, name = absolute.rpartition("/")
        parent = self.host.lookup(directory or "/")
        assert isinstance(parent, Directory)
        del parent.entries[name]
        self.quarantined.setdefault(absolute, []).append(node)
        self.report("file_quarantined", absolute)
