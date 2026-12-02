import hashlib
import hmac
import secrets
from collections.abc import Iterable, Mapping

from patchpanel.ad.auth import AuthenticationService
from patchpanel.addresses import normalize_mac
from patchpanel.packets.eapol import EapDirectoryChallenge, EapRequestMd5, EapResponse
from patchpanel.packets.radius import AccessAccept, AccessReject, AccessRequest, vlan_attributes


_USER_NAME = 1
_CHAP_PASSWORD = 3
_CALLING_STATION_ID = 31
_CHAP_CHALLENGE = 60
_SIMULATED_CERTIFICATE_PIN = 192
_DIRECTORY_PROOF = 193


def _attribute(kind: int, value: bytes) -> bytes:
    if not 1 <= len(value) <= 253:
        raise ValueError("RADIUS attribute value must contain 1 to 253 bytes")
    return bytes((kind, len(value) + 2)) + value


def chap_proof(identifier: int, password: str, challenge: bytes) -> bytes:
    prefix = bytes((identifier,))
    return prefix + hashlib.md5(prefix + password.encode() + challenge).digest()


def password_request(identifier: int, secret: bytes, username: str, password: str) -> AccessRequest:
    challenge = secrets.token_bytes(16)
    return chap_request(identifier, secret, username.encode(), challenge, chap_proof(identifier, password, challenge))


def chap_request(identifier: int, secret: bytes, identity: bytes, challenge: bytes, proof: bytes) -> AccessRequest:
    attributes = (
        _attribute(_USER_NAME, identity)
        + _attribute(_CHAP_CHALLENGE, challenge)
        + _attribute(_CHAP_PASSWORD, proof)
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
        directory: AuthenticationService | None = None,
        users: Mapping[str, str] | None = None,
        client_certificates: Iterable[bytes] = (),
        mac_whitelist: Iterable[str] = (),
        user_vlans: Mapping[str, int] | None = None,
        certificate_vlans: Mapping[bytes, int] | None = None,
        mac_vlans: Mapping[str, int] | None = None,
    ) -> None:
        if not secret:
            raise ValueError("Shared secret must contain at least one byte")
        self._secret = secret
        self.directory = directory
        self._users = dict(users or {})
        self._pins = {hashlib.sha256(cert).digest() for cert in client_certificates if cert}
        self._macs = {normalize_mac(mac) for mac in mac_whitelist}

        self._vlans = {
            **{(_USER_NAME, (name.casefold() if directory else name).encode()): vlan for name, vlan in (user_vlans or {}).items()},
            **{(_SIMULATED_CERTIFICATE_PIN, hashlib.sha256(cert).digest()): vlan
               for cert, vlan in (certificate_vlans or {}).items()},
            **{(_CALLING_STATION_ID, normalize_mac(mac).encode()): vlan
               for mac, vlan in (mac_vlans or {}).items()},
        }
        for vlan in self._vlans.values():
            vlan_attributes(vlan)

    def eap_challenge(self, identifier: int, identity: bytes, nonce: bytes) -> EapDirectoryChallenge | EapRequestMd5:
        if self.directory is None:
            return EapRequestMd5(identifier, nonce)
        user = self.directory.domain.users.get(identity.decode(errors="replace").casefold())
        salt = user.password_hash.salt if user else secrets.token_bytes(16)
        return EapDirectoryChallenge(identifier, nonce, salt)

    def eap_request(self, secret: bytes, identity: bytes, nonce: bytes, response: EapResponse) -> AccessRequest | None:
        if self.directory is not None:
            if response.eap_type != EapDirectoryChallenge.eap_type or len(response.data) != 32:
                return None
            attributes = _attribute(_USER_NAME, identity) + _attribute(_CHAP_CHALLENGE, nonce)
            return AccessRequest.create(response.identifier, secret, attributes + _attribute(_DIRECTORY_PROOF, response.data))
        if response.eap_type != 4 or len(response.data) != 17 or response.data[0] != 16:
            return None
        proof = bytes((response.identifier,)) + response.data[1:]
        return chap_request(response.identifier, secret, identity, nonce, proof)

    def authenticate(self, request: AccessRequest) -> AccessAccept | AccessReject | None:
        try:
            if not request.validates(self._secret):
                return None
        except ValueError:
            return None
        identity = self._authenticated_identity(request.attributes)
        if identity is None:
            return AccessReject.create(request, self._secret)
        return AccessAccept.create(request, self._secret, self._vlans.get(identity))

    def _authenticated_identity(self, data: bytes) -> tuple[int, bytes] | None:
        attributes: dict[int, bytes] = {}
        while data:
            if len(data) < 2:
                return None
            kind, length = data[:2]
            if not 3 <= length <= len(data) or kind in attributes:
                return None
            attributes[kind], data = data[2:length], data[length:]

        try:
            if self.directory is not None and attributes.keys() == {_USER_NAME, _CHAP_CHALLENGE, _DIRECTORY_PROOF}:
                nonce, proof = attributes[_CHAP_CHALLENGE], attributes[_DIRECTORY_PROOF]
                if len(nonce) != 16 or len(proof) != 32:
                    return None
                user = self.directory.authenticate_radius(attributes[_USER_NAME].decode(), nonce, proof)
                if user is not None:
                    return _USER_NAME, user.name.casefold().encode()
            if self.directory is None and attributes.keys() == {_USER_NAME, _CHAP_PASSWORD, _CHAP_CHALLENGE}:
                password = self._users.get(attributes[_USER_NAME].decode())
                proof = attributes[_CHAP_PASSWORD]
                if password is None or len(proof) != 17:
                    return None
                expected = chap_proof(proof[0], password, attributes[_CHAP_CHALLENGE])
                if hmac.compare_digest(proof, expected):
                    return _USER_NAME, attributes[_USER_NAME]
            if attributes.keys() == {_SIMULATED_CERTIFICATE_PIN}:
                pin = attributes[_SIMULATED_CERTIFICATE_PIN]
                if pin in self._pins:
                    return _SIMULATED_CERTIFICATE_PIN, pin
            if attributes.keys() == {_CALLING_STATION_ID}:
                mac = normalize_mac(attributes[_CALLING_STATION_ID].decode())
                if mac in self._macs:
                    return _CALLING_STATION_ID, mac.encode()
        except ValueError:
            return None
        return None
