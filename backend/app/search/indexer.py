"""Индексатор: собирает search_documents из боевых таблиц.

Каждая сущность превращается в документ {title, subtitle, url, search_text}.
search_text дополняется транслитерацией и алиасами, чтобы работали запросы
вида «moscow» или «мск».
"""

import uuid
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Competition,
    Document,
    FederationBranch,
    News,
    Protocol,
    Region,
    SearchDocument,
)
from app.search.normalize import normalize, translit_ru_to_en
from app.seed.regions_data import REGIONS

_REGION_ALIASES: dict[str, list[str]] = {r["code"]: r["aliases"] for r in REGIONS}


def _compose_text(*parts: str | None) -> str:
    chunks: list[str] = []
    for part in parts:
        if part:
            norm = normalize(part)
            if norm:
                chunks.append(norm)
    text = " ".join(chunks)
    translit = translit_ru_to_en(text)
    return f"{text} {translit}" if translit != text else text


async def _upsert(db: AsyncSession, doc: dict[str, Any]) -> None:
    stmt = pg_insert(SearchDocument).values(**doc)
    stmt = stmt.on_conflict_do_update(
        constraint="uq_search_entity",
        set_={
            "title": stmt.excluded.title,
            "title_norm": stmt.excluded.title_norm,
            "subtitle": stmt.excluded.subtitle,
            "url": stmt.excluded.url,
            "search_text": stmt.excluded.search_text,
        },
    )
    await db.execute(stmt)


def _doc(
    entity_type: str,
    entity_id: uuid.UUID,
    title: str,
    subtitle: str | None,
    url: str,
    search_text: str,
) -> dict[str, Any]:
    return {
        "id": uuid.uuid4(),
        "entity_type": entity_type,
        "entity_id": entity_id,
        "title": title[:500],
        "title_norm": normalize(title)[:500],
        "subtitle": (subtitle or "")[:500] or None,
        "url": url[:500],
        "search_text": search_text,
    }


async def reindex_region(db: AsyncSession, region_id: uuid.UUID) -> None:
    """Перезагружает регион со всем графом (branch + контакты/ссылки/люди)
    и переиндексирует. Использовать после изменений вместо db.refresh —
    ленивые загрузки в async-сессии недопустимы."""
    stmt = (
        select(Region)
        .where(Region.id == region_id)
        .execution_options(populate_existing=True)
    )
    region = (await db.execute(stmt)).scalar_one_or_none()
    if region is not None:
        await index_region(db, region)


async def index_region(db: AsyncSession, region: Region) -> None:
    aliases = " ".join(_REGION_ALIASES.get(region.code, []))
    branch: FederationBranch | None = region.branch
    branch_bits: list[str] = []
    if branch:
        branch_bits.append(branch.official_name)
        if branch.short_name:
            branch_bits.append(branch.short_name)
        for person in branch.people:
            branch_bits.append(person.full_name)
        for contact in branch.contacts:
            branch_bits.append(contact.value)
        for link in branch.links:
            branch_bits.append(link.url)
    text = _compose_text(region.name, region.federal_district, aliases, *branch_bits)
    await _upsert(
        db,
        _doc(
            "region",
            region.id,
            region.name,
            "Региональное отделение ФПР",
            f"/regions/{region.slug}",
            text,
        ),
    )
    if branch:
        await _upsert(
            db,
            _doc(
                "federation",
                branch.id,
                branch.official_name,
                region.name,
                f"/regions/{region.slug}",
                text,
            ),
        )
        for person in branch.people:
            await _upsert(
                db,
                _doc(
                    "person",
                    person.id,
                    person.full_name,
                    f"{person.role} — {region.name}",
                    f"/regions/{region.slug}",
                    _compose_text(person.full_name, person.role, region.name, aliases),
                ),
            )


async def index_protocol(db: AsyncSession, protocol: Protocol) -> None:
    # Регион берём через db.get (async-безопасно для свежесозданных объектов)
    region = await db.get(Region, protocol.region_id) if protocol.region_id else None
    region_name = region.name if region else None
    region_aliases = " ".join(_REGION_ALIASES.get(region.code, [])) if region else ""
    parsed_fragment = (protocol.parsed_text or "")[:20000]
    text = _compose_text(
        protocol.title,
        str(protocol.year),
        protocol.discipline,
        protocol.competition_type,
        region_name,
        region_aliases,
        "протокол",
        parsed_fragment,
    )
    subtitle_bits = [str(protocol.year), protocol.discipline, region_name]
    await _upsert(
        db,
        _doc(
            "protocol",
            protocol.id,
            protocol.title,
            " · ".join(b for b in subtitle_bits if b),
            f"/protocols/{protocol.year}",
            text,
        ),
    )


async def index_competition(db: AsyncSession, competition: Competition) -> None:
    region = await db.get(Region, competition.region_id) if competition.region_id else None
    region_name = region.name if region else None
    text = _compose_text(
        competition.title, competition.discipline, competition.level, competition.city,
        region_name, "соревнование календарь",
    )
    await _upsert(
        db,
        _doc(
            "competition",
            competition.id,
            competition.title,
            " · ".join(b for b in [competition.city, region_name] if b),
            "/calendar",
            text,
        ),
    )


async def index_document(db: AsyncSession, document: Document) -> None:
    text = _compose_text(
        document.title, document.category, document.description,
        (document.parsed_text or "")[:20000], "документ",
    )
    await _upsert(
        db,
        _doc("document", document.id, document.title, document.description, "/documents", text),
    )


async def index_news(db: AsyncSession, news: News) -> None:
    text = _compose_text(news.title, news.excerpt, (news.body or "")[:20000], "новость")
    await _upsert(db, _doc("news", news.id, news.title, news.excerpt, f"/news/{news.slug}", text))


async def remove_from_index(db: AsyncSession, entity_type: str, entity_id: uuid.UUID) -> None:
    await db.execute(
        delete(SearchDocument).where(
            SearchDocument.entity_type == entity_type, SearchDocument.entity_id == entity_id
        )
    )


async def reindex_all(db: AsyncSession) -> dict[str, int]:
    """Полная переиндексация всех сущностей."""
    counts = {"region": 0, "protocol": 0, "competition": 0, "document": 0, "news": 0}
    for region in (await db.execute(select(Region))).scalars():
        await index_region(db, region)
        counts["region"] += 1
    for protocol in (await db.execute(select(Protocol))).scalars():
        await index_protocol(db, protocol)
        counts["protocol"] += 1
    for competition in (await db.execute(select(Competition))).scalars():
        await index_competition(db, competition)
        counts["competition"] += 1
    for document in (await db.execute(select(Document))).scalars():
        await index_document(db, document)
        counts["document"] += 1
    for news in (await db.execute(select(News))).scalars():
        await index_news(db, news)
        counts["news"] += 1
    return counts
