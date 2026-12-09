import re
import uuid
import pytest

from app.ids import new_uuid, short_to_uuid, uuid_to_short

_TELEGRAM_SAFE_RE = re.compile(r"^[A-Za-z0-9_-]{22}$")


def test_new_uuid_generates_rfc9562_v7() -> None:
    first = new_uuid()
    second = new_uuid()

    assert first.version == 7
    assert second.version == 7
    assert first != second


def test_uuid_short_roundtrip_is_22_chars_and_telegram_safe() -> None:
    for sample in (new_uuid(), uuid.UUID(int=0), uuid.UUID("ffffffff-ffff-ffff-ffff-ffffffffffff")):
        encoded = uuid_to_short(sample)
        assert len(encoded) == 22
        assert _TELEGRAM_SAFE_RE.match(encoded) is not None
        assert short_to_uuid(encoded) == sample


def test_short_to_uuid_rejects_invalid_length() -> None:
    with pytest.raises(ValueError, match="22 characters"):
        short_to_uuid("too-short")
