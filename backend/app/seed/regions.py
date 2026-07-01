"""Сид справочника регионов: 89 субъектов + отделения-заготовки.

Идемпотентен: повторный запуск обновляет справочные поля, не трогая данные.
Запуск: python -m app.seed.regions
"""

import asyncio

from sqlalchemy import select

from app.core.logging import configure_logging, get_logger
from app.db.session import async_session_factory
from app.models import FederationBranch, Region, Role
from app.search.indexer import index_region
from app.seed.regions_data import REGIONS

logger = get_logger(__name__)

ROLE_NAMES = ["administrator", "region_editor", "moderator"]


async def seed_regions() -> None:
    async with async_session_factory() as db:
        # Роли
        existing_roles = {r.name for r in (await db.execute(select(Role))).scalars()}
        for name in ROLE_NAMES:
            if name not in existing_roles:
                db.add(Role(name=name))

        existing = {r.code: r for r in (await db.execute(select(Region))).scalars()}
        branch_region_ids = {
            b.region_id for b in (await db.execute(select(FederationBranch))).scalars()
        }
        created = 0
        for data in REGIONS:
            region = existing.get(data["code"])
            if region is None:
                region = Region(
                    code=data["code"], slug=data["slug"], name=data["name"],
                    type=data["type"], federal_district=data["district"],
                    map_path_id=data["map"], has_data=False, data_status="missing",
                )
                db.add(region)
                await db.flush()
                created += 1
            else:
                region.slug = data["slug"]
                region.name = data["name"]
                region.type = data["type"]
                region.federal_district = data["district"]
                region.map_path_id = data["map"]

            if region.id not in branch_region_ids:
                db.add(
                    FederationBranch(
                        region_id=region.id,
                        slug=data["slug"],
                        official_name=f"Региональное отделение ФПР — {data['name']}",
                        short_name="Отделение ФПР",
                        status="unknown",
                        data_status="missing",
                    )
                )

        await db.flush()
        # Переиндексация полного графа (branch + контакты) одним запросом
        regions = (
            await db.execute(select(Region).execution_options(populate_existing=True))
        ).scalars().all()
        for region in regions:
            await index_region(db, region)

        await db.commit()
        logger.info("regions_seeded", total=len(REGIONS), created=created)


if __name__ == "__main__":
    configure_logging()
    asyncio.run(seed_regions())
