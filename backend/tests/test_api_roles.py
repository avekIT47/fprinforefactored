"""Integration: роли и права доступа (ключевые сценарии ТЗ)."""

import pytest

from tests.conftest import create_user, login, requires_db

pytestmark = requires_db


@pytest.fixture(autouse=True)
async def users(db_schema):
    await create_user("roles-admin@test.ru", "password-admin-1", ["administrator"])
    await create_user(
        "roles-editor@test.ru", "password-editor-1", ["region_editor"], region_codes=["RU-MOW"]
    )
    await create_user("roles-moderator@test.ru", "password-moder-1", ["moderator"])
    await create_user("roles-nobody@test.ru", "password-nobody-1", [])


async def _region_id(client, slug: str) -> str:
    return (await client.get(f"/api/v1/regions/{slug}")).json()["id"]


async def _branch_id(client, slug: str) -> str:
    return (await client.get(f"/api/v1/regions/{slug}")).json()["branch"]["id"]


async def test_anonymous_cannot_access_admin(client):
    response = await client.get("/api/v1/admin/dashboard")
    assert response.status_code == 401


async def test_user_without_roles_gets_403(client):
    await login(client, "roles-nobody@test.ru", "password-nobody-1")
    response = await client.get("/api/v1/admin/dashboard")
    assert response.status_code == 403


async def test_editor_cannot_edit_foreign_region(client):
    await login(client, "roles-editor@test.ru", "password-editor-1")
    foreign_branch = await _branch_id(client, "sankt-peterburg")
    response = await client.patch(
        f"/api/v1/admin/branches/{foreign_branch}", json={"short_name": "Хак"}
    )
    assert response.status_code == 403


async def test_editor_cannot_open_foreign_region_card(client):
    await login(client, "roles-editor@test.ru", "password-editor-1")
    foreign_region = await _region_id(client, "sankt-peterburg")
    response = await client.get(f"/api/v1/admin/regions/{foreign_region}")
    assert response.status_code == 403


async def test_editor_edit_own_region_goes_to_moderation(client):
    """MODERATION_REQUIRED=true: правка редактора попадает в очередь, не в бой."""
    await login(client, "roles-editor@test.ru", "password-editor-1")
    own_branch = await _branch_id(client, "moskva")
    response = await client.patch(
        f"/api/v1/admin/branches/{own_branch}",
        json={"description": "Тестовое описание от редактора"},
    )
    assert response.status_code == 200
    # описание ещё не применено
    detail = await client.get("/api/v1/regions/moskva")
    assert detail.json()["branch"]["description"] != "Тестовое описание от редактора"


async def test_editor_cannot_manage_users(client):
    await login(client, "roles-editor@test.ru", "password-editor-1")
    response = await client.get("/api/v1/admin/users")
    assert response.status_code == 403


async def test_moderator_approves_editor_change(client):
    await login(client, "roles-editor@test.ru", "password-editor-1")
    own_branch = await _branch_id(client, "moskva")
    await client.patch(
        f"/api/v1/admin/branches/{own_branch}",
        json={"description": "Описание, одобренное модератором"},
    )
    await client.post("/api/v1/auth/logout")

    await login(client, "roles-moderator@test.ru", "password-moder-1")
    queue = (await client.get("/api/v1/admin/moderation", params={"status": "pending"})).json()
    assert queue["total"] >= 1
    item = next(i for i in queue["items"] if i["action"] == "branch.update")
    resolved = await client.post(
        f"/api/v1/admin/moderation/{item['id']}/resolve", json={"action": "approve"}
    )
    assert resolved.status_code == 200

    detail = await client.get("/api/v1/regions/moskva")
    assert detail.json()["branch"]["description"] == "Описание, одобренное модератором"


async def test_moderator_cannot_manage_users(client):
    await login(client, "roles-moderator@test.ru", "password-moder-1")
    response = await client.get("/api/v1/admin/users")
    assert response.status_code == 403


async def test_admin_edits_apply_immediately_and_audited(client):
    await login(client, "roles-admin@test.ru", "password-admin-1")
    branch = await _branch_id(client, "moskva")
    response = await client.patch(
        f"/api/v1/admin/branches/{branch}",
        json={"official_name": "Федерация пауэрлифтинга города Москвы", "data_status": "confirmed"},
    )
    assert response.status_code == 200
    assert response.json()["official_name"] == "Федерация пауэрлифтинга города Москвы"

    audit = (await client.get("/api/v1/admin/audit-log", params={"q": "branch.update"})).json()
    assert audit["total"] >= 1


async def test_admin_creates_user_and_assigns_region(client):
    await login(client, "roles-admin@test.ru", "password-admin-1")
    created = await client.post(
        "/api/v1/admin/users",
        json={
            "email": "new-editor@test.ru",
            "full_name": "Новый Редактор",
            "password": "password-new-edit-1",
            "roles": ["region_editor"],
        },
    )
    assert created.status_code == 201
    user_id = created.json()["id"]
    updated = await client.patch(
        f"/api/v1/admin/users/{user_id}", json={"region_codes": ["RU-SPE"]}
    )
    assert updated.status_code == 200
    assert updated.json()["region_codes"] == ["RU-SPE"]


async def test_imports_require_admin(client):
    await login(client, "roles-editor@test.ru", "password-editor-1")
    response = await client.get("/api/v1/imports/runs")
    assert response.status_code == 403
