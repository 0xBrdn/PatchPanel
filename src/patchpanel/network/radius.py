import hashlib
import hmac
import secrets
from collections.abc import Iterable, Mapping

from patchpanel.addresses import normalize_mac
from patchpanel.packets.radius import AccessAccept, AccessReject, AccessRequest


_USER_NAME = 1
_CHAP_PASSWORD = 3
_CALLING_STATION_ID = 31
_CHAP_CHALLENGE = 60
_SIMULATED_CERTIFICATE_PIN = 192


def _attribute(kind: int, value: bytes) -> bytes:
    if not 1 <= len(value) <= 253:
        raise ValueError("RADIUS attribute value must contain 1 to 253 bytes")
    return bytes((kind, len(value) + 2)) + value


def _chap(identifier: int, password: str, challenge: bytes) -> bytes:
    prefix = bytes((identifier,))
    return prefix + hashlib.md5(prefix + password.encode() + challenge).digest()


def password_request(identifier: int, secret: bytes, username: str, password: str) -> AccessRequest:
    challenge = secrets.token_bytes(16)
    attributes = (
        _attribute(_USER_NAME, username.encode())
        + _attribute(_CHAP_CHALLENGE, challenge)
        + _attribute(_CHAP_PASSWORD, _chap(identifier, password, challenge))
    )
    return AccessRequest.create(identifier, secret, attributes)


def certificate_request(identifier: int, secret: bytes, certificate_der: bytes) -> AccessRequest:
    pin = hashlib.sha256(certificate_der).digest()
    return AccessRequest.create(identifier, secret, _attribute(_SIMULATED_CERTIFICATE_PIN, pin))


def mab_request(identifier: int, secret: bytes, mac: str) -> AccessRequest:
    address = normalize_mac(mac).encode()
    return AccessRequest.create(identifier, secret, _attribute(_CALLING_STATION_ID, address))


class RadiusServer:
    def __init__(
        self,
        secret: bytes,
        *,
        users: Mapping[str, str] | None = None,
        client_certificates: Iterable[bytes] = (),
        mac_whitelist: Iterable[str] = (),
    ) -> None:
        if not secret:
            raise ValueError("Shared secret must contain at least one byte")
        self._secret = secret
        self._users = dict(users or {})
        self._pins = {hashlib.sha256(cert).digest() for cert in client_certificates if cert}
        self._macs = {normalize_mac(mac) for mac in mac_whitelist}

    def authenticate(self, request: AccessRequest) -> AccessAccept | AccessReject | None:
        try:
            if not request.validates(self._secret):
                return None
        except ValueError:
            return None
        reply = AccessAccept if self._authorized(request.attributes) else AccessReject
        return reply.create(request, self._secret)

    def _authorized(self, data: bytes) -> bool:
        attributes: dict[int, bytes] = {}
        while data:
            if len(data) < 2:
                return False
            kind, length = data[:2]
            if not 3 <= length <= len(data) or kind in attributes:
                return False
            attributes[kind], data = data[2:length], data[length:]

        try:
            if attributes.keys() == {_USER_NAME, _CHAP_PASSWORD, _CHAP_CHALLENGE}:
                password = self._users.get(attributes[_USER_NAME].decode())
                proof = attributes[_CHAP_PASSWORD]
                if password is None or len(proof) != 17:
                    return False
                expected = _chap(proof[0], password, attributes[_CHAP_CHALLENGE])
                return hmac.compare_digest(proof, expected)
            if attributes.keys() == {_SIMULATED_CERTIFICATE_PIN}:
                return attributes[_SIMULATED_CERTIFICATE_PIN] in self._pins
            if attributes.keys() == {_CALLING_STATION_ID}:
                return normalize_mac(attributes[_CALLING_STATION_ID].decode()) in self._macs
        except ValueError:
            return False
        return False
