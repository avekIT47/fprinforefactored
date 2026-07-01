"""Публичный API календаря соревнований."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import extract, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import Competition, Region
from app.schemas.common import Paginated
from app.schemas.region import CompetitionOut, competition_to_schema

router = APIRouter(prefix="/calendar", tags=["calendar"])


@router.get("", response_model=Paginated[CompetitionOut])
async def calendar_list(
    year: int | None = None,
    region: str | None = None,
    upcoming: bool = False,
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> Paginated[CompetitionOut]:
    stmt = select(Competition)
    if year:
        stmt = stmt.where(extract("year", Competition.starts_on) == year)
    if upcoming:
        stmt = stmt.where(Competition.starts_on >= datetime.now(UTC).date())
    if region:
        region_row = (
            await db.execute(
                select(Region).where(or_(Region.slug == region.lower(), Region.code == region.upper()))
            )
        ).scalar_one_or_none()
        stmt = stmt.where(Competition.region_id == (region_row.id if region_row else None))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(Competition.starts_on).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    return Paginated.build([competition_to_schema(c) for c in rows], total, page, page_size)
