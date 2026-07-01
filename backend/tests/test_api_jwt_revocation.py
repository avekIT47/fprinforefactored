"""Integration: отзыв JWT через token_version.

is_active и роли проверяются по свежей записи БД при каждом запросе, поэтому
блокировка/смена роли действуют сразу. Реальный пробел был в logout и смене
пароля — выпущенный токен (особенно refresh на 30 дней) оставался валиден.
token_version закрывает это: инкремент обнуляет все ранее выпущенные токены.
"""

import httpx
import pytest

from app.main import app
from tests.conftest import create_user, login, requires_db

pytestmark = requires_db


@pytest.fixture(autouse=True)
async def users(db_schema):
    await create_user("revoke-admin@test.ru", "password-admin-1", ["administrator"])
    await create_user("revoke-victim@test.ru", "password-victim1", ["region_editor"])


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
        headers={"X-Requested-With": "XMLHttpRequest"},
    )


async def test_logout_revokes_existing_token(client):
    await login(client, "revoke-admin@test.ru", "password-admin-1")
    token = client.cookies.get("fpr_access")
    assert token

    assert (await client.post("/api/v1/auth/logout")).status_code == 200

    # старый токен предъявляем явно — он уже отозван (token_version увеличен)
    me = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 401


async def test_refresh_rejected_after_logout(client):
    await login(client, "revoke-admin@test.ru", "password-admin-1")
    refresh_token = client.cookies.get("fpr_refresh")
    assert refresh_token

    await client.post("/api/v1/auth/logout")

    # старый refresh-токен не продлевает сессию после logout
    client.cookies.set("fpr_refresh", refresh_token)
    resp = await client.post("/api/v1/auth/refresh")
    assert resp.status_code == 401


async def test_password_change_revokes_existing_token(client):
    # жертва входит и получает рабочий токен
    async with _client() as victim:
        await login(victim, "revoke-victim@test.ru", "password-victim1")
        token = victim.cookies.get("fpr_access")
        assert (await victim.get("/api/v1/auth/me")).status_code == 200

    # админ меняет жертве пароль (роль и is_active не трогаем)
    await login(client, "revoke-admin@test.ru", "password-admin-1")
    users = (await client.get("/api/v1/admin/users")).json()["items"]
    victim_id = next(u["id"] for u in users if u["email"] == "revoke-victim@test.ru")
    patch = await client.patch(
        f"/api/v1/admin/users/{victim_id}", json={"password": "brand-new-password"}
    )
    assert patch.status_code == 200

    # старый токен жертвы отозван сменой пароля
    async with _client() as victim:
        me = await victim.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 401
