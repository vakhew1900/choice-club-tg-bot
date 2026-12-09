import base64
import os
import time
import uuid
from typing import Final
from uuid import UUID

_SHORT_UUID_LEN: Final[int] = 22
_UUID_BYTE_LEN: Final[int] = 16


def new_uuid() -> UUID:
    """Generate an RFC 9562 UUIDv7 (uses stdlib uuid.uuid7 on Python 3.14+ with 3.12+ fallback)."""
    stdlib_uuid7 = getattr(uuid, "uuid7", None)
    if callable(stdlib_uuid7):
        return stdlib_uuid7()

    timestamp_ms = time.time_ns() // 1_000_000
    rand_bytes = os.urandom(10)
    value = bytearray(_UUID_BYTE_LEN)
    value[0:6] = timestamp_ms.to_bytes(6, "big")
    value[6] = (rand_bytes[0] & 0x0F) | 0x70  # version 7
    value[7] = rand_bytes[1]
    value[8] = (rand_bytes[2] & 0x3F) | 0x80  # RFC 4122/9562 variant
    value[9:16] = rand_bytes[3:10]
    return UUID(bytes=bytes(value))


def uuid_to_short(value: UUID) -> str:
    """Encode a 16-byte UUID into a 22-char URL/Telegram-safe base64url string."""
    return base64.urlsafe_b64encode(value.bytes).rstrip(b"=").decode("ascii")


def short_to_uuid(raw: str) -> UUID:
    """Decode a 22-char base64url string back into a UUID."""
    if len(raw) != _SHORT_UUID_LEN:
        raise ValueError(f"Short UUID must be {_SHORT_UUID_LEN} characters long.")
    try:
        decoded = base64.urlsafe_b64decode(raw + "==")
    except Exception as exc:
        raise ValueError("Invalid base64url short UUID.") from exc
    if len(decoded) != _UUID_BYTE_LEN:
        raise ValueError("Decoded short UUID has invalid byte length.")
    return UUID(bytes=decoded)
