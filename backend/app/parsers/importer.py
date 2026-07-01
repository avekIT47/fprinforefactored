"""Импорт данных: парсинг -> staging (import_items) -> конфликты -> применение.

Ключевые гарантии:
  - сырые HTML-снимки сохраняются в S3 и регистрируются в import_sources;
  - данные со статусом confirmed НИКОГДА не перезаписываются автоматически —
    расхождение создаёт import_conflict, решает администратор;
  - новые данные (у которых нет текущего значения) применяются сразу
    со статусом needs_review.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.models import (
    BranchContact,
    BranchLink,
    BranchPerson,
    Competition,
    FederationBranch,
    ImportConflict,
    ImportItem,
    ImportRun,
    ImportSource,
    Protocol,
    Region,
)
from app.parsers.fetcher import PoliteFetcher
from app.parsers.fpr_info import (
    ParsedEntity,
    discover_archive_links,
    parse_calendar,
    parse_federations,
    parse_protocols,
    parse_sites,
)
from app.search.indexer import index_competition, index_protocol, reindex_region
from app.services.files import store_file

logger = get_logger(__name__)

PAGES: dict[str, list[tuple[str, str]]] = {
    "fpr_info_federations": [("federations", "/federac.htm")],
    "fpr_info_sites": [("sites", "/saity.htm")],
    "fpr_info_calendar": [("calendar", "/kalendar.htm")],
    "fpr_info_protocols": [("protocols", "/protokol.htm")],
    "fpr_info_full": [
        ("main", "/"),
        ("federations", "/federac.htm"),
        ("sites", "/saity.htm"),
        ("calendar", "/kalendar.htm"),
        ("protocols", "/protokol.htm"),
    ],
}

_PARSERS = {
    "federations": parse_federations,
    "sites": parse_sites,
    "calendar": parse_calendar,
    "protocols": parse_protocols,
    "main": lambda html, url: [],
}


async def run_import(db: AsyncSession, run_id: uuid.UUID) -> None:
    """Выполняет импорт для созданного ImportRun (вызывается из фоновой задачи)."""
    run = await db.get(ImportRun, run_id)
    if run is None:
        return
    run.status = "running"
    await db.commit()

    stats = {"new": 0, "unchanged": 0, "conflicts": 0, "errors": 0}
    fetcher = PoliteFetcher()
    try:
        pages = list(PAGES.get(run.source, []))
        seen_urls: set[str] = set()
        entities: list[tuple[ParsedEntity, str]] = []

        while pages:
            kind, path = pages.pop(0)
            url = path if path.startswith("http") else settings.importer_base_url + path
            if url in seen_urls:
                continue
            seen_urls.add(url)
            try:
                html, encoding, status_code = await fetcher.fetch(url)
            except RuntimeError as exc:
                stats["errors"] += 1
                db.add(
                    ImportItem(
                        run_id=run.id, entity_type="page", status="error",
                        payload={"url": url, "error": str(exc)}, source_url=url,
                    )
                )
                continue

            # Снапшот сырого HTML
            snapshot = await _try_store_snapshot(db, html, url)
            db.add(
                ImportSource(
                    name=kind, url=url, run_id=run.id, encoding=encoding,
                    status_code=status_code,
                    snapshot_file_id=snapshot.id if snapshot else None,
                )
            )

            parser = _PARSERS.get(kind)
            if parser:
                for entity in parser(html, url):
                    entities.append((entity, url))

            # На странице протоколов ищем архивы для обхода
            if kind == "protocols":
                for archive_url in discover_archive_links(html, url):
                    if archive_url not in seen_urls and len(seen_urls) < 25:
                        pages.append(("protocols", archive_url))

        for entity, url in entities:
            try:
                await _process_entity(db, run, entity, url, stats)
            except Exception as exc:  # noqa: BLE001
                stats["errors"] += 1
                logger.warning("import_entity_failed", error=str(exc), entity=entity.entity_type)

        run.status = "finished"
    except Exception as exc:  # noqa: BLE001
        run.status = "failed"
        run.error = str(exc)[:2000]
        logger.error("import_run_failed", run_id=str(run_id), error=str(exc))
    finally:
        run.stats = stats
        run.finished_at = datetime.now(UTC)
        await db.commit()
        await fetcher.close()


async def _try_store_snapshot(db: AsyncSession, html: str, url: str):
    try:
        return await store_file(
            db,
            data=html.encode("utf-8"),
            content_type="text/html; charset=utf-8",
            filename=url.rsplit("/", 1)[-1] or "index.htm",
            kind="snapshot",
        )
    except Exception as exc:  # noqa: BLE001 — снапшот не должен ронять импорт
        logger.warning("snapshot_store_failed", url=url, error=str(exc))
        return None


async def _get_branch(db: AsyncSession, region_code: str) -> tuple[Region, FederationBranch] | None:
    # populate_existing: коллекции branch.* перечитываются из БД, а не из identity map —
    # импорт долгоживущий, данные могли измениться в этой же сессии
    result = await db.execute(
        select(Region)
        .where(Region.code == region_code)
        .execution_options(populate_existing=True)
    )
    region = result.scalar_one_or_none()
    if region is None or region.branch is None:
        return None
    return region, region.branch


def _conflict(
    run: ImportRun, item: ImportItem, *, entity_type: str, entity_id: uuid.UUID | None,
    label: str, fieldname: str, current: str | None, new: str | None, url: str,
    payload: dict[str, Any] | None = None,
) -> ImportConflict:
    return ImportConflict(
        run_id=run.id, item_id=item.id, entity_type=entity_type, entity_id=entity_id,
        entity_label=label, field=fieldname, current_value=current, new_value=new,
        source_url=url, payload=payload or {},
    )


async def _process_entity(
    db: AsyncSession, run: ImportRun, entity: ParsedEntity, url: str, stats: dict[str, int]
) -> None:
    item = ImportItem(
        run_id=run.id, entity_type=entity.entity_type, payload=entity.payload,
        raw_fragment=entity.raw_fragment or None, source_url=url,
    )
    db.add(item)
    await db.flush()

    handler = {
        "branch_info": _apply_branch_info,
        "branch_link": _apply_branch_link,
        "competition": _apply_competition,
        "protocol_link": _apply_protocol_link,
    }.get(entity.entity_type)

    if handler is None:
        item.status = "error"
        stats["errors"] += 1
        return
    await handler(db, run, item, entity.payload, url, stats)


async def _apply_branch_info(
    db: AsyncSession, run: ImportRun, item: ImportItem, payload: dict, url: str, stats: dict
) -> None:
    pair = await _get_branch(db, payload["region_code"])
    if pair is None:
        item.status = "error"
        stats["errors"] += 1
        return
    region, branch = pair
    changed = False

    person_name = payload.get("person")
    if person_name:
        existing_people = {p.full_name for p in branch.people}
        if person_name not in existing_people:
            if branch.data_status == "confirmed" and branch.people:
                stats["conflicts"] += 1
                current_person = branch.people[0]
                db.add(_conflict(
                    run, item, entity_type="branch_person", entity_id=branch.id,
                    label=region.name, fieldname="person",
                    current=current_person.full_name, new=person_name, url=url,
                    payload={"branch_id": str(branch.id)},
                ))
            else:
                db.add(BranchPerson(
                    branch_id=branch.id, full_name=person_name, role="Руководитель", source="import",
                ))
                changed = True

    existing_contacts = {(c.kind, c.value.lower()) for c in branch.contacts}
    for email in payload.get("emails", []):
        if ("email", email.lower()) not in existing_contacts:
            db.add(BranchContact(branch_id=branch.id, kind="email", value=email, source="import"))
            changed = True
    for phone in payload.get("phones", []):
        if ("phone", phone.lower()) not in existing_contacts:
            db.add(BranchContact(branch_id=branch.id, kind="phone", value=phone, source="import"))
            changed = True

    if changed:
        item.status = "applied"
        stats["new"] += 1
        if branch.data_status == "missing":
            branch.data_status = "needs_review"
            region.data_status = "needs_review"
            region.has_data = True
        branch.source_url = url
        await db.flush()
        await reindex_region(db, region.id)
    elif item.status == "new":
        item.status = "unchanged"
        stats["unchanged"] += 1


async def _apply_branch_link(
    db: AsyncSession, run: ImportRun, item: ImportItem, payload: dict, url: str, stats: dict
) -> None:
    pair = await _get_branch(db, payload["region_code"])
    if pair is None:
        item.status = "error"
        stats["errors"] += 1
        return
    region, branch = pair
    new_url: str = payload["url"]
    existing = {link.url.rstrip("/").lower() for link in branch.links}
    if new_url.rstrip("/").lower() in existing:
        item.status = "unchanged"
        stats["unchanged"] += 1
        return
    same_kind_primary = [
        link for link in branch.links if link.kind == payload["kind"] and link.is_primary
    ]
    if branch.data_status == "confirmed" and same_kind_primary:
        stats["conflicts"] += 1
        db.add(_conflict(
            run, item, entity_type="branch_link", entity_id=branch.id, label=region.name,
            fieldname=f"link:{payload['kind']}", current=same_kind_primary[0].url,
            new=new_url, url=url, payload={"branch_id": str(branch.id), "kind": payload["kind"]},
        ))
        return
    db.add(BranchLink(
        branch_id=branch.id, kind=payload["kind"], url=new_url,
        is_primary=not same_kind_primary and payload["kind"] == "website", source="import",
    ))
    if branch.data_status == "missing":
        branch.data_status = "needs_review"
        region.data_status = "needs_review"
        region.has_data = True
    item.status = "applied"
    stats["new"] += 1
    await db.flush()
    await reindex_region(db, region.id)


async def _apply_competition(
    db: AsyncSession, run: ImportRun, item: ImportItem, payload: dict, url: str, stats: dict
) -> None:
    title = payload["title"]
    result = await db.execute(
        select(Competition).where(
            Competition.title == title, Competition.starts_on == payload["starts_on"]
        )
    )
    if result.scalar_one_or_none() is not None:
        item.status = "unchanged"
        stats["unchanged"] += 1
        return
    region_id = None
    if payload.get("region_code"):
        region_result = await db.execute(
            select(Region).where(Region.code == payload["region_code"])
        )
        region = region_result.scalar_one_or_none()
        region_id = region.id if region else None
    competition = Competition(
        title=title, starts_on=datetime.strptime(payload["starts_on"], "%Y-%m-%d").date(),
        region_id=region_id, source_url=url, data_status="needs_review",
    )
    db.add(competition)
    await db.flush()
    await index_competition(db, competition)
    item.status = "applied"
    stats["new"] += 1


async def _apply_protocol_link(
    db: AsyncSession, run: ImportRun, item: ImportItem, payload: dict, url: str, stats: dict
) -> None:
    external_url: str = payload["url"]
    result = await db.execute(select(Protocol).where(Protocol.external_url == external_url))
    if result.scalar_one_or_none() is not None:
        item.status = "unchanged"
        stats["unchanged"] += 1
        return
    region_id = None
    if payload.get("region_code"):
        region_result = await db.execute(
            select(Region).where(Region.code == payload["region_code"])
        )
        region = region_result.scalar_one_or_none()
        region_id = region.id if region else None
    protocol = Protocol(
        title=payload["title"] or "Протокол", year=payload.get("year") or datetime.now(UTC).year,
        discipline=payload.get("discipline"), region_id=region_id,
        external_url=external_url, source_url=url,
        data_status="needs_review", text_index_status="skipped",
    )
    db.add(protocol)
    await db.flush()
    await index_protocol(db, protocol)
    item.status = "applied"
    stats["new"] += 1


# ===== Разрешение конфликтов =====


async def resolve_conflict(
    db: AsyncSession, conflict: ImportConflict, action: str, merged_value: str | None,
    resolved_by: uuid.UUID,
) -> None:
    """accept — применяем новое значение; reject — оставляем текущее;
    merge — применяем объединённое значение администратора."""
    value = conflict.new_value if action == "accept" else merged_value
    if action in ("accept", "merge") and value:
        await _apply_conflict_value(db, conflict, value)
    conflict.status = {"accept": "accepted", "reject": "rejected", "merge": "merged"}[action]
    conflict.resolved_by = resolved_by
    conflict.resolved_at = datetime.now(UTC)


async def _apply_conflict_value(db: AsyncSession, conflict: ImportConflict, value: str) -> None:
    branch_id = conflict.payload.get("branch_id")
    if not branch_id:
        return
    branch = await db.get(FederationBranch, uuid.UUID(branch_id))
    if branch is None:
        return
    if conflict.entity_type == "branch_person":
        db.add(BranchPerson(branch_id=branch.id, full_name=value, role="Руководитель", source="import"))
    elif conflict.entity_type == "branch_link":
        kind = conflict.payload.get("kind", "website")
        db.add(BranchLink(branch_id=branch.id, kind=kind, url=value, source="import"))
    elif conflict.entity_type == "branch_logo":
        # value — id файла; привязываем логотип
        from app.models import BranchLogo, StoredFile  # локальный импорт против циклов

        file = await db.get(StoredFile, uuid.UUID(value))
        if file:
            branch.logo_file_id = file.id
            db.add(BranchLogo(branch_id=branch.id, file_id=file.id, is_current=True))
    await db.flush()
    await reindex_region(db, branch.region_id)
