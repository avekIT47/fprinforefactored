"""Публичный API документов."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import Document
from app.schemas.common import Paginated
from app.schemas.region import DocumentOut, document_to_schema

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("", response_model=Paginated[DocumentOut])
async def documents_list(
    category: str | None = None,
    q: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> Paginated[DocumentOut]:
    stmt = select(Document)
    if category:
        stmt = stmt.where(Document.category == category)
    if q:
        stmt = stmt.where(Document.title.ilike(f"%{q.strip()}%"))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(Document.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    return Paginated.build([document_to_schema(d) for d in rows], total, page, page_size)
