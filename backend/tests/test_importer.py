"""Integration: логика импорта — конфликты вместо перезаписи подтверждённых данных."""

import pytest
from sqlalchemy import select

from app.db.session import async_session_factory
from app.models import (
    BranchLink,
    BranchPerson,
    FederationBranch,
    ImportConflict,
    ImportRun,
    Region,
)
from app.parsers.fpr_info import ParsedEntity
from app.parsers.importer import _process_entity, resolve_conflict
from tests.conftest import create_user, requires_db

pytestmark = requires_db


async def _get_branch(db, code: str) -> tuple[Region, FederationBranch]:
    region = (await db.execute(select(Region).where(Region.code == code))).scalar_one()
    return region, region.branch


@pytest.fixture
async def import_run(db_schema):
    async with async_session_factory() as db:
        run = ImportRun(source="test", status="running")
        db.add(run)
        await db.commit()
        await db.refresh(run)
        return run.id


async def test_new_data_applied_with_needs_review(import_run):
    async with async_session_factory() as db:
        run = (await db.execute(select(ImportRun).where(ImportRun.id == import_run))).scalar_one()
        region, branch = await _get_branch(db, "RU-TOM")
        assert branch.data_status == "missing"

        stats = {"new": 0, "unchanged": 0, "conflicts": 0, "errors": 0}
        entity = ParsedEntity(
            entity_type="branch_info",
            payload={"region_code": "RU-TOM", "person": "Сидоров Иван Петрович",
                     "emails": ["tomsk@fpr.ru"], "phones": []},
            raw_fragment="строка из federac.htm",
        )
        await _process_entity(db, run, entity, "http://fpr-info.ru/federac.htm", stats)
        await db.commit()

        assert stats["new"] == 1 and stats["conflicts"] == 0

    async with async_session_factory() as db:
        region, branch = await _get_branch(db, "RU-TOM")
        assert branch.data_status == "needs_review"
        assert region.has_data is True
        assert any(p.full_name == "Сидоров Иван Петрович" for p in branch.people)
        assert any(c.value == "tomsk@fpr.ru" for c in branch.contacts)


async def test_confirmed_data_creates_conflict_not_overwrite(import_run):
    async with async_session_factory() as db:
        run = (await db.execute(select(ImportRun).where(ImportRun.id == import_run))).scalar_one()
        region, branch = await _get_branch(db, "RU-OMS")
        # вручную подтверждённые данные
        db.add(BranchPerson(branch_id=branch.id, full_name="Прежний Руководитель", source="manual"))
        branch.data_status = "confirmed"
        await db.commit()

        stats = {"new": 0, "unchanged": 0, "conflicts": 0, "errors": 0}
        entity = ParsedEntity(
            entity_type="branch_info",
            payload={"region_code": "RU-OMS", "person": "Новый Кандидат",
                     "emails": [], "phones": []},
        )
        await _process_entity(db, run, entity, "http://fpr-info.ru/federac.htm", stats)
        await db.commit()
        assert stats["conflicts"] == 1

    async with async_session_factory() as db:
        region, branch = await _get_branch(db, "RU-OMS")
        names = [p.full_name for p in branch.people]
        assert "Новый Кандидат" not in names  # не перетёрто
        conflict = (
            await db.execute(
                select(ImportConflict).where(
                    ImportConflict.entity_type == "branch_person",
                    ImportConflict.new_value == "Новый Кандидат",
                    ImportConflict.status == "open",
                )
            )
        ).scalars().first()
        assert conflict is not None
        assert conflict.current_value == "Прежний Руководитель"


async def test_conflict_accept_applies_new_value(import_run):
    await create_user("imp-admin@test.ru", "password-admin-1", ["administrator"])
    async with async_session_factory() as db:
        run = (await db.execute(select(ImportRun).where(ImportRun.id == import_run))).scalar_one()
        region, branch = await _get_branch(db, "RU-KGN")
        db.add(BranchLink(branch_id=branch.id, kind="website",
                          url="http://old-kurgan.ru", is_primary=True, source="manual"))
        branch.data_status = "confirmed"
        await db.commit()

        stats = {"new": 0, "unchanged": 0, "conflicts": 0, "errors": 0}
        entity = ParsedEntity(
            entity_type="branch_link",
            payload={"region_code": "RU-KGN", "url": "http://new-kurgan.ru", "kind": "website"},
        )
        await _process_entity(db, run, entity, "http://fpr-info.ru/saity.htm", stats)
        await db.commit()
        assert stats["conflicts"] == 1

    async with async_session_factory() as db:
        from app.models import User

        admin = (await db.execute(select(User).where(User.email == "imp-admin@test.ru"))).scalar_one()
        conflict = (
            await db.execute(
                select(ImportConflict).where(
                    ImportConflict.new_value == "http://new-kurgan.ru",
                    ImportConflict.status == "open",
                )
            )
        ).scalars().first()
        await resolve_conflict(db, conflict, "accept", None, admin.id)
        await db.commit()

    async with async_session_factory() as db:
        region, branch = await _get_branch(db, "RU-KGN")
        urls = [link.url for link in branch.links]
        assert "http://new-kurgan.ru" in urls
        assert "http://old-kurgan.ru" in urls  # старое не удалено


async def test_duplicate_link_is_unchanged(import_run):
    async with async_session_factory() as db:
        run = (await db.execute(select(ImportRun).where(ImportRun.id == import_run))).scalar_one()
        stats = {"new": 0, "unchanged": 0, "conflicts": 0, "errors": 0}
        entity = ParsedEntity(
            entity_type="branch_link",
            payload={"region_code": "RU-PNZ", "url": "http://penza-power.ru", "kind": "website"},
        )
        await _process_entity(db, run, entity, "http://fpr-info.ru/saity.htm", stats)
        await _process_entity(db, run, entity, "http://fpr-info.ru/saity.htm", stats)
        await db.commit()
        assert stats["new"] == 1
        assert stats["unchanged"] == 1
