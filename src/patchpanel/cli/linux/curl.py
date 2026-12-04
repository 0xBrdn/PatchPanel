from base64 import b64encode
from urllib.parse import urlsplit

from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import ShellState
from patchpanel.packets.http_tls import HttpRequest


def curl(state: ShellState, command: Command, stdin: str) -> CommandResult:
    headers = []
    url = method = None
    data = b""
    insecure = post = False
    args = iter(command.args)
    try:
        for arg in args:
            if arg == "-k":
                insecure = True
            elif arg == "-X":
                method = next(args).upper()
            elif arg in ("-d", "--data"):
                data = next(args).encode()
                post = True
            elif arg == "-u":
                headers.append(("Authorization", "Basic " + b64encode(next(args).encode()).decode()))
            elif arg == "-H":
                name, colon, value = next(args).partition(":")
                if not colon or not name.strip():
                    raise ValueError("Expected a header name and value")
                headers.append((name.strip(), value.strip()))
            elif arg.startswith("-") or url is not None:
                raise ValueError("Unexpected argument")
            else:
                url = arg
        address = urlsplit(url or "")
        if address.scheme not in ("http", "https") or not address.hostname:
            raise ValueError("Expected an HTTP or HTTPS URL")
        tls = address.scheme == "https"
        method = method or ("POST" if post else "GET")
        if method not in ("GET", "POST"):
            raise ValueError("Expected GET or POST")
        endpoint = state.web_endpoint(address.hostname, address.port if address.port is not None else (443 if tls else 80))
        if tls:
            endpoint.handshake(address.hostname)
            if not insecure:
                endpoint.verify(address.hostname, state.trusted_certificates)
        elif endpoint.certificate is not None:
            raise ValueError("Endpoint requires HTTPS")
        if not any(k.lower() == "host" for k, _ in headers):
            headers.append(("Host", address.netloc))
        target = (address.path or "/") + ("?" + address.query if address.query else "")
        response = endpoint.handle(HttpRequest(method, target, tuple(headers), data, tls))
        return CommandResult(response.body.decode(errors="replace"))
    except StopIteration:
        return CommandResult(stderr="curl: missing option value\n", exit_code=2)
    except ValueError as error:
        return CommandResult(stderr=f"curl: {error}\n", exit_code=1)
