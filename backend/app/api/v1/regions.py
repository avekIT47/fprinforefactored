"""Публичный API регионов: карта, список, детальная страница."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import Competition, Document, Protocol, Region
from app.schemas.common import Paginated
from app.schemas.region import (
    Neighbour,
    RegionDetail,
    RegionListItem,
    RegionMapItem,
    branch_to_schema,
    competition_to_schema,
    document_to_schema,
    protocol_to_schema,
    region_to_list_item,
)

router = APIRouter(prefix="/regions", tags=["regions"])


@router.get("/map", response_model=list[RegionMapItem])
async def regions_map(db: AsyncSession = Depends(get_db)) -> list[RegionMapItem]:
    regions = (await db.execute(select(Region).order_by(Region.name))).scalars().all()
    return [
        RegionMapItem(
            code=r.code, slug=r.slug, name=r.name, federal_district=r.federal_district,
            has_data=r.has_data, data_status=r.data_status, map_path_id=r.map_path_id,
        )
        for r in regions
    ]


@router.get("", response_model=Paginated[RegionListItem])
async def regions_list(
    district: str | None = None,
    q: str | None = None,
    has_data: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> Paginated[RegionListItem]:
    stmt = select(Region)
    if district:
        stmt = stmt.where(Region.federal_district == district)
    if q:
        stmt = stmt.where(Region.name.ilike(f"%{q.strip()}%"))
    if has_data is not None:
        stmt = stmt.where(Region.has_data == has_data)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.order_by(Region.name).offset((page - 1) * page_size).limit(page_size))
    ).scalars().all()
    return Paginated.build([region_to_list_item(r) for r in rows], total, page, page_size)


@router.get("/{code_or_slug}", response_model=RegionDetail)
async def region_detail(code_or_slug: str, db: AsyncSession = Depends(get_db)) -> RegionDetail:
    stmt = select(Region).where(
        or_(Region.code == code_or_slug.upper(), Region.slug == code_or_slug.lower())
    )
    region = (await db.execute(stmt)).scalar_one_or_none()
    if region is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Регион не найден")

    today = datetime.now(UTC).date()
    competitions = (
        await db.execute(
            select(Competition)
            .where(Competition.region_id == region.id, Competition.starts_on >= today)
            .order_by(Competition.starts_on)
            .limit(10)
        )
    ).scalars().all()
    protocols = (
        await db.execute(
            select(Protocol)
            .where(Protocol.region_id == region.id)
            .order_by(Protocol.year.desc(), Protocol.created_at.desc())
            .limit(10)
        )
    ).scalars().all()
    documents = (
        await db.execute(
            select(Document)
            .where(Document.region_id == region.id)
            .order_by(Document.created_at.desc())
            .limit(10)
        )
    ).scalars().all()
    neighbours = (
        await db.execute(
            select(Region)
            .where(Region.federal_district == region.federal_district, Region.id != region.id)
            .order_by(Region.name)
        )
    ).scalars().all()

    return RegionDetail(
        id=str(region.id),
        code=region.code,
        slug=region.slug,
        name=region.name,
        type=region.type,
        federal_district=region.federal_district,
        has_data=region.has_data,
        data_status=region.data_status,
        updated_at=region.updated_at,
        branch=branch_to_schema(region.branch) if region.branch else None,
        upcoming_competitions=[competition_to_schema(c) for c in competitions],
        latest_protocols=[protocol_to_schema(p) for p in protocols],
        documents=[document_to_schema(d) for d in documents],
        district_neighbours=[Neighbour(slug=n.slug, name=n.name) for n in neighbours],
    )
