from patchpanel.ad.domain import PasswordHash
from patchpanel.network.vty import VtyAccess
from patchpanel.packets.remote_access import RemoteProtocol


GLOBAL_COMMANDS = (
    "line vty <first>", "line vty <first> <last>", "username <name> secret <value>", "no username <name>",
    "enable secret <value>", "no enable secret", "crypto key generate rsa", "crypto key generate rsa modulus <bits>",
    "crypto key zeroize rsa", "ip ssh version 2", "no ip ssh version 2", "aaa new-model", "no aaa new-model",
    "aaa authentication login default local", "no aaa authentication login default local",
)
LINE_COMMANDS = (
    "login local", "no login local", "transport input ssh", "transport input telnet", "transport input none",
    "transport input all", "transport input ssh telnet", "transport input telnet ssh",
)


def _secret(value: str) -> PasswordHash:
    if value.startswith("$pbkdf2-sha256$"):
        _, _, salt, digest = value.split("$")
        hashed = PasswordHash(bytes.fromhex(salt), bytes.fromhex(digest))
        if len(hashed.salt) != 16 or len(hashed.digest) != 32:
            raise ValueError("Invalid password hash")
        return hashed
    return PasswordHash.from_password(value)


def configure(access: VtyAccess, args: tuple[str, ...], remove: bool) -> None:
    if args[0] == "username":
        if remove:
            access.users.pop(args[1], None)
        else:
            access.users[args[1]] = _secret(args[-1])
    elif args[0] == "enable":
        access.enable_secret = None if remove else _secret(args[-1])
    elif args[0] == "crypto":
        if args[2] == "zeroize":
            access.rsa_bits = None
        else:
            bits = int(args[-1]) if args[-2] == "modulus" else 2048
            if bits not in (1024, 2048, 3072, 4096):
                raise ValueError("Unsupported RSA modulus size")
            access.rsa_bits = bits
    elif args[0] == "ip":
        access.ssh_v2 = not remove
    elif args[1] == "new-model":
        access.aaa_enabled = not remove
    else:
        access.default_local = not remove


def configure_lines(access: VtyAccess, numbers: range, args: tuple[str, ...]) -> None:
    for number in numbers:
        line = access.lines[number]
        if "login" in args:
            line.login_local = args[0] != "no"
        elif args[-1] == "none":
            line.transports = frozenset()
        elif args[-1] == "all":
            line.transports = frozenset(RemoteProtocol)
        else:
            line.transports = frozenset(RemoteProtocol(token) for token in args[2:])


def config_lines(access: VtyAccess) -> list[str]:
    lines = []
    for name, secret in sorted(access.users.items()):
        lines.append(f"username {name} secret $pbkdf2-sha256${secret.salt.hex()}${secret.digest.hex()}")
    if secret := access.enable_secret:
        lines.append(f"enable secret $pbkdf2-sha256${secret.salt.hex()}${secret.digest.hex()}")
    if access.rsa_bits:
        lines.append(f"crypto key generate rsa modulus {access.rsa_bits}")
    if access.ssh_v2:
        lines.append("ip ssh version 2")
    if access.aaa_enabled:
        lines.append("aaa new-model")
    if access.default_local:
        lines.append("aaa authentication login default local")
    for number, line in sorted(access.lines.items()):
        protocols = " ".join(sorted(line.transports)) or "none"
        lines.extend((f"line vty {number}", f" transport input {protocols}"))
        if line.login_local:
            lines.append(" login local")
        lines.append(" exit")
    return lines
