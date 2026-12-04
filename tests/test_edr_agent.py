import pytest

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.events import EventBus
from patchpanel.siem.collectors import Collectors
from patchpanel.siem.store import EventStore


def test_endpoint_actions_change_host_state_and_emit_siem_records() -> None:
    bus = EventBus()
    store = EventStore()
    Collectors(store, lambda: 1, events=bus)
    host = ShellState("alice", "desk", events=bus)
    peer = ShellState("bob", "server")
    host.visible_peers.append(peer)
    peer.visible_peers.append(host)
    shell = LinuxShell(host)
    shell.execute("systemctl start sshd")
    assert host.edr.kill_process(22)
    assert not host.edr.kill_process(22)
    assert not list(host.active_listeners())
    file = host.output_file("sample")
    file.content = "sample data"
    host.edr.quarantine("sample")
    with pytest.raises(FileNotFoundError):
        host.lookup("sample")
    assert host.edr.quarantined["/home/alice/sample"] == [file]
    shell.execute("crontab -e")
    shell.execute(":wq")
    host.edr.isolate_host()
    assert not list(host.reachable_peers()) and not list(peer.reachable_peers())
    assert [r.kind for r in store.query('source == "edr"')] == [
        "process_started", "process_killed", "file_quarantined", "crontab_updated", "host_isolated",
    ]
