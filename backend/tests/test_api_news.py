"""Integration: админ-CRUD новостей и публичная выдача."""

import pytest

from tests.conftest import create_user, login, requires_db

pytestmark = requires_db


@pytest.fixture(autouse=True)
async def users(db_schema):
    await create_user("news-admin@test.ru", "password-admin-1", ["administrator"])
    await create_user("news-editor@test.ru", "password-editor1", ["region_editor"])


async def test_editor_cannot_manage_news(client):
    """Новости — общероссийский контент: региональный редактор не управляет ими."""
    await login(client, "news-editor@test.ru", "password-editor1")
    resp = await client.post("/api/v1/admin/news", json={"title": "Тест"})
    assert resp.status_code == 403


async def test_create_lists_and_public_visibility(client):
    await login(client, "news-admin@test.ru", "password-admin-1")
    create = await client.post(
        "/api/v1/admin/news",
        json={
            "title": "Открыт сезон 2026",
            "excerpt": "Короткое описание",
            "body": "Полный текст новости",
        },
    )
    assert create.status_code == 201
    data = create.json()
    assert data["slug"]  # сгенерирован из заголовка (транслит)
    assert data["is_published"] is True
    slug = data["slug"]

    admin_list = await client.get("/api/v1/admin/news")
    assert admin_list.status_code == 200
    assert any(n["slug"] == slug for n in admin_list.json()["items"])

    public = await client.get(f"/api/v1/news/{slug}")
    assert public.status_code == 200
    assert public.json()["body"] == "Полный текст новости"


async def test_unpublished_hidden_from_public_but_listed_in_admin(client):
    await login(client, "news-admin@test.ru", "password-admin-1")
    create = await client.post(
        "/api/v1/admin/news", json={"title": "Черновик новости", "is_published": False}
    )
    slug = create.json()["slug"]

    assert (await client.get(f"/api/v1/news/{slug}")).status_code == 404
    admin_list = await client.get("/api/v1/admin/news")
    assert any(n["slug"] == slug for n in admin_list.json()["items"])


async def test_update_and_delete(client):
    await login(client, "news-admin@test.ru", "password-admin-1")
    create = await client.post("/api/v1/admin/news", json={"title": "Заголовок"})
    news_id = create.json()["id"]
    slug = create.json()["slug"]

    patch = await client.patch(
        f"/api/v1/admin/news/{news_id}", json={"title": "Новый заголовок"}
    )
    assert patch.status_code == 200
    assert patch.json()["title"] == "Новый заголовок"

    delete = await client.delete(f"/api/v1/admin/news/{news_id}")
    assert delete.status_code == 204
    assert (await client.get(f"/api/v1/news/{slug}")).status_code == 404


async def test_duplicate_titles_get_unique_slugs(client):
    await login(client, "news-admin@test.ru", "password-admin-1")
    a = await client.post("/api/v1/admin/news", json={"title": "Дубликат"})
    b = await client.post("/api/v1/admin/news", json={"title": "Дубликат"})
    assert a.json()["slug"] != b.json()["slug"]
