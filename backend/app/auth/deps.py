"""Зависимости авторизации: текущий пользователь, роли, доступ к регионам."""

import uuid

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import ACCESS_COOKIE, decode_token
from app.db.session import get_db
from app.models import RegionAssignment, User

ADMIN = "administrator"
EDITOR = "region_editor"
MODERATOR = "moderator"


def _extract_token(request: Request) -> str | None:
    cookie = request.cookies.get(ACCESS_COOKIE)
    if cookie:
        return cookie
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        return header.removeprefix("Bearer ").strip()
    return None


async def get_current_user_optional(
    request: Request, db: AsyncSession = Depends(get_db)
) -> User | None:
    token = _extract_token(request)
    if not token:
        return None
    payload = decode_token(token, "access")
    if not payload:
        return None
    try:
        user_id = uuid.UUID(payload["sub"])
    except (KeyError, ValueError):
        return None
    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        return None
    # Отзыв токена: версия в payload должна совпадать с актуальной в БД.
    # При блокировке/смене ролей/logout token_version инкрементируется.
    if payload.get("ver", 0) != user.token_version:
        return None
    return user


async def get_current_user(user: User | None = Depends(get_current_user_optional)) -> User:
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Требуется авторизация")
    return user


def require_roles(*roles: str):
    async def dependency(user: User = Depends(get_current_user)) -> User:
        if not set(roles) & set(user.role_names):
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Недостаточно прав")
        return user

    return dependency


require_admin = require_roles(ADMIN)
require_moderator = require_roles(ADMIN, MODERATOR)
require_staff = require_roles(ADMIN, MODERATOR, EDITOR)


async def assert_region_access(db: AsyncSession, user: User, region_id: uuid.UUID) -> None:
    """administrator и moderator имеют доступ ко всем регионам;
    region_editor — только к назначенным."""
    names = set(user.role_names)
    if ADMIN in names or MODERATOR in names:
        return
    if EDITOR in names:
        result = await db.execute(
            select(RegionAssignment.id).where(
                RegionAssignment.user_id == user.id, RegionAssignment.region_id == region_id
            )
        )
        if result.scalar_one_or_none() is not None:
            return
    raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Нет доступа к этому региону")
