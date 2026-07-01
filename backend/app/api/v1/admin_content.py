"""Админ-API контента: протоколы, календарь, документы (+файлы и переиндексация)."""

import re
import uuid
from datetime import date, datetime

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import assert_region_access, require_moderator, require_staff
from app.db.session import get_db
from app.models import Competition, Document, News, Protocol, Region, User
from app.schemas.common import Paginated
from app.schemas.region import (
    CompetitionOut,
    DocumentOut,
    ProtocolOut,
    competition_to_schema,
    document_to_schema,
    protocol_to_schema,
)
from app.search.indexer import (
    index_competition,
    index_document,
    index_news,
    index_protocol,
    remove_from_index,
)
from app.search.normalize import translit_ru_to_en
from app.services.audit import write_audit
from app.services.files import store_file
from app.storage.extract_text import extract_text
from app.storage.minio_client import download_bytes
from app.storage.validation import DOCUMENT_TYPES, document_limits, read_validated

router = APIRouter(prefix="/admin", tags=["admin-content"])


async def _reload(db: AsyncSession, model, obj_id):
    """Перечитывает объект с eager-связями (region/file) для сериализации —
    у свежесозданных объектов связи не загружены, а lazy load в async запрещён."""
    stmt = select(model).where(model.id == obj_id).execution_options(populate_existing=True)
    return (await db.execute(stmt)).scalar_one()


async def _resolve_region(
    db: AsyncSession, user: User, region_code: str | None
) -> Region | None:
    """region_editor может создавать контент только для своих регионов."""
    if not region_code:
        if "administrator" not in user.role_names and "moderator" not in user.role_names:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN, detail="Укажите регион из назначенных вам"
            )
        return None
    region = (
        await db.execute(select(Region).where(Region.code == region_code.upper()))
    ).scalar_one_or_none()
    if region is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Регион не найден")
    await assert_region_access(db, user, region.id)
    return region


# ===== Протоколы =====


class ProtocolIn(BaseModel):
    title: str
    year: int
    discipline: str | None = None
    competition_type: str | None = None
    region_code: str | None = None
    external_url: str | None = None


@router.get("/protocols", response_model=Paginated[ProtocolOut])
async def admin_protocols(
    year: int | None = None,
    q: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> Paginated[ProtocolOut]:
    stmt = select(Protocol)
    if year:
        stmt = stmt.where(Protocol.year == year)
    if q:
        stmt = stmt.where(Protocol.title.ilike(f"%{q.strip()}%"))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(Protocol.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    return Paginated.build([protocol_to_schema(p) for p in rows], total, page, page_size)


@router.post("/protocols", response_model=ProtocolOut, status_code=201)
async def create_protocol(
    body: ProtocolIn,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> ProtocolOut:
    region = await _resolve_region(db, user, body.region_code)
    protocol = Protocol(
        title=body.title.strip(),
        year=body.year,
        discipline=body.discipline,
        competition_type=body.competition_type,
        region_id=region.id if region else None,
        external_url=body.external_url,
        text_index_status="pending" if not body.external_url else "skipped",
    )
    db.add(protocol)
    await write_audit(
        db, user=user, action="protocol.create", entity_type="protocol",
        payload={"title": body.title, "year": body.year},
    )
    await db.flush()
    await index_protocol(db, protocol)
    await db.commit()
    return protocol_to_schema(await _reload(db, Protocol, protocol.id))


@router.post("/protocols/{protocol_id}/file")
async def upload_protocol_file(
    protocol_id: uuid.UUID,
    file: UploadFile = File(...),
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> dict:
    protocol = await db.get(Protocol, protocol_id)
    if protocol is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Протокол не найден")
    if protocol.region_id:
        await assert_region_access(db, user, protocol.region_id)
    data, content_type, filename = await read_validated(
        file, allowed=DOCUMENT_TYPES, max_mb=document_limits()
    )
    stored = await store_file(db, data=data, content_type=content_type, filename=filename, kind="protocol")
    protocol.file_id = stored.id

    text = extract_text(data, content_type, filename)
    if text:
        protocol.parsed_text = text
        protocol.text_index_status = "indexed"
    else:
        protocol.text_index_status = "failed"

    await write_audit(
        db, user=user, action="protocol.file.upload", entity_type="protocol",
        entity_id=str(protocol.id), payload={"file": filename},
    )
    await db.flush()
    await index_protocol(db, protocol)
    await db.commit()
    return {"id": str(stored.id), "url": stored.public_url, "text_index_status": protocol.text_index_status}


@router.post("/protocols/{protocol_id}/reindex", status_code=204)
async def reindex_protocol(
    protocol_id: uuid.UUID,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> None:
    protocol = await db.get(Protocol, protocol_id)
    if protocol is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Протокол не найден")
    if protocol.file is not None:
        try:
            data = await download_bytes(protocol.file.key)
            text = extract_text(data, protocol.file.content_type, protocol.file.filename)
            protocol.parsed_text = text
            protocol.text_index_status = "indexed" if text else "failed"
        except HTTPException:
            protocol.text_index_status = "failed"
    await index_protocol(db, protocol)
    await write_audit(
        db, user=user, action="protocol.reindex", entity_type="protocol", entity_id=str(protocol.id),
    )
    await db.commit()


@router.delete("/protocols/{protocol_id}", status_code=204)
async def delete_protocol(
    protocol_id: uuid.UUID,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> None:
    protocol = await db.get(Protocol, protocol_id)
    if protocol is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Протокол не найден")
    if protocol.region_id:
        await assert_region_access(db, user, protocol.region_id)
    elif "administrator" not in user.role_names:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, detail="Только администратор удаляет общероссийские протоколы"
        )
    await remove_from_index(db, "protocol", protocol.id)
    await write_audit(
        db, user=user, action="protocol.delete", entity_type="protocol",
        entity_id=str(protocol.id), payload={"title": protocol.title},
    )
    await db.delete(protocol)
    await db.commit()


# ===== Календарь =====


class CompetitionIn(BaseModel):
    title: str
    starts_on: date
    ends_on: date | None = None
    city: str | None = None
    region_code: str | None = None
    discipline: str | None = None
    level: str | None = None


@router.get("/calendar", response_model=Paginated[CompetitionOut])
async def admin_calendar(
    year: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> Paginated[CompetitionOut]:
    stmt = select(Competition)
    if year:
        stmt = stmt.where(func.extract("year", Competition.starts_on) == year)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(Competition.starts_on.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    return Paginated.build([competition_to_schema(c) for c in rows], total, page, page_size)


@router.post("/calendar", response_model=CompetitionOut, status_code=201)
async def create_competition(
    body: CompetitionIn,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> CompetitionOut:
    region = await _resolve_region(db, user, body.region_code)
    competition = Competition(
        title=body.title.strip(),
        starts_on=body.starts_on,
        ends_on=body.ends_on,
        city=body.city,
        region_id=region.id if region else None,
        discipline=body.discipline,
        level=body.level,
    )
    db.add(competition)
    await write_audit(
        db, user=user, action="competition.create", entity_type="competition",
        payload={"title": body.title},
    )
    await db.flush()
    await index_competition(db, competition)
    await db.commit()
    return competition_to_schema(await _reload(db, Competition, competition.id))


@router.delete("/calendar/{competition_id}", status_code=204)
async def delete_competition(
    competition_id: uuid.UUID,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> None:
    competition = await db.get(Competition, competition_id)
    if competition is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Соревнование не найдено")
    if competition.region_id:
        await assert_region_access(db, user, competition.region_id)
    elif "administrator" not in user.role_names:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Недостаточно прав")
    await remove_from_index(db, "competition", competition.id)
    await write_audit(
        db, user=user, action="competition.delete", entity_type="competition",
        entity_id=str(competition.id), payload={"title": competition.title},
    )
    await db.delete(competition)
    await db.commit()


# ===== Документы =====


class DocumentIn(BaseModel):
    title: str
    category: str = "other"
    description: str | None = None
    region_code: str | None = None
    external_url: str | None = None
    published_on: date | None = None


@router.get("/documents", response_model=Paginated[DocumentOut])
async def admin_documents(
    category: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> Paginated[DocumentOut]:
    stmt = select(Document)
    if category:
        stmt = stmt.where(Document.category == category)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(Document.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    return Paginated.build([document_to_schema(d) for d in rows], total, page, page_size)


@router.post("/documents", response_model=DocumentOut, status_code=201)
async def create_document(
    body: DocumentIn,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> DocumentOut:
    region = await _resolve_region(db, user, body.region_code)
    document = Document(
        title=body.title.strip(),
        category=body.category,
        description=body.description,
        region_id=region.id if region else None,
        external_url=body.external_url,
        published_on=body.published_on,
    )
    db.add(document)
    await write_audit(
        db, user=user, action="document.create", entity_type="document",
        payload={"title": body.title, "category": body.category},
    )
    await db.flush()
    await index_document(db, document)
    await db.commit()
    return document_to_schema(await _reload(db, Document, document.id))


@router.post("/documents/{document_id}/file")
async def upload_document_file(
    document_id: uuid.UUID,
    file: UploadFile = File(...),
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> dict:
    document = await db.get(Document, document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Документ не найден")
    if document.region_id:
        await assert_region_access(db, user, document.region_id)
    data, content_type, filename = await read_validated(
        file, allowed=DOCUMENT_TYPES, max_mb=document_limits()
    )
    stored = await store_file(db, data=data, content_type=content_type, filename=filename, kind="document")
    document.file_id = stored.id
    text = extract_text(data, content_type, filename)
    if text:
        document.parsed_text = text
        document.text_index_status = "indexed"
    else:
        document.text_index_status = "failed"
    await write_audit(
        db, user=user, action="document.file.upload", entity_type="document",
        entity_id=str(document.id), payload={"file": filename},
    )
    await db.flush()
    await index_document(db, document)
    await db.commit()
    return {"id": str(stored.id), "url": stored.public_url, "text_index_status": document.text_index_status}


@router.delete("/documents/{document_id}", status_code=204)
async def delete_document(
    document_id: uuid.UUID,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> None:
    document = await db.get(Document, document_id)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Документ не найден")
    if document.region_id:
        await assert_region_access(db, user, document.region_id)
    elif "administrator" not in user.role_names:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Недостаточно прав")
    await remove_from_index(db, "document", document.id)
    await write_audit(
        db, user=user, action="document.delete", entity_type="document",
        entity_id=str(document.id), payload={"title": document.title},
    )
    await db.delete(document)
    await db.commit()


# ===== Новости =====
# Новости — общероссийский контент (без привязки к региону), поэтому управляют
# ими администратор и модератор (require_moderator), а не региональные редакторы.

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def _slugify(text: str) -> str:
    base = _SLUG_RE.sub("-", translit_ru_to_en(text.lower())).strip("-")
    return base[:180] or "news"


async def _unique_news_slug(
    db: AsyncSession, desired: str, exclude_id: uuid.UUID | None = None
) -> str:
    base = _slugify(desired)
    slug, suffix = base, 2
    while True:
        stmt = select(News.id).where(News.slug == slug)
        if exclude_id is not None:
            stmt = stmt.where(News.id != exclude_id)
        if (await db.execute(stmt)).scalar_one_or_none() is None:
            return slug
        slug = f"{base}-{suffix}"
        suffix += 1


class NewsIn(BaseModel):
    title: str
    slug: str | None = None
    excerpt: str | None = None
    body: str | None = None
    published_at: datetime | None = None
    is_published: bool = True


class NewsUpdate(BaseModel):
    title: str | None = None
    slug: str | None = None
    excerpt: str | None = None
    body: str | None = None
    published_at: datetime | None = None
    is_published: bool | None = None


class NewsAdminOut(BaseModel):
    id: str
    slug: str
    title: str
    excerpt: str | None
    body: str | None
    published_at: datetime
    is_published: bool
    created_at: datetime


def _news_admin_schema(n: News) -> NewsAdminOut:
    return NewsAdminOut(
        id=str(n.id), slug=n.slug, title=n.title, excerpt=n.excerpt, body=n.body,
        published_at=n.published_at, is_published=n.is_published, created_at=n.created_at,
    )


@router.get("/news", response_model=Paginated[NewsAdminOut])
async def admin_news(
    q: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    user: User = Depends(require_moderator),
    db: AsyncSession = Depends(get_db),
) -> Paginated[NewsAdminOut]:
    stmt = select(News)
    if q:
        stmt = stmt.where(News.title.ilike(f"%{q.strip()}%"))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(News.published_at.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    return Paginated.build([_news_admin_schema(n) for n in rows], total, page, page_size)


@router.post("/news", response_model=NewsAdminOut, status_code=201)
async def create_news(
    body: NewsIn,
    user: User = Depends(require_moderator),
    db: AsyncSession = Depends(get_db),
) -> NewsAdminOut:
    title = body.title.strip()
    if not title:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Заголовок не может быть пустым")
    slug = await _unique_news_slug(db, body.slug or title)
    news = News(
        slug=slug,
        title=title,
        excerpt=body.excerpt,
        body=body.body,
        is_published=body.is_published,
    )
    if body.published_at is not None:
        news.published_at = body.published_at
    db.add(news)
    await write_audit(
        db, user=user, action="news.create", entity_type="news",
        payload={"title": title, "slug": slug},
    )
    await db.flush()
    await index_news(db, news)
    await db.commit()
    return _news_admin_schema(await _reload(db, News, news.id))


@router.patch("/news/{news_id}", response_model=NewsAdminOut)
async def update_news(
    news_id: uuid.UUID,
    body: NewsUpdate,
    user: User = Depends(require_moderator),
    db: AsyncSession = Depends(get_db),
) -> NewsAdminOut:
    news = await db.get(News, news_id)
    if news is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Новость не найдена")
    if body.title is not None:
        title = body.title.strip()
        if not title:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Заголовок не может быть пустым")
        news.title = title
    if body.slug is not None:
        news.slug = await _unique_news_slug(db, body.slug, exclude_id=news.id)
    if body.excerpt is not None:
        news.excerpt = body.excerpt
    if body.body is not None:
        news.body = body.body
    if body.published_at is not None:
        news.published_at = body.published_at
    if body.is_published is not None:
        news.is_published = body.is_published
    await write_audit(
        db, user=user, action="news.update", entity_type="news", entity_id=str(news.id),
        payload=body.model_dump(exclude_none=True, exclude={"body"}),
    )
    await db.flush()
    await index_news(db, news)
    await db.commit()
    return _news_admin_schema(await _reload(db, News, news.id))


@router.delete("/news/{news_id}", status_code=204)
async def delete_news(
    news_id: uuid.UUID,
    user: User = Depends(require_moderator),
    db: AsyncSession = Depends(get_db),
) -> None:
    news = await db.get(News, news_id)
    if news is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Новость не найдена")
    await remove_from_index(db, "news", news.id)
    await write_audit(
        db, user=user, action="news.delete", entity_type="news",
        entity_id=str(news.id), payload={"title": news.title},
    )
    await db.delete(news)
    await db.commit()
