from datetime import UTC, datetime, timedelta
from hashlib import sha256

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.cli.linux.web import WebEndpoint
from patchpanel.packets.http_tls import Certificate, HttpRequest, HttpResponse


def test_curl_and_certificate_inspection_share_the_tls_endpoint() -> None:
    shell = LinuxShell(ShellState("alice", "desk"))
    now = datetime.now(UTC)
    cert = Certificate("site", "lab", now - timedelta(days=1), now + timedelta(days=1))
    seen = []

    def handle(request: HttpRequest) -> HttpResponse:
        seen.append(request)
        return HttpResponse(200, body=request.body or b"Ready")

    shell.state.web_endpoints["site", 443] = WebEndpoint(handle, cert)
    assert shell.execute("curl https://site/").exit_code
    assert shell.execute("curl -k -X POST -u alice:test -H 'X-Test: yes' -d 'hello' https://site/p?q=1").stdout == "hello"
    assert seen[-1].method == "POST" and seen[-1].target == "/p?q=1"
    assert ("X-Test", "yes") in seen[-1].headers and seen[-1].encrypted
    assert ("Authorization", "Basic YWxpY2U6dGVzdA==") in seen[-1].headers
    shell.state.trusted_certificates.add(cert)
    assert shell.execute("curl https://site").stdout == "Ready"
    assert "Issuer: lab" in shell.execute("openssl s_client -connect site:443 | openssl x509 -text -noout").stdout
    assert shell.execute("curl https://unregistered").exit_code


def test_openssl_uses_the_virtual_filesystem() -> None:
    shell = LinuxShell(ShellState("alice", "desk"))
    assert not shell.execute("openssl genrsa -out lab.key 2048").exit_code
    assert shell.state.lookup("lab.key").mode == 0o600
    assert not shell.execute("openssl req -new -key lab.key -subj /CN=site -out lab.csr").exit_code
    assert "CERTIFICATE REQUEST" in shell.execute("cat lab.csr").stdout
    assert not shell.execute("openssl req -x509 -key lab.key -subj /CN=site -out lab.crt").exit_code
    assert "Subject: CN=site" in shell.execute("openssl x509 -in lab.crt -text -noout").stdout
    assert sha256(b"hello").hexdigest() in shell.execute("echo -n hello | openssl dgst -sha256").stdout
