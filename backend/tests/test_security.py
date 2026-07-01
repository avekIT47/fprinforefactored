"""Unit: пароли и JWT."""

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    hashed = hash_password("correct horse battery staple")
    assert hashed != "correct horse battery staple"
    assert hashed.startswith("$argon2")
    assert verify_password("correct horse battery staple", hashed)
    assert not verify_password("wrong password", hashed)


def test_access_token_roundtrip():
    token = create_access_token("user-123")
    payload = decode_token(token, "access")
    assert payload is not None
    assert payload["sub"] == "user-123"


def test_token_type_is_enforced():
    refresh = create_refresh_token("user-123")
    assert decode_token(refresh, "access") is None
    assert decode_token(refresh, "refresh") is not None


def test_garbage_token_rejected():
    assert decode_token("not-a-jwt", "access") is None


def test_token_carries_version_for_revocation():
    token = create_access_token("user-123", token_version=7)
    payload = decode_token(token, "access")
    assert payload is not None
    assert payload["ver"] == 7


def test_token_version_defaults_to_zero():
    payload = decode_token(create_refresh_token("user-123"), "refresh")
    assert payload is not None
    assert payload["ver"] == 0
