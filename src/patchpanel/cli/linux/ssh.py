from copy import copy
from dataclasses import dataclass
from hashlib import sha256
from secrets import token_hex

from patchpanel.cli.linux.scp import Transfer
from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import Directory, File, JournalEntry, ShellState
from patchpanel.network.iptables import Chain, Verdict
from patchpanel.packets.frame import L3Payload, TcpSegment


def _directory(state: ShellState) -> Directory:
    home = state.lookup(state.env["HOME"])
    if not isinstance(home, Directory):
        raise ValueError("Invalid home directory")
    folder = home.entries.setdefault(".ssh", Directory(mode=0o700))
    if not isinstance(folder, Directory):
        raise ValueError(".ssh is not a directory")
    return folder


def _public(private: str) -> str:
    return "ssh-sim " + sha256(private.encode()).hexdigest()


def keygen(state: ShellState, command: Command, stdin: str) -> CommandResult:
    if command.args not in ((), ("-t", "ed25519")):
        return CommandResult(stderr="ssh-keygen: expected [-t ed25519]\n", exit_code=2)
    try:
        folder = _directory(state)
    except (ValueError, OSError, KeyError) as error:
        return CommandResult(stderr=f"ssh-keygen: {error}\n", exit_code=1)
    if {"id_ed25519", "id_ed25519.pub"} & folder.entries.keys():
        return CommandResult(stderr="ssh-keygen: identity already exists\n", exit_code=1)
    private = token_hex(32)
    folder.entries.update({"id_ed25519": File(private + "\n", 0o600),
                           "id_ed25519.pub": File(_public(private) + f" {state.user}@{state.hostname}\n")})
    return CommandResult("Created simulated identity in ~/.ssh/id_ed25519\n")


@dataclass
class Login:
    client: ShellState
    server: ShellState
    user: str
    host: str
    host_key: str
    known_hosts: File
    confirm: bool
    client_port: str
    server_port: str
    transfer: Transfer | None = None

    @classmethod
    def connect(cls, client: ShellState, destination: str) -> "Login":
        user, separator, host = destination.rpartition("@")
        if not separator:
            user = client.user
        for server in (client, *client.reachable_peers()):
            for target, _ in server.interfaces.values():
                if host not in (server.hostname, str(target.address)) or target.address is None:
                    continue
                if not target.interface.admin_up or not target.interface.link_up:
                    continue
                service = server.services.get("sshd.service")
                if not service or not service.active:
                    raise ValueError("Connection refused")
                source = next((nic for nic, _ in client.interfaces.values() if nic.address and nic.interface.admin_up
                               and nic.interface.link_up), None)
                if source is None:
                    raise ValueError("Network is unreachable")
                packet = L3Payload(source.address, target.address, 6, TcpSegment(49152, 22))
                reply = L3Payload(target.address, source.address, 6, TcpSegment(22, 49152))
                if any(table.evaluate(chain, ip) != Verdict.ACCEPT for table, chain, ip in (
                    (client.iptables, Chain.OUTPUT, packet), (server.iptables, Chain.INPUT, packet),
                    (server.iptables, Chain.OUTPUT, reply), (client.iptables, Chain.INPUT, reply),
                )):
                    raise ValueError("Connection blocked")
                known = _directory(client).entries.setdefault("known_hosts", File(mode=0o600))
                if not isinstance(known, File):
                    raise ValueError("Invalid known_hosts file")
                keys = [parts[1:] for line in known.content.splitlines() if (parts := line.split()) and parts[0] == host]
                if keys and server.ssh_host_key.split() not in keys:
                    raise ValueError("Remote host identification has changed")
                return cls(client, server, user, host, server.ssh_host_key, known, not keys,
                           source.interface.id, target.interface.id)
        raise ValueError("Host is unreachable")

    def authenticated(self, password: str | None = None) -> bool:
        if self.user != self.server.login_user:
            return False
        if password is not None:
            secret = self.server.ssh_password
            return secret is not None and secret.matches(password)
        try:
            private = self.client.lookup(self.client.env["HOME"] + "/.ssh/id_ed25519")
            authorized = self.server.lookup(self.server.login_home + "/.ssh/authorized_keys")
        except (OSError, KeyError):
            return False
        return isinstance(private, File) and isinstance(authorized, File) and any(
            row.split()[:2] == _public(private.content.strip()).split() for row in authorized.content.splitlines()
        )

    def session(self) -> ShellState:
        state = copy(self.server)
        state.user = self.user
        state.env = self.server.env.copy()
        state.env.update(USER=self.user, HOME=state.login_home)
        state.change_directory(state.login_home)
        state.env.pop("OLDPWD", None)
        state.journal.append(JournalEntry("sshd.service", f"Accepted login for {self.user}"))
        return state
