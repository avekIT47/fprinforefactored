"""Тестовая конфигурация.

Unit-тесты работают без БД. Интеграционные тесты используют тестовую
PostgreSQL (docker compose -f docker-compose.dev.yml up -d postgres_test);
если она недоступна — интеграционные тесты пропускаются.
"""

import os

# Окружение ДО импорта приложения
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://fpr:fpr@localhost:5433/fpr_test"
)
os.environ["JWT_SECRET"] = "test-secret-key-for-tests-only-0123456789"
os.environ["MODERATION_REQUIRED"] = "true"
os.environ["AUTO_SEED_LOGOS"] = "false"
os.environ["S3_ENDPOINT"] = "localhost:19000"  # заведомо недоступен — файлы не тестируем тут
os.environ["ADMIN_EMAIL"] = ""
os.environ["ADMIN_PASSWORD"] = ""

import asyncio  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402
from sqlalchemy import select, text  # noqa: E402

from app.core import rate_limit  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import async_session_factory, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Region, RegionAssignment, Role, User  # noqa: E402
from app.seed.regions import seed_regions  # noqa: E402


def _db_available() -> bool:
    """Проверяет доступность тестовой БД на одноразовом движке,
    чтобы не привязывать пул приложения к временному event loop."""
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.pool import NullPool

    async def probe() -> bool:
        probe_engine = create_async_engine(os.environ["DATABASE_URL"], poolclass=NullPool)
        try:
            async with probe_engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception:  # noqa: BLE001
            return False
        finally:
            await probe_engine.dispose()

    try:
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(probe())
        finally:
            loop.close()
    except Exception:  # noqa: BLE001
        return False


DB_AVAILABLE = _db_available()

requires_db = pytest.mark.skipif(
    not DB_AVAILABLE,
    reason="Тестовая PostgreSQL недоступна (docker compose -f docker-compose.dev.yml up -d postgres_test)",
)


@pytest.fixture(scope="session")
async def db_schema():
    """Создаёт схему и сидирует регионы один раз за сессию."""
    if not DB_AVAILABLE:
        pytest.skip("БД недоступна")
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS unaccent"))
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    await seed_regions()
    yield


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Изолируем rate limiter между тестами (в тестах один «IP»)."""
    rate_limit._limiter.reset()
    yield


@pytest.fixture
async def client(db_schema):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://testserver",
        headers={"X-Requested-With": "XMLHttpRequest"},
    ) as test_client:
        yield test_client


async def create_user(email: str, password: str, roles: list[str], region_codes: list[str] | None = None) -> None:
    """Создаёт пользователя напрямую в БД (идемпотентно по email)."""
    async with async_session_factory() as db:
        existing = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
        if existing:
            return
        user = User(email=email, full_name=f"Тест {email}", password_hash=hash_password(password))
        role_rows = (await db.execute(select(Role).where(Role.name.in_(roles)))).scalars().all()
        user.roles.extend(role_rows)
        db.add(user)
        await db.flush()
        for code in region_codes or []:
            region = (await db.execute(select(Region).where(Region.code == code))).scalar_one()
            db.add(RegionAssignment(user_id=user.id, region_id=region.id))
        await db.commit()


async def login(client: httpx.AsyncClient, email: str, password: str) -> httpx.Response:
    return await client.post("/api/v1/auth/login", json={"email": email, "password": password})
