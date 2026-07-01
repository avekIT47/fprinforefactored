"""Публичный API новостей и блока «последние обновления»."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import Competition, News, Protocol
from app.schemas.common import Paginated

router = APIRouter(tags=["news"])


class NewsOut(BaseModel):
    id: str
    slug: str
    title: str
    excerpt: str | None
    body: str | None
    published_at: datetime


class UpdateItem(BaseModel):
    kind: str
    title: str
    url: str
    date: datetime


def _news_to_schema(n: News, with_body: bool = False) -> NewsOut:
    return NewsOut(
        id=str(n.id), slug=n.slug, title=n.title, excerpt=n.excerpt,
        body=n.body if with_body else None, published_at=n.published_at,
    )


@router.get("/news", response_model=Paginated[NewsOut])
async def news_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(15, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
) -> Paginated[NewsOut]:
    stmt = select(News).where(News.is_published.is_(True))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(News.published_at.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    return Paginated.build([_news_to_schema(n) for n in rows], total, page, page_size)


@router.get("/news/{slug}", response_model=NewsOut)
async def news_detail(slug: str, db: AsyncSession = Depends(get_db)) -> NewsOut:
    news = (
        await db.execute(select(News).where(News.slug == slug, News.is_published.is_(True)))
    ).scalar_one_or_none()
    if news is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Новость не найдена")
    return _news_to_schema(news, with_body=True)


@router.get("/updates/latest", response_model=list[UpdateItem])
async def latest_updates(db: AsyncSession = Depends(get_db)) -> list[UpdateItem]:
    updates: list[UpdateItem] = []
    protocols = (
        await db.execute(select(Protocol).order_by(Protocol.created_at.desc()).limit(5))
    ).scalars().all()
    updates += [
        UpdateItem(kind="protocol", title=p.title, url=f"/protocols/{p.year}", date=p.created_at)
        for p in protocols
    ]
    competitions = (
        await db.execute(select(Competition).order_by(Competition.created_at.desc()).limit(5))
    ).scalars().all()
    updates += [
        UpdateItem(kind="competition", title=c.title, url="/calendar", date=c.created_at)
        for c in competitions
    ]
    news = (
        await db.execute(
            select(News).where(News.is_published.is_(True)).order_by(News.published_at.desc()).limit(5)
        )
    ).scalars().all()
    updates += [
        UpdateItem(kind="news", title=n.title, url=f"/news/{n.slug}", date=n.published_at)
        for n in news
    ]
    updates.sort(key=lambda u: u.date, reverse=True)
    return updates[:10]
