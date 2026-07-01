"""Публичный API региональных федераций (отделений)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import FederationBranch, Region
from app.schemas.common import Paginated
from app.schemas.region import BranchOut, branch_to_schema

router = APIRouter(prefix="/federations", tags=["federations"])


class FederationListItem(BaseModel):
    id: str
    slug: str
    official_name: str
    short_name: str | None
    region_name: str
    region_slug: str
    federal_district: str
    data_status: str
    logo_thumb_url: str | None
    website: str | None


class FederationDetail(BranchOut):
    region_name: str
    region_slug: str


@router.get("", response_model=Paginated[FederationListItem])
async def federations_list(
    district: str | None = None,
    q: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> Paginated[FederationListItem]:
    stmt = select(FederationBranch).join(Region, FederationBranch.region_id == Region.id)
    if district:
        stmt = stmt.where(Region.federal_district == district)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(FederationBranch.official_name.ilike(like), Region.name.ilike(like)))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.order_by(Region.name).offset((page - 1) * page_size).limit(page_size))
    ).scalars().all()

    items = []
    for branch in rows:
        website = next(
            (link.url for link in branch.links if link.kind == "website" and link.is_primary),
            next((link.url for link in branch.links if link.kind == "website"), None),
        )
        logo = branch.logo_file
        items.append(
            FederationListItem(
                id=str(branch.id),
                slug=branch.slug,
                official_name=branch.official_name,
                short_name=branch.short_name,
                region_name=branch.region.name,
                region_slug=branch.region.slug,
                federal_district=branch.region.federal_district,
                data_status=branch.data_status,
                logo_thumb_url=(logo.thumb_public_url or logo.public_url) if logo else None,
                website=website,
            )
        )
    return Paginated.build(items, total, page, page_size)


@router.get("/{slug}", response_model=FederationDetail)
async def federation_detail(slug: str, db: AsyncSession = Depends(get_db)) -> FederationDetail:
    branch = (
        await db.execute(select(FederationBranch).where(FederationBranch.slug == slug.lower()))
    ).scalar_one_or_none()
    if branch is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Отделение не найдено")
    base = branch_to_schema(branch)
    return FederationDetail(
        **base.model_dump(),
        region_name=branch.region.name,
        region_slug=branch.region.slug,
    )
