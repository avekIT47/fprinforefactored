"""Публичный API протоколов."""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import Protocol, Region
from app.schemas.common import Paginated
from app.schemas.region import ProtocolOut, protocol_to_schema

router = APIRouter(prefix="/protocols", tags=["protocols"])


class YearCount(BaseModel):
    year: int
    count: int


@router.get("/years", response_model=list[YearCount])
async def protocol_years(db: AsyncSession = Depends(get_db)) -> list[YearCount]:
    rows = await db.execute(
        select(Protocol.year, func.count()).group_by(Protocol.year).order_by(Protocol.year.desc())
    )
    return [YearCount(year=year, count=count) for year, count in rows]


@router.get("", response_model=Paginated[ProtocolOut])
async def protocols_list(
    year: int | None = None,
    region: str | None = None,
    discipline: str | None = None,
    q: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> Paginated[ProtocolOut]:
    stmt = select(Protocol)
    if year:
        stmt = stmt.where(Protocol.year == year)
    if discipline:
        stmt = stmt.where(Protocol.discipline == discipline)
    if region:
        region_row = (
            await db.execute(
                select(Region).where(or_(Region.slug == region.lower(), Region.code == region.upper()))
            )
        ).scalar_one_or_none()
        stmt = stmt.where(Protocol.region_id == (region_row.id if region_row else None))
    if q:
        stmt = stmt.where(Protocol.title.ilike(f"%{q.strip()}%"))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(Protocol.year.desc(), Protocol.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return Paginated.build([protocol_to_schema(p) for p in rows], total, page, page_size)
