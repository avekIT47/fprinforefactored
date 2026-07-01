"""Пароли (argon2id) и JWT (access/refresh)."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import settings

_hasher = PasswordHasher()  # argon2id по умолчанию

ACCESS_COOKIE = "fpr_access"
REFRESH_COOKIE = "fpr_refresh"


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def _encode(payload: dict[str, Any], expires_delta: timedelta, token_type: str) -> str:
    now = datetime.now(UTC)
    to_encode = {
        **payload,
        "iat": now,
        "exp": now + expires_delta,
        "jti": uuid.uuid4().hex,
        "type": token_type,
    }
    return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(user_id: str, token_version: int = 0) -> str:
    return _encode(
        {"sub": user_id, "ver": token_version},
        timedelta(minutes=settings.access_token_minutes),
        "access",
    )


def create_refresh_token(user_id: str, token_version: int = 0) -> str:
    return _encode(
        {"sub": user_id, "ver": token_version},
        timedelta(days=settings.refresh_token_days),
        "refresh",
    )


def decode_token(token: str, expected_type: str) -> dict[str, Any] | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        return None
    if payload.get("type") != expected_type:
        return None
    return payload
