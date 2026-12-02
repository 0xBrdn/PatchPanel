import hashlib
import hmac
import secrets
from dataclasses import dataclass
from typing import ClassVar, Self


def _signed_fields(
    code: int, identifier: int, nonce: bytes, secret: bytes, attributes: bytes = b""
) -> tuple[bytes, bytes]:
    if not 0 <= identifier <= 255:
        raise ValueError("RADIUS identifier must be between 0 and 255")
    if len(nonce) != 16:
        raise ValueError("Request authenticator must be 16 bytes")
    if not secret:
        raise ValueError("Shared secret must contain at least one byte")
    length = 38 + len(attributes)
    if length > 4096:
        raise ValueError("RADIUS packet exceeds 4096 bytes")
    prefix = bytes((code, identifier)) + length.to_bytes(2) + nonce + attributes + bytes((80, 18))
    signature = hmac.digest(secret, prefix + bytes(16), "md5")
    authenticator = nonce if code == 1 else hashlib.md5(prefix + signature + secret).digest()
    return authenticator, signature


@dataclass(frozen=True)
class RadiusPacket:
    code: ClassVar[int]
    identifier: int
    authenticator: bytes
    message_authenticator: bytes


@dataclass(frozen=True)
class AccessRequest(RadiusPacket):
    code = 1
    attributes: bytes = b""

    @classmethod
    def create(cls, identifier: int, secret: bytes, attributes: bytes = b"") -> Self:
        fields = _signed_fields(cls.code, identifier, secrets.token_bytes(16), secret, attributes)
        return cls(identifier, *fields, attributes)

    def validates(self, secret: bytes) -> bool:
        _, signature = _signed_fields(self.code, self.identifier, self.authenticator, secret, self.attributes)
        return hmac.compare_digest(self.message_authenticator, signature)


class _AccessResponse(RadiusPacket):
    @classmethod
    def create(cls, request: AccessRequest, secret: bytes) -> Self:
        fields = _signed_fields(cls.code, request.identifier, request.authenticator, secret)
        return cls(request.identifier, *fields)

    def validates(self, request: AccessRequest, secret: bytes) -> bool:
        expected = self.create(request, secret)
        return (
            self.identifier == expected.identifier
            and hmac.compare_digest(self.message_authenticator, expected.message_authenticator)
            and hmac.compare_digest(self.authenticator, expected.authenticator)
        )


@dataclass(frozen=True)
class AccessAccept(_AccessResponse):
    code = 2


@dataclass(frozen=True)
class AccessReject(_AccessResponse):
    code = 3
