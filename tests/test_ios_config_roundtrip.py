import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.parser import complete_line, resolve_help
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch


def session() -> IosSession:
    ports = [NetworkInterface(f"Gi{i}", 1000) for i in range(1, 5)]
    return IosSession("Switch", IosMode.CONFIG, Switch(PhysicalDevice("sw", "switch", "lab", interfaces=ports)))


def test_running_config_rebuilds_v2_features_on_a_fresh_switch() -> None:
    original = session()
    commands = """
hostname Branch
vlan 20
 name Office
!
ip dhcp snooping
ip dhcp snooping vlan 20
ip arp inspection vlan 20
monitor session 1 source interface Gi1 rx
monitor session 1 destination interface Gi4
logging host 192.0.2.9
logging trap warnings
snmp-server community ReadKey ro
snmp-server host 192.0.2.9 version 2c TrapKey
username operator secret CaseSensitive
enable secret LocalSecret
crypto key generate rsa modulus 2048
ip ssh version 2
aaa new-model
aaa authentication login default local
line vty 0 2
 transport input ssh
 login local
!
crypto isakmp policy 10
 encryption aes 256
 hash sha256
 group 14
!
crypto isakmp key LabKey address 192.0.2.2
crypto ipsec transform-set TS esp-aes esp-sha256-hmac
crypto map VPN 1 ipsec-isakmp
 set peer 192.0.2.2
 set transform-set TS
 match address 101
!
ip local pool Remote 10.1.0.1 10.1.0.2
ip vrf blue
!
router bgp 64512
 neighbor 192.0.2.2 remote-as 64513
 network 10.0.0.0 mask 255.255.255.0
!
router ospf 1
 network 10.0.0.0 0.0.0.255 area 0
!
access-list 101 permit ip any any
interface Gi1
 switchport trunk native vlan 20
 switchport mode trunk
 ip dhcp snooping trust
 ip dhcp snooping limit rate 25
 ip arp inspection trust
 channel-group 7 mode active
!
interface port-channel 7
 shutdown
!
interface Gi2
 ip nat inside
!
interface Gi3.100
 encapsulation dot1Q 20
 ip address 192.0.2.1 255.255.255.0
 ip nat outside
 crypto map VPN
!
ip nat pool Hosts 192.0.2.10 192.0.2.20 prefix-length 24
ip nat inside source static 10.0.0.1 192.0.2.5
ip nat inside source list 101 interface Gi3.100 overload
end
"""
    for line in commands.strip().splitlines():
        original.execute(line)
    text = original.execute("show running-config")
    restored = session()
    for line in text.splitlines():
        restored.execute(line)
    reopened = IosSession("Switch", IosMode.PRIV, restored.switch)
    assert reopened.execute("show running-config") == text
    assert restored.switch.management.vty.users["operator"].matches("CaseSensitive")
    assert restored.switch.routing.subinterfaces["Gi3.100"].vlan_id == 20
    assert restored.switch.port_vlans("Gi1").native_vlan == 20


@pytest.mark.parametrize(("prefix", "keyword"), [
    ("ip dhcp ", "snooping"), ("ip arp ", "inspection"), ("interface ", "port-channel"),
    ("monitor session 1 source ", "interface"), ("ip nat inside source ", "static"),
    ("router ", "bgp"), ("logging trap ", "warnings"), ("snmp-server ", "community"),
    ("line ", "vty"), ("crypto ipsec ", "transform-set"),
])
def test_v2_help_and_completion(prefix: str, keyword: str) -> None:
    commands = session().commands()
    assert keyword in resolve_help(prefix + "?", commands)
    assert complete_line(prefix + keyword[:-1], commands) == prefix + keyword + " "


def test_completion_leaves_free_form_arguments_for_the_user() -> None:
    assert complete_line("enable secret ", session().commands()) == "enable secret "
