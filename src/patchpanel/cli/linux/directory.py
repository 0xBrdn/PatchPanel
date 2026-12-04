import re

from patchpanel.ad.permissions import Permission
from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import JournalEntry, ShellState


def directory_command(state: ShellState, command: Command, stdin: str) -> CommandResult:
    directory = state.directory
    ticket = state.directory_ticket
    if directory is None or ticket is None:
        return CommandResult(stderr="No directory session\n", exit_code=1)
    user = directory.validate(ticket.token)
    if user is None or user.name.casefold() != state.user.casefold():
        return CommandResult(stderr="Directory session is not valid for this user\n", exit_code=1)
    domain = directory.domain

    if command.name == "smbclient.py":
        args = command.args
        target = re.fullmatch(r"//([^/]+)/([^/]+)", args[0]) if args else None
        if target is None or args[1:] != ("-c", "ls"):
            return CommandResult(stderr="Usage: smbclient.py //server/share -c ls\n", exit_code=2)
        server, share = (part.casefold() for part in target.groups())
        peer = next((p for p in (state, *state.reachable_peers()) if p.hostname.casefold() == server), None)
        acl = peer.server_permissions if peer else None
        if peer is None or acl is None or acl.domain is not domain:
            return CommandResult(stderr="SMB server unavailable\n", exit_code=1)
        if not acl.permits(user, server, Permission.READ, share=share):
            return CommandResult(stderr="Share access denied\n", exit_code=1)
        folder = next((folder for name, folder in peer.smb_shares.items() if name.casefold() == share), None)
        if folder is None:
            return CommandResult(stderr="Unknown share\n", exit_code=1)
        domain.record_share_access(user.name, peer.hostname, share)
        return CommandResult("".join(f"{name}\n" for name in sorted(folder.entries)))

    if command.name == "ldapsearch":
        args = command.args
        if args[:1] == ("-x",):
            args = args[1:]
        base = ",".join(f"DC={label}" for label in domain.name.split("."))
        if args[:1] == ("-b",):
            if len(args) < 2 or args[1].casefold() != base.casefold():
                return CommandResult(stderr="ldapsearch: unknown search base\n", exit_code=32)
            args = args[2:]
        match = re.fullmatch(r"\((objectClass|sAMAccountName)=([^()*]+|\*)\)", args[0], re.I) if args else None
        if len(args) > 1 or (args and not match):
            return CommandResult(stderr="ldapsearch: expected an objectClass or sAMAccountName filter\n", exit_code=2)
        entries = []
        for kind, accounts in (("user", domain.users), ("group", domain.groups)):
            for key, account in sorted(accounts.items()):
                if match:
                    attribute, value = (part.casefold() for part in match.groups())
                    actual = kind if attribute == "objectclass" else key
                    if value not in ("*", actual):
                        continue
                entries.append(f"objectClass: {kind}\nsAMAccountName: {account.name}\n")
        return CommandResult("\n".join(entries))

    if command.name == "kerberoast":
        if command.args:
            return CommandResult(stderr="kerberoast: expected no arguments\n", exit_code=2)
        message = "Training replay: an unusual burst of Kerberos service-ticket requests was observed."
        state.journal.append(JournalEntry("directory-exercise.service", message))
        return CommandResult(message + "\n")

    if len(command.args) != 1:
        return CommandResult(stderr="lateral-login: expected a simulated workstation name\n", exit_code=2)
    name = command.args[0].casefold()
    peer = next((p for p in state.reachable_peers() if p.hostname.casefold() == name), None)
    permissions = peer.server_permissions if peer else None
    if peer is None or permissions is None or permissions.domain is not domain:
        return CommandResult(stderr="lateral-login: workstation unavailable\n", exit_code=1)
    allowed = permissions.permits(user, peer.hostname, Permission.EXECUTE)
    result = "permitted" if allowed else "denied"
    message = f"Simulated login {result} for {user.name} from {state.hostname} to {peer.hostname}"
    peer.journal.append(JournalEntry("directory-login.service", message))
    return CommandResult(message + "\n", exit_code=0 if allowed else 1)
