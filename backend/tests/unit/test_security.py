from datetime import timedelta
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.exceptions.custom_exceptions import UnauthorizedException


def test_hash_password_is_not_plaintext_and_verifies():
    raw = "StrongPass123!"
    hashed = hash_password(raw)
    assert hashed != raw
    assert verify_password(raw, hashed) is True
    assert verify_password("WrongPass", hashed) is False


def test_create_and_decode_access_token():
    token = create_access_token({"sub": "1", "role": "USER"})
    payload = decode_access_token(token)
    assert payload["sub"] == "1"
    assert payload["role"] == "USER"
    assert "exp" in payload


def test_decode_expired_token_raises_unauthorized():
    token = create_access_token(
        {"sub": "1", "role": "USER"},
        expires_delta=timedelta(seconds=-5),
    )
    with pytest.raises(UnauthorizedException, match="Invalid or expired"):
        decode_access_token(token)


def test_decode_tampered_token_raises_unauthorized():
    with pytest.raises(UnauthorizedException, match="Invalid or expired"):
        decode_access_token("not.a.valid.jwt")
