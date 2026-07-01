"""Админ-API: дашборд, регионы, отделения, контакты/ссылки/руководители, логотипы.

Доступ: administrator/moderator — все регионы; region_editor — только назначенные.
Все изменения пишутся в audit_logs; правки редакторов при включённой модерации
уходят в moderation_queue.
"""

import uuid
from typing import Any, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import assert_region_access, require_staff
from app.db.session import get_db
from app.models import (
    BranchContact,
    BranchLink,
    BranchLogo,
    BranchPerson,
    Competition,
    Document,
    FederationBranch,
    ImportConflict,
    ImportRun,
    ModerationItem,
    Protocol,
    Region,
    User,
)
from app.schemas.common import Paginated
from app.schemas.region import (
    BranchOut,
    ContactOut,
    LinkOut,
    PersonOut,
    branch_to_schema,
    contact_to_schema,
    link_to_schema,
    person_to_schema,
)
from app.search.indexer import reindex_region
from app.services.audit import write_audit
from app.services.files import store_file
from app.services.moderation import enqueue, needs_moderation
from app.storage.validation import IMAGE_TYPES, logo_limits, read_validated

router = APIRouter(prefix="/admin", tags=["admin"])


# ===== Дашборд =====


@router.get("/dashboard")
async def dashboard(
    user: User = Depends(require_staff), db: AsyncSession = Depends(get_db)
) -> dict[str, Any]:
    async def count(stmt) -> int:
        return (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()

    regions_total = await count(select(Region))
    confirmed = await count(select(Region).where(Region.data_status == "confirmed"))
    needs_review = await count(select(Region).where(Region.data_status == "needs_review"))
    missing = await count(select(Region).where(Region.data_status == "missing"))
    with_logo = await count(
        select(FederationBranch).where(FederationBranch.logo_file_id.is_not(None))
    )
    protocols_total = await count(select(Protocol))
    documents_total = await count(select(Document))
    competitions_total = await count(select(Competition))
    open_conflicts = await count(select(ImportConflict).where(ImportConflict.status == "open"))
    pending_moderation = await count(
        select(ModerationItem).where(ModerationItem.status == "pending")
    )
    runs = (
        await db.execute(select(ImportRun).order_by(ImportRun.started_at.desc()).limit(5))
    ).scalars().all()

    return {
        "regions_total": regions_total,
        "regions_confirmed": confirmed,
        "regions_needs_review": needs_review,
        "regions_missing": missing,
        "regions_with_logo": with_logo,
        "protocols_total": protocols_total,
        "documents_total": documents_total,
        "competitions_total": competitions_total,
        "open_conflicts": open_conflicts,
        "pending_moderation": pending_moderation,
        "last_import_runs": [_run_to_dict(r) for r in runs],
    }


def _run_to_dict(run: ImportRun) -> dict[str, Any]:
    stats = run.stats or {}
    return {
        "id": str(run.id),
        "source": run.source,
        "status": run.status,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
        "stats": {
            "new": stats.get("new", 0),
            "unchanged": stats.get("unchanged", 0),
            "conflicts": stats.get("conflicts", 0),
            "errors": stats.get("errors", 0),
        },
        "error": run.error,
    }


# ===== Регионы =====


class AdminRegionRow(BaseModel):
    id: str
    code: str
    slug: str
    name: str
    federal_district: str
    data_status: str
    has_data: bool
    has_logo: bool
    has_website: bool
    branch_id: str | None
    branch_name: str | None
    updated_at: str


def _region_row(region: Region) -> AdminRegionRow:
    branch = region.branch
    has_website = bool(branch and any(link.kind == "website" for link in branch.links))
    return AdminRegionRow(
        id=str(region.id),
        code=region.code,
        slug=region.slug,
        name=region.name,
        federal_district=region.federal_district,
        data_status=region.data_status,
        has_data=region.has_data,
        has_logo=bool(branch and branch.logo_file_id),
        has_website=has_website,
        branch_id=str(branch.id) if branch else None,
        branch_name=branch.official_name if branch else None,
        updated_at=region.updated_at.isoformat(),
    )


@router.get("/regions", response_model=Paginated[AdminRegionRow])
async def admin_regions(
    q: str | None = None,
    data_status: str | None = None,
    has_logo: bool | None = None,
    has_website: bool | None = None,
    has_data: bool | None = None,
    district: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> Paginated[AdminRegionRow]:
    stmt = select(Region)
    if q:
        stmt = stmt.where(Region.name.ilike(f"%{q.strip()}%"))
    if data_status:
        stmt = stmt.where(Region.data_status == data_status)
    if district:
        stmt = stmt.where(Region.federal_district == district)
    if has_data is not None:
        stmt = stmt.where(Region.has_data == has_data)
    rows = (await db.execute(stmt.order_by(Region.name))).scalars().all()

    items = [_region_row(r) for r in rows]
    if has_logo is not None:
        items = [i for i in items if i.has_logo == has_logo]
    if has_website is not None:
        items = [i for i in items if i.has_website == has_website]

    total = len(items)
    start = (page - 1) * page_size
    return Paginated.build(items[start : start + page_size], total, page, page_size)


class AdminRegionDetail(AdminRegionRow):
    branch: BranchOut | None


@router.get("/regions/{region_id}", response_model=AdminRegionDetail)
async def admin_region(
    region_id: uuid.UUID,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> AdminRegionDetail:
    region = await db.get(Region, region_id)
    if region is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Регион не найден")
    await assert_region_access(db, user, region.id)
    row = _region_row(region)
    return AdminRegionDetail(
        **row.model_dump(), branch=branch_to_schema(region.branch) if region.branch else None
    )


class RegionPatch(BaseModel):
    data_status: str | None = None


@router.patch("/regions/{region_id}", response_model=AdminRegionRow)
async def patch_region(
    region_id: uuid.UUID,
    body: RegionPatch,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> AdminRegionRow:
    region = await db.get(Region, region_id)
    if region is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Регион не найден")
    await assert_region_access(db, user, region.id)
    if body.data_status:
        if body.data_status not in ("confirmed", "needs_review", "missing"):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Недопустимый статус")
        region.data_status = body.data_status
        region.has_data = body.data_status != "missing"
    await write_audit(
        db, user=user, action="region.update", entity_type="region",
        entity_id=str(region.id), payload=body.model_dump(exclude_none=True),
    )
    await db.commit()
    await db.refresh(region)
    return _region_row(region)


# ===== Отделение =====


async def _get_branch_checked(
    db: AsyncSession, user: User, branch_id: uuid.UUID
) -> FederationBranch:
    branch = await db.get(FederationBranch, branch_id)
    if branch is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Отделение не найдено")
    await assert_region_access(db, user, branch.region_id)
    return branch


class BranchPatch(BaseModel):
    official_name: str | None = Field(default=None, max_length=300)
    short_name: str | None = Field(default=None, max_length=160)
    description: str | None = None
    status: Literal["active", "inactive", "unknown"] | None = None
    data_status: Literal["confirmed", "needs_review", "missing"] | None = None


@router.patch("/branches/{branch_id}", response_model=BranchOut)
async def patch_branch(
    branch_id: uuid.UUID,
    body: BranchPatch,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> BranchOut:
    branch = await _get_branch_checked(db, user, branch_id)
    fields = body.model_dump(exclude_none=True)

    if needs_moderation(user):
        await enqueue(
            db, user=user, entity_type="federation_branch", entity_id=branch.id,
            action="branch.update", payload={"branch_id": str(branch.id), "fields": fields},
        )
        await write_audit(
            db, user=user, action="branch.update.queued", entity_type="federation_branch",
            entity_id=str(branch.id), payload=fields,
        )
        await db.commit()
        await db.refresh(branch)
        return branch_to_schema(branch)

    for key, value in fields.items():
        setattr(branch, key, value)
    if body.data_status:
        region = await db.get(Region, branch.region_id)
        if region:
            region.data_status = body.data_status
            region.has_data = body.data_status != "missing"
    await write_audit(
        db, user=user, action="branch.update", entity_type="federation_branch",
        entity_id=str(branch.id), payload=fields,
    )
    await db.flush()
    await reindex_region(db, branch.region_id)
    await db.commit()
    return branch_to_schema(branch)


# ===== Контакты / ссылки / руководители =====


class ContactIn(BaseModel):
    kind: Literal["email", "phone", "address", "other"]
    value: str = Field(min_length=1, max_length=500)
    label: str | None = Field(default=None, max_length=160)
    is_primary: bool = False


@router.post("/branches/{branch_id}/contacts", response_model=ContactOut, status_code=201)
async def add_contact(
    branch_id: uuid.UUID,
    body: ContactIn,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> ContactOut:
    branch = await _get_branch_checked(db, user, branch_id)
    data = body.model_dump()
    if needs_moderation(user):
        await enqueue(
            db, user=user, entity_type="branch_contact", entity_id=branch.id,
            action="contact.add", payload={"branch_id": str(branch.id), "data": data},
        )
        await db.commit()
        return ContactOut(id=str(uuid.uuid4()), **data)
    contact = BranchContact(branch_id=branch.id, **data)
    db.add(contact)
    await write_audit(
        db, user=user, action="contact.add", entity_type="branch_contact",
        entity_id=str(branch.id), payload=data,
    )
    await db.flush()
    await _reindex_branch_region(db, branch)
    await db.commit()
    return contact_to_schema(contact)


@router.delete("/contacts/{contact_id}", status_code=204)
async def delete_contact(
    contact_id: uuid.UUID,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> None:
    contact = await db.get(BranchContact, contact_id)
    if contact is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Контакт не найден")
    branch = await _get_branch_checked(db, user, contact.branch_id)
    if needs_moderation(user):
        await enqueue(
            db, user=user, entity_type="branch_contact", entity_id=contact.id,
            action="contact.delete",
            payload={"id": str(contact.id), "branch_id": str(branch.id), "value": contact.value},
        )
        await db.commit()
        return
    await write_audit(
        db, user=user, action="contact.delete", entity_type="branch_contact",
        entity_id=str(contact.id), payload={"value": contact.value},
    )
    await db.delete(contact)
    await db.flush()
    await _reindex_branch_region(db, branch)
    await db.commit()


class LinkIn(BaseModel):
    kind: Literal["website", "vk", "telegram", "instagram", "youtube", "other"]
    url: str = Field(max_length=2000)
    title: str | None = Field(default=None, max_length=200)
    is_primary: bool = False


class LinkPatch(BaseModel):
    is_stale: bool | None = None
    is_primary: bool | None = None
    title: str | None = None


@router.post("/branches/{branch_id}/links", response_model=LinkOut, status_code=201)
async def add_link(
    branch_id: uuid.UUID,
    body: LinkIn,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> LinkOut:
    branch = await _get_branch_checked(db, user, branch_id)
    if not body.url.startswith(("http://", "https://")):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Ссылка должна начинаться с http(s)://")
    data = body.model_dump()
    if needs_moderation(user):
        await enqueue(
            db, user=user, entity_type="branch_link", entity_id=branch.id,
            action="link.add", payload={"branch_id": str(branch.id), "data": data},
        )
        await db.commit()
        return LinkOut(id=str(uuid.uuid4()), is_stale=False, **data)
    link = BranchLink(branch_id=branch.id, **data)
    db.add(link)
    await write_audit(
        db, user=user, action="link.add", entity_type="branch_link",
        entity_id=str(branch.id), payload=data,
    )
    await db.flush()
    await _reindex_branch_region(db, branch)
    await db.commit()
    return link_to_schema(link)


@router.patch("/links/{link_id}", response_model=LinkOut)
async def patch_link(
    link_id: uuid.UUID,
    body: LinkPatch,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> LinkOut:
    link = await db.get(BranchLink, link_id)
    if link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Ссылка не найдена")
    await _get_branch_checked(db, user, link.branch_id)
    fields = body.model_dump(exclude_none=True)
    for key, value in fields.items():
        setattr(link, key, value)
    await write_audit(
        db, user=user, action="link.update", entity_type="branch_link",
        entity_id=str(link.id), payload=fields,
    )
    await db.commit()
    return link_to_schema(link)


@router.delete("/links/{link_id}", status_code=204)
async def delete_link(
    link_id: uuid.UUID,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> None:
    link = await db.get(BranchLink, link_id)
    if link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Ссылка не найдена")
    branch = await _get_branch_checked(db, user, link.branch_id)
    if needs_moderation(user):
        await enqueue(
            db, user=user, entity_type="branch_link", entity_id=link.id,
            action="link.delete",
            payload={"id": str(link.id), "branch_id": str(branch.id), "url": link.url},
        )
        await db.commit()
        return
    await write_audit(
        db, user=user, action="link.delete", entity_type="branch_link",
        entity_id=str(link.id), payload={"url": link.url},
    )
    await db.delete(link)
    await db.flush()
    await _reindex_branch_region(db, branch)
    await db.commit()


class PersonIn(BaseModel):
    full_name: str
    role: str = "Руководитель"
    email: str | None = None
    phone: str | None = None


@router.post("/branches/{branch_id}/people", response_model=PersonOut, status_code=201)
async def add_person(
    branch_id: uuid.UUID,
    body: PersonIn,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> PersonOut:
    branch = await _get_branch_checked(db, user, branch_id)
    data = body.model_dump()
    if needs_moderation(user):
        await enqueue(
            db, user=user, entity_type="branch_person", entity_id=branch.id,
            action="person.add", payload={"branch_id": str(branch.id), "data": data},
        )
        await db.commit()
        return PersonOut(id=str(uuid.uuid4()), **data)
    person = BranchPerson(branch_id=branch.id, **data)
    db.add(person)
    await write_audit(
        db, user=user, action="person.add", entity_type="branch_person",
        entity_id=str(branch.id), payload=data,
    )
    await db.flush()
    await _reindex_branch_region(db, branch)
    await db.commit()
    return person_to_schema(person)


@router.delete("/people/{person_id}", status_code=204)
async def delete_person(
    person_id: uuid.UUID,
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> None:
    person = await db.get(BranchPerson, person_id)
    if person is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Запись не найдена")
    branch = await _get_branch_checked(db, user, person.branch_id)
    if needs_moderation(user):
        await enqueue(
            db, user=user, entity_type="branch_person", entity_id=person.id,
            action="person.delete",
            payload={"id": str(person.id), "branch_id": str(branch.id), "name": person.full_name},
        )
        await db.commit()
        return
    await write_audit(
        db, user=user, action="person.delete", entity_type="branch_person",
        entity_id=str(person.id), payload={"name": person.full_name},
    )
    await db.delete(person)
    await db.flush()
    await _reindex_branch_region(db, branch)
    await db.commit()


# ===== Логотип =====


@router.post("/branches/{branch_id}/logo")
async def upload_logo(
    branch_id: uuid.UUID,
    file: UploadFile = File(...),
    user: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    branch = await _get_branch_checked(db, user, branch_id)
    data, content_type, filename = await read_validated(
        file, allowed=IMAGE_TYPES, max_mb=logo_limits()
    )
    stored = await store_file(
        db, data=data, content_type=content_type, filename=filename, kind="logo",
        with_thumbnail=True,
    )
    branch.logo_file_id = stored.id
    db.add(BranchLogo(branch_id=branch.id, file_id=stored.id, is_current=True))
    await write_audit(
        db, user=user, action="logo.upload", entity_type="federation_branch",
        entity_id=str(branch.id), payload={"file": filename},
    )
    await db.commit()
    return {
        "id": str(stored.id),
        "filename": stored.filename,
        "content_type": stored.content_type,
        "size": stored.size,
        "url": stored.public_url,
        "thumb_url": stored.thumb_public_url,
        "created_at": stored.created_at.isoformat(),
    }


async def _reindex_branch_region(db: AsyncSession, branch: FederationBranch) -> None:
    await reindex_region(db, branch.region_id)
