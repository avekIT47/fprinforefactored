"""Integration: авторизация (cookies, refresh, CSRF, rate limit)."""

import pytest

from tests.conftest import create_user, login, requires_db

pytestmark = requires_db


@pytest.fixture(autouse=True)
async def users(db_schema):
    await create_user("auth-admin@test.ru", "password-admin-1", ["administrator"])


async def test_login_wrong_password_401(client):
    response = await login(client, "auth-admin@test.ru", "wrong-password")
    assert response.status_code == 401


async def test_login_unknown_user_401(client):
    response = await login(client, "ghost@test.ru", "whatever-pass")
    assert response.status_code == 401


async def test_login_sets_httponly_cookies_and_me_works(client):
    response = await login(client, "auth-admin@test.ru", "password-admin-1")
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "auth-admin@test.ru"
    assert "administrator" in body["roles"]

    set_cookie = ";".join(response.headers.get_list("set-cookie"))
    assert "fpr_access" in set_cookie
    assert "HttpOnly" in set_cookie

    me = await client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "auth-admin@test.ru"


async def test_me_without_login_401(client):
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


async def test_refresh_rotates_access(client):
    await login(client, "auth-admin@test.ru", "password-admin-1")
    response = await client.post("/api/v1/auth/refresh")
    assert response.status_code == 200
    me = await client.get("/api/v1/auth/me")
    assert me.status_code == 200


async def test_logout_clears_session(client):
    await login(client, "auth-admin@test.ru", "password-admin-1")
    await client.post("/api/v1/auth/logout")
    me = await client.get("/api/v1/auth/me")
    assert me.status_code == 401


async def test_csrf_header_required_for_unsafe_methods(client):
    await login(client, "auth-admin@test.ru", "password-admin-1")
    response = await client.post(
        "/api/v1/auth/logout", headers={"X-Requested-With": ""}
    )
    assert response.status_code == 403
    assert "CSRF" in response.json()["detail"]


async def test_login_rate_limited(client):
    for _ in range(5):
        await login(client, "auth-admin@test.ru", "wrong-password")
    response = await login(client, "auth-admin@test.ru", "wrong-password")
    assert response.status_code == 429
