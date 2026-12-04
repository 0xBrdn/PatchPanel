from ipaddress import IPv4Address

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.network.iptables import Chain, Verdict
from patchpanel.packets.frame import L3Payload, TcpSegment, UdpDatagram


def test_staged_rules_activate_once_and_share_iptables_state() -> None:
    state = ShellState("alice", "desk")
    shell = LinuxShell(state)
    assert shell.execute("ufw enable").exit_code == 1
    assert shell.execute("sudo ufw deny from 192.0.2.9 to any port 53").exit_code == 0
    assert shell.execute("sudo ufw allow 53").exit_code == 0
    assert shell.execute("sudo ufw status numbered").stdout == "Status: inactive\n"
    assert not state.iptables.rules[Chain.INPUT]
    for _ in range(2):
        assert shell.execute("sudo ufw enable").exit_code == 0
        assert shell.execute("sudo ufw allow 53").exit_code == 0
    assert len(state.iptables.rules[Chain.INPUT]) == 5
    status = shell.execute("sudo ufw status numbered").stdout
    assert "[ 1] 53  DENY IN  192.0.2.9/32" in status
    assert "[ 2] 53  ALLOW IN  Anywhere" in status
    for protocol, transport in ((6, TcpSegment), (17, UdpDatagram)):
        for client, expected in (("192.0.2.9", Verdict.DROP), ("192.0.2.10", Verdict.ACCEPT)):
            packet = L3Payload(IPv4Address(client), IPv4Address("192.0.2.1"), protocol, transport(4500, 53))
            assert state.iptables.evaluate(Chain.INPUT, packet) == expected
    assert "dpt:53" in shell.execute("sudo iptables -L INPUT").stdout


def test_active_edits_preserve_existing_rules_and_validate_input() -> None:
    shell = LinuxShell(ShellState("root", "desk"))
    shell.execute("iptables -A INPUT -p tcp --dport 8000 -j ACCEPT")
    shell.execute("ufw enable; ufw allow ssh; ufw deny out 443/tcp")
    assert "dpt:8000" in shell.execute("iptables -L INPUT").stdout
    assert "dpt:22" in shell.execute("iptables -L INPUT").stdout
    assert "DROP tcp" in shell.execute("iptables -L OUTPUT").stdout
    before = shell.execute("iptables -L")
    for args in ("0", "65536", "22/sctp", "from broken", "53 extra"):
        assert shell.execute("ufw allow " + args).exit_code
    assert shell.execute("iptables -L") == before
