from dataclasses import dataclass, field
from ipaddress import IPv4Address, IPv4Network

from patchpanel.cli.ios import bgp, inspection, management, nat, routing, vpn, vty
from patchpanel.cli.ios.diagnostics import Ipv4Diagnostics
from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.parser import complete_line, match_command, tokenize
from patchpanel.cli.ios.port_security import CONFIG_COMMANDS, configure_port_security, show_port_security
from patchpanel.cli.ios.prompt import render_prompt
from patchpanel.cli.ios.show import (
    running_config,
    show_dot1x_all,
    show_dhcp_snooping,
    show_arp_inspection,
    show_dhcp_bindings,
    show_interfaces_status,
    show_monitor_session,
    show_etherchannel_summary,
    show_ip_interface_brief,
    show_mac_address_table,
    show_vlan_brief,
)
from patchpanel.packets.remote_access import RemoteProtocol, RemoteAccessMessage
from patchpanel.network.vpn import CryptoMap, IkePolicy
from patchpanel.network.bgp import Bgp
from patchpanel.network.lacp import ChannelMode
from patchpanel.network.span import SpanDirection
from patchpanel.network.switch import Switch
from patchpanel.core.clock import SimClock
from patchpanel.core.cabling import Cabling, PortRef
from patchpanel.core.world import NetworkInterface


_SUBMODE_EXITS: dict[str, IosMode | None] = {"exit": IosMode.CONFIG, "end": IosMode.PRIV}
_CONFIG_FILES = ("show running-config", "copy running-config startup-config")
_SHOW = {
    "show interfaces status": show_interfaces_status,
    "show ip interface brief": show_ip_interface_brief,
    "show mac address-table": show_mac_address_table,
    "show vlan brief": show_vlan_brief,
}
_TRANSITIONS: dict[IosMode, dict[str, IosMode | None]] = {
    IosMode.USER: {"enable": IosMode.PRIV, "exit": None},
    IosMode.PRIV: {"disable": IosMode.USER, "configure terminal": IosMode.CONFIG, "exit": None},
    IosMode.CONFIG: {"exit": IosMode.PRIV, "end": IosMode.PRIV},
    IosMode.CONFIG_IF: _SUBMODE_EXITS,
    IosMode.CONFIG_VLAN: _SUBMODE_EXITS,
    IosMode.CONFIG_ROUTER: _SUBMODE_EXITS,
    IosMode.CONFIG_ISAKMP: _SUBMODE_EXITS,
    IosMode.CONFIG_CRYPTO_MAP: _SUBMODE_EXITS,
    IosMode.CONFIG_LINE: _SUBMODE_EXITS,
    IosMode.CONFIG_VRF: _SUBMODE_EXITS,
}


@dataclass
class IosSession:
    hostname: str
    mode: IosMode | None = IosMode.USER
    switch: Switch | None = None
    cabling: Cabling | None = None
    diagnostics: Ipv4Diagnostics = field(default_factory=Ipv4Diagnostics)
    clock: SimClock | None = None
    selected_interface: NetworkInterface | None = field(default=None, init=False)
    selected_subinterface: str | None = field(default=None, init=False)
    selected_channel: int | None = field(default=None, init=False)
    configuring_bgp: bool = field(default=False, init=False)
    selected_policy: IkePolicy | None = field(default=None, init=False)
    selected_map: CryptoMap | None = field(default=None, init=False)
    selected_vlan: int | None = field(default=None, init=False)

    selected_lines: range = field(default=range(0), init=False)
    remote_line: int | None = field(default=None, init=False)
    awaiting_secret: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        if self.switch and self.switch.hostname is not None:
            self.hostname = self.switch.hostname

    @classmethod
    def remote_login(
        cls, switch: Switch, protocol: RemoteProtocol, username: str, password: str
    ) -> tuple["IosSession | None", tuple[RemoteAccessMessage, ...]]:
        number, messages = switch.management.vty.login(protocol, username, password)
        if number is None:
            return None, messages
        session = cls(switch.device.id, switch=switch)
        session.remote_line = number
        return session, messages

    @property
    def prompt(self) -> str:
        if self.awaiting_secret:
            return "Password: "
        return render_prompt(self.hostname, self.mode) if self.mode is not None else ""

    def commands(self, *, for_help: bool = False) -> tuple[str, ...]:
        available = self._commands()
        if for_help and self.switch and self.mode not in (IosMode.PRIV, IosMode.USER, None):
            return (*available, *("do " + line for line in self._exec_commands(True) if line.startswith("show ")))
        return available

    def _commands(self) -> tuple[str, ...]:
        if self.mode is None:
            return ()
        transitions = _TRANSITIONS[self.mode]
        if self.switch is None:
            return tuple(transitions)
        ports = [port.id.lower() for port in self.switch.device.interfaces]
        if self.mode in (IosMode.USER, IosMode.PRIV):
            return (*transitions, *self._exec_commands(self.mode is IosMode.PRIV))
        if self.mode in (IosMode.CONFIG, IosMode.CONFIG_IF):
            names = (*ports, *self.switch.routing.subinterfaces)
            commands = [*transitions, "interface port-channel <number>", *(f"interface {name}" for name in names)]
            if self.mode is IosMode.CONFIG:
                commands.extend(("hostname <name>", "router bgp <asn>", "no router bgp <asn>"))
                commands.extend(routing.GLOBAL_COMMANDS)
                commands.extend(nat.GLOBAL_COMMANDS)
                commands.extend(management.COMMANDS)
                commands.extend(vty.GLOBAL_COMMANDS)
                commands.extend(vpn.GLOBAL_COMMANDS)
                commands.append("no monitor session <number>")
                for port in ports:
                    source = f"monitor session <number> source interface {port}"
                    commands.extend((source, *(f"{source} {direction}" for direction in SpanDirection)))
                    commands.append(f"monitor session <number> destination interface {port}")
                commands.extend(("ip dhcp snooping", "no ip dhcp snooping",
                                 "ip dhcp snooping vlan <list>", "no ip dhcp snooping vlan <list>",
                                 "ip arp inspection vlan <list>", "no ip arp inspection vlan <list>"))
                commands.extend(("access-list <number> permit", "access-list <number> deny"))
                commands.extend(("vlan <id>", "dot1x system-auth-control", "no dot1x system-auth-control"))
            if self.selected_channel is not None:
                commands.extend(("shutdown", "no shutdown"))
            if self.selected_interface is not None:
                commands.extend(f"channel-group <number> mode {mode}" for mode in ChannelMode)
                commands.extend(("no channel-group", "no channel-group <number>"))
                commands.extend((
                    "shutdown", "no shutdown", "switchport mode access", "switchport mode trunk",
                    "switchport trunk native vlan <id>", "switchport access vlan <id>", "switchport trunk allowed vlan <list>",
                    "authentication port-control auto", "no authentication port-control auto", "mab", "no mab",
                    "ip arp inspection trust", "no ip arp inspection trust",
                    "ip dhcp snooping trust", "no ip dhcp snooping trust",
                    "ip dhcp snooping limit rate <pps>", "no ip dhcp snooping limit rate",
                    *CONFIG_COMMANDS, *routing.INTERFACE_COMMANDS,
                ))
            if self.selected_subinterface is not None:
                commands.append("encapsulation dot1q <vlan>")
                if self.selected_subinterface in self.switch.routing.subinterfaces:
                    commands.extend(routing.INTERFACE_COMMANDS)
            return tuple(commands)
        if self.mode is IosMode.CONFIG_ISAKMP:
            return (*transitions, *vpn.POLICY_COMMANDS)
        if self.mode is IosMode.CONFIG_CRYPTO_MAP:
            return (*transitions, *vpn.MAP_COMMANDS)
        if self.mode is IosMode.CONFIG_LINE:
            return (*transitions, *vty.LINE_COMMANDS)
        if self.mode is IosMode.CONFIG_ROUTER:
            if self.configuring_bgp:
                return (*transitions, *bgp.COMMANDS)
            return (*transitions, "network <address> <wildcard> area <area>")
        if self.mode is IosMode.CONFIG_VLAN and self.selected_vlan is not None:
            return (*transitions, "name <name>")
        return tuple(transitions)

    def _exec_commands(self, priv: bool) -> tuple[str, ...]:
        assert self.switch is not None
        ports = [port.id.lower() for port in self.switch.device.interfaces]
        privileged = (*_CONFIG_FILES, "show startup-config", "write memory", "show arp", "show ip route", "show ip route vrf <name>", "show access-lists", "show dot1x all", "ping <address>")
        if priv:
            privileged += ("show ip dhcp snooping", "show ip dhcp snooping binding", "show ip arp inspection")
            privileged += ("show ip bgp", "show ip bgp summary")
            privileged += ("show crypto session", "show logging", "show ip nat translations", "show etherchannel summary", "show monitor session", "show monitor session <number>")
            privileged += tuple(f"show port-security interface {name}" for name in ports)
        return (*_SHOW, *inspection.COMMANDS, *(f"show interfaces {p}" for p in ports),
                *(privileged if priv else ()))

    def execute(self, line: str) -> str | None:
        if not self.switch or self.awaiting_secret or self.mode is None:
            return self._execute(line)
        if not line.strip():
            return None
        command, pipe, expression = line.partition("|")
        words = tokenize(command)
        do_show = (self.mode not in (IosMode.USER, IosMode.PRIV) and len(words) >= 2
                   and words[0].lower() == "do" and "show".startswith(words[1].lower()))
        if do_show:
            command = command.lstrip()[2:].lstrip()
        elif not words or not "show".startswith(words[0].lower()):
            return self._execute(line)
        previous = self.mode
        try:
            if do_show:
                self.mode = IosMode.PRIV
            result = self._execute(command)
        finally:
            self.mode = previous
        if not pipe or not result:
            return result
        operator, _, needle = expression.strip().partition(" ")
        if not needle or operator not in ("include", "exclude", "begin"):
            return "% Expected include, exclude or begin followed by text"
        rows = result.splitlines()
        if operator == "begin":
            index = next((i for i, row in enumerate(rows) if needle in row), len(rows))
            return "\n".join(rows[index:])
        return "\n".join(row for row in rows if (needle in row) == (operator == "include"))

    def _execute(self, line: str) -> str | None:
        if self.mode is None:
            raise RuntimeError("IOS session is closed")
        if self.switch and self.mode not in (IosMode.USER, IosMode.PRIV) and line.strip() == "!":
            if self.mode != IosMode.CONFIG:
                self.execute("exit")
            return None
        transitions = _TRANSITIONS[self.mode]
        if self.awaiting_secret and self.switch:
            self.awaiting_secret = False
            secret = self.switch.management.vty.enable_secret
            if secret is None or not secret.matches(line):
                return "% Access denied"
            self.mode = IosMode.PRIV
            return None
        if self.switch is not None and self.mode in (IosMode.USER, IosMode.PRIV):
            if self.mode is IosMode.PRIV:
                ports = {port.id.lower(): port for port in self.switch.device.interfaces}
                words = tokenize(line)
                if len(words) == 4 and all(
                    keyword.startswith(word.lower())
                    for keyword, word in zip(("show", "port-security", "interface"), words[:3])
                ):
                    line = complete_line(line.rstrip(), ["show port-security interface <interface>"], ports)
            tokens = match_command(line, self.commands())
            command = " ".join(tokens)
            if command == "enable" and self.switch.management.vty.enable_secret is not None:
                self.awaiting_secret = True
                return None
            if tokens[:2] == ("show", "port-security"):
                return show_port_security(self.switch, ports[tokens[3]])
            if tokens[:3] == ("show", "monitor", "session"):
                return show_monitor_session(self.switch, int(tokens[3]) if len(tokens) == 4 else None)
            if tokens[:3] == ("show", "ip", "bgp"):
                return bgp.show(self.switch.routing, summary=len(tokens) == 4)
            if command == "show crypto session":
                return vpn.show_sessions(self.switch.routing.vpn)
            if command == "show logging":
                return management.show_logging(self.switch.management)
            if command == "show ip nat translations":
                return nat.show_translations(self.switch.routing.nat)
            if command == "show etherchannel summary":
                return show_etherchannel_summary(self.switch, self.clock.sim_time if self.clock else 0)
            if command == "show dot1x all":
                return show_dot1x_all(self.switch)
            if command == "show ip arp inspection":
                return show_arp_inspection(self.switch)
            if command == "show ip dhcp snooping":
                return show_dhcp_snooping(self.switch)
            if command == "show ip dhcp snooping binding":
                return show_dhcp_bindings(self.switch, self.clock.sim_time if self.clock else None)
            if command == "show arp":
                return self.diagnostics.show_arp()
            if command == "show access-lists":
                return routing.show_access_lists(self.switch.routing)
            if tokens[:3] == ("show", "ip", "route"):
                router = self.switch.routing
                if len(tokens) == 3 and not router.addresses and not router.static_routes:
                    return self.diagnostics.show_routes()
                vrf = tokens[-1] if len(tokens) == 5 else None
                return routing.show_routes(router, vrf)
            if tokens[0] == "ping":
                target = IPv4Address(tokens[1])
                return self.diagnostics.ping(target)
            if command == "show startup-config":
                return self.switch.startup_config or "startup-config is not present"
            if command.startswith("show "):
                detail = inspection.inspect(self.switch, self.hostname, tokens, self.clock.sim_time if self.clock else 0)
                if detail is not None:
                    return detail
            if command == "show running-config":
                return running_config(self.switch, self.hostname)
            if command in ("copy running-config startup-config", "write memory"):
                self.switch.startup_config = running_config(self.switch, self.hostname)
                return "[OK]"
            if command in _SHOW:
                return _SHOW[command](self.switch)
        elif self.switch is not None and self.mode in (IosMode.CONFIG_ISAKMP, IosMode.CONFIG_CRYPTO_MAP):
            tokens = match_command(line, self.commands())
            command = tokens[0]
            if command not in transitions:
                if self.selected_policy is not None:
                    if command == "encryption":
                        self.selected_policy.encryption = " ".join(tokens[1:])
                    elif command == "hash":
                        self.selected_policy.hash_algorithm = tokens[1]
                    elif command == "group":
                        group = int(tokens[1])
                        if group < 1:
                            raise ValueError("Invalid Diffie-Hellman group")
                        self.selected_policy.group = group
                elif self.selected_map is not None:
                    if command == "match":
                        self.selected_map.acl = routing.acl_number(tokens[2])
                    elif tokens[1] == "peer":
                        self.selected_map.peer = IPv4Address(tokens[2])
                    else:
                        self.selected_map.transform = tokens[2]
                return None
        elif self.switch is not None and self.mode is IosMode.CONFIG_LINE:
            tokens = match_command(line, self.commands())
            command = tokens[0]
            if command not in transitions:
                vty.configure_lines(self.switch.management.vty, self.selected_lines, tokens)
                return None
        elif self.switch is not None and self.mode is IosMode.CONFIG_ROUTER:
            tokens = match_command(line, self.commands())
            if self.configuring_bgp and tokens[0] not in transitions:
                process = self.switch.routing.bgp
                if process is None:
                    raise ValueError("BGP is not configured")
                bgp.configure(process, tokens)
                return None
            if tokens[0] == "network":
                network = routing.wildcard_network(tokens[1], tokens[2])
                area = IPv4Address(int(tokens[4]) if tokens[4].isdecimal() else tokens[4])
                router = self.switch.routing
                if router.ospf_networks and area != router.ospf_area:
                    raise ValueError("Only one OSPF area is supported")
                router.set_ospf_area(area)
                router.ospf_networks.add(network)
                return None
            command = tokens[0]
        elif self.switch is not None and self.mode is IosMode.CONFIG_VLAN and self.selected_vlan is not None:
            tokens = match_command(line, self.commands())
            if tokens[0] == "name":
                self.switch.add_vlan(self.selected_vlan, tokens[1])
                return None
            command = tokens[0]
        elif self.switch is not None and self.mode in (IosMode.CONFIG, IosMode.CONFIG_IF):
            ports = {port.id.lower(): port for port in self.switch.device.interfaces}
            logical = {name.lower(): name for name in self.switch.routing.subinterfaces}
            names = (*ports, *logical)
            words = tokenize(line)
            rule_args = ()
            if self.mode is IosMode.CONFIG:
                if words and "access-list".startswith(words[0].lower()):
                    rule_args = words[3:]
                    line = " ".join(words[:3])
            if len(words) == 2 and "interface".startswith(words[0].lower()):
                line = complete_line(line.rstrip(), ["interface <interface>"], names)
            commands = self.commands()
            if len(words) == 2 and "interface".startswith(words[0].lower()):
                parent, dot, number = words[1].lower().rpartition(".")
                if dot and parent in ports and number.isascii() and number.isdecimal():
                    name = f"{ports[parent].id}.{int(number)}"
                    logical[name.lower()] = name
                    commands += (f"interface {name}",)
            tokens = match_command(line, commands)
            router = self.switch.routing
            if tokens[0] == "hostname":
                self.hostname = tokens[1]
                self.switch.hostname = self.hostname
                return None
            if tokens[0] == "encapsulation" and self.selected_subinterface is not None:
                router.set_encapsulation(self.selected_subinterface, _vlan_id(tokens[2]))
                return None
            if tokens[:2] == ("monitor", "session"):
                number, port = int(tokens[2]), ports[tokens[5]].id
                if tokens[3] == "source":
                    direction = SpanDirection(tokens[6]) if len(tokens) == 7 else SpanDirection.BOTH
                    self.switch.span.set_source(number, port, direction)
                else:
                    self.switch.span.set_destination(number, port)
                return None
            if tokens[:3] == ("no", "monitor", "session"):
                self.switch.span.sessions.pop(int(tokens[3]), None)
                return None
            if tokens[0] == "access-list":
                routing.append_rule(router, tokens + rule_args)
                return None
            if tokens[:2] == ("no", "access-list"):
                router.access_lists.pop(routing.acl_number(tokens[2]), None)
                return None
            if tokens[:2] == ("router", "bgp") or tokens[:3] == ("no", "router", "bgp"):
                asn = int(tokens[-1])
                if router.bgp is not None and router.bgp.local_as != asn:
                    raise ValueError("A different local BGP AS is configured")
                if tokens[0] == "no":
                    router.bgp = None
                else:
                    if router.bgp is None:
                        router.bgp = Bgp(asn)
                    self.configuring_bgp = True
                    self.mode = IosMode.CONFIG_ROUTER
                return None
            if tokens[:2] == ("router", "ospf"):
                process = int(tokens[2])
                if not 1 <= process <= 65535 or router.ospf_process not in (None, process):
                    raise ValueError("Expected a single OSPF process with an ID between 1 and 65535")
                router.ospf_process = process
                self.mode = IosMode.CONFIG_ROUTER
                return None
            if tokens[:2] == ("ip", "vrf") and len(tokens) == 3:
                router.vrfs.add(tokens[2])
                self.mode = IosMode.CONFIG_VRF
                return None
            if tokens[:2] == ("ip", "route"):
                vrf = tokens[3] if len(tokens) == 7 else None
                if vrf is not None and vrf not in router.vrfs:
                    raise ValueError(f"Unknown VRF: {vrf}")
                router.set_static_route(IPv4Network((tokens[-3], tokens[-2])), tokens[-1], vrf=vrf)
                return None
            selected_port = self.selected_interface.id if self.selected_interface else self.selected_subinterface
            enabled = tokens[0] != "no"
            positive = tokens if enabled else tokens[1:]
            gateway = router.vpn
            if positive[:3] == ("crypto", "isakmp", "policy"):
                priority = int(positive[3])
                if not 1 <= priority <= 10000:
                    raise ValueError("Invalid ISAKMP policy priority")
                self.selected_policy = gateway.policies.setdefault(priority, IkePolicy())
                self.mode = IosMode.CONFIG_ISAKMP
                return None
            if positive[:3] == ("crypto", "isakmp", "key"):
                vpn.set_key(gateway, positive[5], positive[3])
                return None
            if positive[:3] == ("crypto", "ipsec", "transform-set"):
                gateway.transforms[positive[3]] = (positive[4], positive[5])
                return None
            if positive[:2] == ("crypto", "map"):
                if selected_port is None:
                    sequence = int(positive[3])
                    if not 1 <= sequence <= 65535:
                        raise ValueError("Invalid crypto map sequence")
                    self.selected_map = gateway.maps.setdefault((positive[2], sequence), CryptoMap())
                    self.mode = IosMode.CONFIG_CRYPTO_MAP
                elif enabled:
                    gateway.interfaces[selected_port] = positive[2]
                elif gateway.interfaces.get(selected_port) == positive[2]:
                    del gateway.interfaces[selected_port]
                return None
            if positive[:3] == ("ip", "local", "pool"):
                first, last = map(IPv4Address, positive[-2:])
                if last < first:
                    raise ValueError("Invalid VPN client address range")
                gateway.pool_name = positive[3]
                gateway.client_pool = first, last
                return None
            if positive[:2] == ("line", "vty"):
                self.selected_lines = self.switch.management.vty.select(int(positive[2]), int(positive[-1]))
                self.mode = IosMode.CONFIG_LINE
                return None
            if positive[0] in ("username", "enable", "crypto", "aaa") or positive[:2] == ("ip", "ssh"):
                vty.configure(self.switch.management.vty, positive, not enabled)
                return None
            if positive[0] in ("logging", "snmp-server"):
                management.configure(self.switch.management, positive, not enabled)
                return None
            if positive[:2] == ("ip", "nat") and len(positive) > 3:
                nat.configure(router, positive, not enabled)
                return None
            channels = self.switch.port_channels
            if positive[0] == "channel-group" and self.selected_interface is not None:
                port = self.selected_interface.id
                if enabled:
                    channels.configure(port, int(positive[1]), ChannelMode(positive[3]))
                elif len(positive) == 1 or channels.group(port) == int(positive[1]):
                    channels.configure(port, None)
                else:
                    raise ValueError("Interface does not belong to this channel group")
                return None
            if self.selected_channel is not None and positive == ("shutdown",):
                channels.set_admin_up(self.selected_channel, not enabled)
                return None
            if positive[:3] in (("ip", "dhcp", "snooping"), ("ip", "arp", "inspection")):
                policy = self.switch.dai if positive[1] == "arp" else self.switch.dhcp_snooping
                options = positive[3:]
                if not options:
                    self.switch.dhcp_snooping.enabled = enabled
                elif options[0] == "vlan":
                    vlans = _vlan_list(options[1])
                    if vlans is None:
                        vlans = frozenset(range(1, 4095))
                    if enabled:
                        policy.vlans.update(vlans)
                    else:
                        policy.vlans.difference_update(vlans)
                elif selected_port is not None:
                    if options[0] == "trust":
                        if enabled:
                            policy.trusted_ports.add(selected_port)
                        else:
                            policy.trusted_ports.discard(selected_port)
                    else:
                        self.switch.dhcp_snooping.set_rate_limit(selected_port, int(options[-1]) if enabled else None)
                return None
            if selected_port is not None and (tokens[0] == "ip" or tokens[:2] == ("no", "ip")):
                routing.configure_interface(router, selected_port, tokens)
                return None
            if tokens[0] == "vlan":
                vlan = _vlan_id(tokens[1])
                if vlan not in self.switch.vlans:
                    self.switch.add_vlan(vlan, f"VLAN{vlan:04d}")
                self.selected_vlan = vlan
                self.mode = IosMode.CONFIG_VLAN
                return None
            if tokens[0] == "interface":
                group = int(tokens[2]) if tokens[1] == "port-channel" else None
                if group is not None:
                    channels.ensure_interface(group)
                self.selected_channel = group
                self.selected_interface = ports.get(tokens[1])
                self.selected_subinterface = logical.get(tokens[1])
                self.mode = IosMode.CONFIG_IF
                return None
            command = " ".join(tokens)
            if command in ("dot1x system-auth-control", "no dot1x system-auth-control"):
                self.switch.set_system_auth_control(tokens[0] != "no")
                return None
            if self.selected_interface is not None:
                if command in ("authentication port-control auto", "no authentication port-control auto"):
                    self.switch.set_port_control_auto(self.selected_interface.id, tokens[0] != "no")
                    return None
                if command in ("mab", "no mab"):
                    self.switch.set_mab_enabled(self.selected_interface.id, tokens[0] != "no")
                    return None
            if self.selected_interface is not None and (
                tokens[:2] == ("switchport", "port-security")
                or tokens[:3] == ("no", "switchport", "port-security")
            ):
                configure_port_security(self.switch, self.selected_interface.id, tokens)
                return None
            if tokens[0] == "switchport" and self.selected_interface is not None:
                port_id = self.selected_interface.id
                if tokens[1] == "mode":
                    self.switch.set_trunk_mode(port_id, tokens[-1] == "trunk")
                elif tokens[1:3] == ("trunk", "native"):
                    self.switch.set_native_vlan(port_id, _vlan_id(tokens[-1]))
                elif tokens[1] == "trunk":
                    self.switch.set_trunk_allowed(port_id, _vlan_list(tokens[-1]))
                else:
                    self.switch.set_access_vlan(port_id, _vlan_id(tokens[-1]))
                return None
            if command in ("shutdown", "no shutdown") and self.selected_interface is not None:
                admin_up = command == "no shutdown"
                recovering = admin_up and not self.selected_interface.admin_up
                if self.cabling is None:
                    self.selected_interface.admin_up = admin_up
                else:
                    port = PortRef(self.switch.device.id, self.selected_interface.id)
                    self.cabling.set_interface_admin_up(port, admin_up)
                if recovering:
                    self.switch.clear_err_disabled(self.selected_interface.id)
                port = self.selected_interface
                self.switch.management.link_state(port.id, port.admin_up and port.link_up and not self.switch.is_err_disabled(port.id),
                                                  self.clock.sim_time if self.clock else 0)
                return None
        else:
            command = " ".join(match_command(line, transitions))
        self.mode = transitions[command]
        if self.mode is None and self.remote_line is not None and self.switch:
            self.switch.management.vty.lines[self.remote_line].occupied = False
        self.selected_lines = range(0)
        self.selected_interface = None
        self.selected_channel = None
        self.selected_subinterface = None
        self.selected_vlan = None
        self.selected_policy = None
        self.selected_map = None
        self.configuring_bgp = False
        return None


def _vlan_id(token: str) -> int:
    if not token.isascii() or not token.isdecimal() or not 1 <= int(token) <= 4094:
        raise ValueError("VLAN ID must be between 1 and 4094")
    return int(token)


def _vlan_list(token: str) -> frozenset[int] | None:
    if token.lower() == "all":
        return None
    if token.lower() == "none":
        return frozenset()
    vlans: set[int] = set()
    for item in token.split(","):
        first, dash, last = item.partition("-")
        start = _vlan_id(first)
        end = _vlan_id(last) if dash else start
        if end < start:
            raise ValueError(f"Descending VLAN range: {item}")
        vlans.update(range(start, end + 1))
    return frozenset(vlans)
