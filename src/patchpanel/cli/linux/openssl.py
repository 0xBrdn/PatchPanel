import hashlib
import json
from datetime import UTC, datetime, timedelta
from secrets import token_hex

from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import File, ShellState
from patchpanel.packets.http_tls import Certificate


def _artifact(kind: str, values: dict[str, object]) -> str:
    return f"-----BEGIN SIMULATED {kind}-----\n{json.dumps(values)}\n-----END SIMULATED {kind}-----\n"


def _read(text: str, kind: str) -> dict:
    begin = f"-----BEGIN SIMULATED {kind}-----\n"
    end = f"\n-----END SIMULATED {kind}-----"
    _, found, tail = text.partition(begin)
    content, closed, _ = tail.partition(end)
    if not found or not closed:
        raise ValueError(f"Expected a simulated {kind.lower()}")
    values = json.loads(content)
    if not isinstance(values, dict):
        raise ValueError("Invalid simulated artifact")
    return values


def _certificate(cert: Certificate) -> str:
    return _artifact("CERTIFICATE", {"subject": cert.subject, "issuer": cert.issuer,
                                    "not_before": cert.not_before.isoformat(), "not_after": cert.not_after.isoformat(),
                                    "dns_names": cert.dns_names})


def _file(state: ShellState, path: str) -> str:
    entry = state.lookup(path)
    if not isinstance(entry, File):
        raise ValueError(f"{path} is not a file")
    return entry.content


def openssl(state: ShellState, command: Command, stdin: str) -> CommandResult:
    try:
        subcommand, *args = command.args
        options: dict[str, str] = {}
        positional = []
        accepted = {
            "genrsa": {"-out"}, "req": {"-new", "-x509", "-key", "-subj", "-days", "-out"},
            "x509": {"-in", "-text", "-noout"}, "s_client": {"-connect", "-servername", "-showcerts"},
            "dgst": {"-sha256", "-sha512", "-out"},
        }
        if subcommand not in accepted:
            raise ValueError("Unknown subcommand")
        tokens = iter(args)
        for word in tokens:
            if not word.startswith("-"):
                positional.append(word)
            elif word not in accepted[subcommand]:
                raise ValueError(f"Unsupported option {word}")
            elif word in ("-out", "-in", "-key", "-subj", "-days", "-connect", "-servername"):
                options[word] = next(tokens)
            else:
                options[word] = ""
        if positional and (len(positional) != 1 or subcommand not in ("genrsa", "dgst")):
            raise ValueError("Unexpected argument")
        if subcommand == "genrsa":
            bits = int(positional[0]) if positional else 2048
            if bits not in (1024, 2048, 3072, 4096):
                raise ValueError("Unsupported RSA modulus size")
            output = _artifact("RSA PRIVATE KEY", {"bits": bits, "id": token_hex(32)})
        elif subcommand == "req":
            key = _read(_file(state, options["-key"]), "RSA PRIVATE KEY")
            subject = options["-subj"].strip("/")
            if not subject:
                raise ValueError("Empty certificate subject")
            if "-x509" in options:
                days = int(options.get("-days", "30"))
                if not 1 <= days <= 36500:
                    raise ValueError("Invalid certificate lifetime")
                now = datetime.now(UTC)
                output = _certificate(Certificate(subject, subject, now, now + timedelta(days=days)))
            else:
                output = _artifact("CERTIFICATE REQUEST", {"subject": subject, "bits": key["bits"],
                                   "public_id": hashlib.sha256(key["id"].encode()).hexdigest()})
        elif subcommand == "s_client":
            host, _, port = options["-connect"].rpartition(":")
            session = state.web_endpoint(host, int(port)).handshake(options.get("-servername", host))
            output = f"CONNECTED\nProtocol: {session.version}\nCipher: {session.cipher_suite}\n" + _certificate(session.certificate)
        elif subcommand == "x509":
            content = _file(state, options["-in"]) if "-in" in options else stdin
            cert = _read(content, "CERTIFICATE")
            output = ""
            if "-text" in options:
                output = (f"Certificate:\n  Subject: {cert['subject']}\n  Issuer: {cert['issuer']}\n"
                          f"  Not Before: {cert['not_before']}\n  Not After: {cert['not_after']}\n"
                          f"  DNS names: {', '.join(cert['dns_names'])}\n")
            if "-noout" not in options:
                output += _artifact("CERTIFICATE", cert)
        else:
            algorithm = "sha512" if "-sha512" in options else "sha256"
            content = _file(state, positional[0]) if positional else stdin
            output = f"{algorithm.upper()}({positional[0] if positional else 'stdin'})= {hashlib.new(algorithm, content.encode()).hexdigest()}\n"
        if "-out" in options:
            file = state.output_file(options["-out"])
            file.content = output
            if subcommand == "genrsa":
                file.mode = 0o600
            output = ""
        return CommandResult(output)
    except (ValueError, KeyError, TypeError, OSError, StopIteration, AttributeError) as error:
        return CommandResult(stderr=f"openssl: invalid input: {error}\n", exit_code=1)
