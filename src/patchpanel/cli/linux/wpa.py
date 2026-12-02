import json
import shlex
from collections.abc import Callable

from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import File, ShellState
from patchpanel.network.host import HostNic, SupplicantConfig
from patchpanel.packets.eapol import EAPOL_ETHERTYPE, EapDirectoryChallenge, EapRequestIdentity, EapRequestMd5, EapSuccess
from patchpanel.packets.frame import EthernetFrame


_CONFIG = "/etc/wpa_supplicant.conf"
_FIELDS = {"identity", "password", "key_mgmt", "eap"}


def _read_profile(content: str) -> dict[str, str]:
    profile = {}
    inside = complete = False
    for line_raw in content.splitlines():
        words = shlex.split(line_raw, comments=True)
        if not words:
            continue
        line = " ".join(words)
        key, separator, value = line.partition("=")
        key = key.strip()
        if key == "network" and value.strip() == "{":
            if inside or complete:
                raise ValueError("expected one network block")
            inside = True
        elif line == "}" and inside:
            inside, complete = False, True
        elif inside:
            if not separator or key not in _FIELDS:
                raise ValueError("unsupported network setting")
            values = shlex.split(line_raw.partition("=")[2], comments=True)
            if len(values) != 1:
                raise ValueError("expected one network setting value")
            profile[key] = values[0]
        elif not separator or key not in ("ctrl_interface", "update_config", "ap_scan"):
            raise ValueError("invalid supplicant configuration")
    if not complete or inside:
        raise ValueError("expected a complete network block")
    return profile


def _credentials(profile: dict[str, str]) -> SupplicantConfig:
    if profile.get("key_mgmt", "IEEE8021X") != "IEEE8021X" or profile.get("eap") not in (None, "MD5", "SIM-AD"):
        raise ValueError("expected wired IEEE8021X with MD5 or SIM-AD")
    if not profile.get("identity") or not profile.get("password"):
        raise ValueError("identity and password are required")
    return SupplicantConfig(profile["identity"], profile["password"], profile.get("eap"))


def _authenticate(host: HostNic, exchange: Callable[[EthernetFrame], EthernetFrame | None] | None) -> bool:
    outgoing = host.start_dot1x()
    if outgoing is None or exchange is None:
        return False
    peer = None
    for expected in (EapRequestIdentity, (EapRequestMd5, EapDirectoryChallenge), EapSuccess):
        reply = exchange(outgoing)
        if (reply is None or reply.ethertype != EAPOL_ETHERTYPE or reply.destination_mac != host.mac
                or not isinstance(reply.payload, expected) or (peer is not None and reply.source_mac != peer)):
            return False
        peer = reply.source_mac
        if isinstance(reply.payload, EapSuccess):
            return reply.payload.identifier == outgoing.payload.identifier
        outgoing = host.receive(reply)
        if outgoing is None:
            return False
    return False


def wpa_cli(state: ShellState, command: Command, stdin: str) -> CommandResult:
    args = command.args
    interface = next(iter(state.interfaces), "")
    if args[:1] == ("-i",) and len(args) >= 2:
        interface, args = args[1], args[2:]
    if interface not in state.interfaces:
        return CommandResult(stderr="wpa_cli: interface unavailable\n", exit_code=1)
    host, _ = state.interfaces[interface]
    profile = state.wpa_profiles.get(interface)
    if profile is None:
        config = host.supplicant
        profile = {"identity": config.username, "password": config.password} if config else {}
        if config and config.eap_method:
            profile["eap"] = config.eap_method
    if args == ("status",):
        active = interface in state.wpa_connected and host.interface.link_up and host.interface.admin_up
        return CommandResult(f"wpa_state={'COMPLETED' if active else 'DISCONNECTED'}\n")
    if args == ("add_network",):
        if interface in state.wpa_profiles or host.supplicant is not None:
            return CommandResult(stderr="wpa_cli: only network 0 is supported\n", exit_code=1)
        state.wpa_profiles[interface] = {}
        return CommandResult("0\n")
    try:
        if len(args) == 4 and args[:2] == ("set_network", "0") and args[2] in _FIELDS:
            value = args[3]
            if value.startswith('"') and value.endswith('"'):
                value = json.loads(value)
            if any(ord(char) < 32 for char in value):
                raise ValueError("invalid network setting")
            state.wpa_profiles[interface] = {**profile, args[2]: value}
        elif args in (("save_config",), ("reconfigure",), ("reassociate",), ("enable_network", "0")):
            if args in (("save_config",), ("reconfigure",)):
                file = state.lookup(_CONFIG)
                if not isinstance(file, File):
                    raise ValueError("expected a configuration file")
                if args == ("reconfigure",):
                    profile = _read_profile(file.content)
            config = _credentials(profile)
            if args == ("save_config",):
                method_line = f"    eap={config.eap_method}\n" if config.eap_method else ""
                file.content = (
                    "network={\n    key_mgmt=IEEE8021X\n"
                    f"{method_line}"
                    f"    identity={json.dumps(config.username, ensure_ascii=False)}\n"
                    f"    password={json.dumps(config.password, ensure_ascii=False)}\n}}\n"
                )
            else:
                state.wpa_profiles[interface] = profile
                host.supplicant = config
                state.wpa_connected.discard(interface)
                if not _authenticate(host, state.exchanges.get(interface)):
                    raise ValueError("authentication failed")
                state.wpa_connected.add(interface)
        else:
            raise ValueError("unsupported command or network setting")
    except (OSError, ValueError) as error:
        return CommandResult(stderr=f"wpa_cli: {error}\n", exit_code=1)
    return CommandResult("OK\n")
