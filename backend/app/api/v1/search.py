"""API поиска по сайту."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import rate_limit
from app.db.session import get_db
from app.search.service import search as search_service
from app.search.service import suggest as suggest_service

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", dependencies=[Depends(rate_limit("search", 30, 60))])
async def search(
    q: str = Query(..., min_length=1, max_length=200),
    type: str = Query("all"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await search_service(db, q, entity_type=type, page=page, page_size=page_size)


@router.get("/suggest", dependencies=[Depends(rate_limit("search", 60, 60))])
async def suggest(
    q: str = Query(..., min_length=1, max_length=100),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return {"suggestions": await suggest_service(db, q)}
