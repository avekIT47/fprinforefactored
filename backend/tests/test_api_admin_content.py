"""Integration: админ-CRUD протоколов, календаря, документов и права редакторов.

Загрузка файлов (MinIO) здесь не тестируется — conftest намеренно указывает
S3 на недоступный адрес; покрыты создание/список/удаление и контроль доступа.
"""

import pytest

from tests.conftest import create_user, login, requires_db

pytestmark = requires_db

ADMIN = "content-admin@test.ru"
EDITOR = "content-editor@test.ru"
PWD = "password-content-1"


@pytest.fixture(autouse=True)
async def users(db_schema):
    await create_user(ADMIN, PWD, ["administrator"])
    # Редактор назначен только на Москву (RU-MOW)
    await create_user(EDITOR, PWD, ["region_editor"], ["RU-MOW"])


# ===== Протоколы =====


async def test_admin_protocol_create_list_delete(client):
    await login(client, ADMIN, PWD)
    create = await client.post(
        "/api/v1/admin/protocols", json={"title": "Чемпионат России 2026", "year": 2026}
    )
    assert create.status_code == 201
    protocol_id = create.json()["id"]

    listed = await client.get("/api/v1/admin/protocols?year=2026")
    assert listed.status_code == 200
    assert any(p["id"] == protocol_id for p in listed.json()["items"])

    delete = await client.delete(f"/api/v1/admin/protocols/{protocol_id}")
    assert delete.status_code == 204


async def test_editor_needs_assigned_region(client):
    """Редактор без region_code не может создавать общероссийский контент."""
    await login(client, EDITOR, PWD)
    resp = await client.post("/api/v1/admin/protocols", json={"title": "Без региона", "year": 2026})
    assert resp.status_code == 403


async def test_editor_can_create_for_own_region(client):
    await login(client, EDITOR, PWD)
    resp = await client.post(
        "/api/v1/admin/protocols",
        json={"title": "Кубок Москвы 2026", "year": 2026, "region_code": "RU-MOW"},
    )
    assert resp.status_code == 201


async def test_editor_cannot_create_for_foreign_region(client):
    await login(client, EDITOR, PWD)
    resp = await client.post(
        "/api/v1/admin/protocols",
        json={"title": "Чужой регион", "year": 2026, "region_code": "RU-MOS"},
    )
    assert resp.status_code == 403


# ===== Календарь =====


async def test_admin_competition_create_list_delete(client):
    await login(client, ADMIN, PWD)
    create = await client.post(
        "/api/v1/admin/calendar",
        json={"title": "Открытый турнир", "starts_on": "2026-09-01", "city": "Москва"},
    )
    assert create.status_code == 201
    comp_id = create.json()["id"]

    listed = await client.get("/api/v1/admin/calendar?year=2026")
    assert listed.status_code == 200
    assert any(c["id"] == comp_id for c in listed.json()["items"])

    assert (await client.delete(f"/api/v1/admin/calendar/{comp_id}")).status_code == 204


# ===== Документы =====


async def test_admin_document_create_list_delete(client):
    await login(client, ADMIN, PWD)
    create = await client.post(
        "/api/v1/admin/documents",
        json={"title": "Положение о соревнованиях", "category": "regulations"},
    )
    assert create.status_code == 201
    doc_id = create.json()["id"]

    listed = await client.get("/api/v1/admin/documents?category=regulations")
    assert listed.status_code == 200
    assert any(d["id"] == doc_id for d in listed.json()["items"])

    assert (await client.delete(f"/api/v1/admin/documents/{doc_id}")).status_code == 204
