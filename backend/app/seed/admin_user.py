"""Создание первичного администратора из переменных окружения.

ADMIN_EMAIL / ADMIN_PASSWORD задаются в .env; пароль в коде не хранится.
Запуск: python -m app.seed.admin_user
"""

import asyncio

from sqlalchemy import select

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.security import hash_password
from app.db.session import async_session_factory
from app.models import Role, User

logger = get_logger(__name__)


async def seed_admin() -> None:
    if not settings.admin_email or not settings.admin_password:
        logger.warning("admin_seed_skipped", reason="ADMIN_EMAIL/ADMIN_PASSWORD не заданы")
        return
    if len(settings.admin_password) < 10:
        logger.error("admin_seed_failed", reason="пароль короче 10 символов")
        return

    async with async_session_factory() as db:
        email = settings.admin_email.lower()
        result = await db.execute(select(User).where(User.email == email))
        if result.scalar_one_or_none() is not None:
            logger.info("admin_exists", email=email)
            return
        role_result = await db.execute(select(Role).where(Role.name == "administrator"))
        role = role_result.scalar_one_or_none()
        if role is None:
            role = Role(name="administrator")
            db.add(role)
            await db.flush()
        user = User(
            email=email,
            full_name=settings.admin_full_name,
            password_hash=hash_password(settings.admin_password),
            is_active=True,
        )
        user.roles.append(role)
        db.add(user)
        await db.commit()
        logger.info("admin_created", email=email)


if __name__ == "__main__":
    configure_logging()
    asyncio.run(seed_admin())
