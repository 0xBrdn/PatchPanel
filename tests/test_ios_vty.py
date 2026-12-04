from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.decode import message_summary
from patchpanel.packets.remote_access import RemoteProtocol


def test_vty_transport_authentication_and_privilege() -> None:
    switch = Switch(PhysicalDevice("sw", "switch", "lab"))
    console = IosSession("sw", IosMode.CONFIG, switch)
    for command in ("username operator secret CaseSensitive", "enable secret LevelTwo", "line vty 0",
                    "transport input ssh telnet", "login local", "exit", "ip ssh version 2"):
        console.execute(command)
    assert IosSession.remote_login(switch, RemoteProtocol.SSH, "operator", "CaseSensitive") == (None, ())
    console.execute("crypto key generate rsa modulus 2048")
    denied, trace = IosSession.remote_login(switch, RemoteProtocol.TELNET, "operator", "incorrect")
    assert denied is None and not trace[-1].accepted
    assert "cleartext credential: Telnet" in message_summary(trace[1])
    remote, trace = IosSession.remote_login(switch, RemoteProtocol.SSH, "operator", "CaseSensitive")
    assert remote and remote.mode == IosMode.USER
    assert trace[1].encrypted and b"CaseSensitive" not in trace[1].payload
    assert IosSession.remote_login(switch, RemoteProtocol.SSH, "operator", "CaseSensitive") == (None, ())
    remote.execute("enable")
    assert remote.prompt == "Password: "
    assert remote.execute("incorrect") == "% Access denied"
    remote.execute("enable")
    remote.execute("LevelTwo")
    assert remote.mode == IosMode.PRIV
    config = remote.execute("show running-config")
    assert "CaseSensitive" not in config and "LevelTwo" not in config
    remote.execute("exit")
    console.execute("line vty 0")
    console.execute("transport input ssh")
    console.execute("no login local")
    console.execute("exit")
    console.execute("aaa new-model")
    console.execute("aaa authentication login default local")
    assert IosSession.remote_login(switch, RemoteProtocol.TELNET, "operator", "CaseSensitive") == (None, ())
    assert IosSession.remote_login(switch, RemoteProtocol.SSH, "operator", "CaseSensitive")[0]
