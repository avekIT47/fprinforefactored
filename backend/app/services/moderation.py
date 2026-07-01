"""Очередь модерации: создание и применение одобренных правок.

Если settings.moderation_required=True, правки region_editor не пишутся
в боевые таблицы напрямую, а создают ModerationItem. Модератор/администратор
одобряет — изменение применяется этим модулем.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import (
    BranchContact,
    BranchLink,
    BranchPerson,
    FederationBranch,
    ModerationItem,
    User,
)
from app.search.indexer import reindex_region


def needs_moderation(user: User) -> bool:
    """Правки модерируются только для «чистых» региональных редакторов."""
    roles = set(user.role_names)
    if "administrator" in roles or "moderator" in roles:
        return False
    return settings.moderation_required and "region_editor" in roles


async def enqueue(
    db: AsyncSession,
    *,
    user: User,
    entity_type: str,
    entity_id: uuid.UUID | None,
    action: str,
    payload: dict[str, Any],
) -> ModerationItem:
    item = ModerationItem(
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        payload=payload,
        author_id=user.id,
        author_email=user.email,
    )
    db.add(item)
    await db.flush()
    return item


async def apply_item(db: AsyncSession, item: ModerationItem) -> None:
    """Применяет одобренную правку. Неизвестные действия игнорируются."""
    payload = item.payload or {}
    branch_id = payload.get("branch_id")
    branch = await db.get(FederationBranch, uuid.UUID(branch_id)) if branch_id else None

    if item.action == "branch.update" and branch is not None:
        fields = payload.get("fields", {})
        for key in ("official_name", "short_name", "description", "status", "data_status"):
            if key in fields:
                setattr(branch, key, fields[key])
    elif item.action == "contact.add" and branch is not None:
        data = payload.get("data", {})
        db.add(BranchContact(branch_id=branch.id, **data))
    elif item.action == "link.add" and branch is not None:
        data = payload.get("data", {})
        db.add(BranchLink(branch_id=branch.id, **data))
    elif item.action == "person.add" and branch is not None:
        data = payload.get("data", {})
        db.add(BranchPerson(branch_id=branch.id, **data))
    elif item.action == "contact.delete":
        target = await db.get(BranchContact, uuid.UUID(payload["id"]))
        if target:
            branch = await db.get(FederationBranch, target.branch_id)
            await db.delete(target)
    elif item.action == "link.delete":
        target = await db.get(BranchLink, uuid.UUID(payload["id"]))
        if target:
            branch = await db.get(FederationBranch, target.branch_id)
            await db.delete(target)
    elif item.action == "person.delete":
        target = await db.get(BranchPerson, uuid.UUID(payload["id"]))
        if target:
            branch = await db.get(FederationBranch, target.branch_id)
            await db.delete(target)

    await db.flush()
    if branch is not None:
        await reindex_region(db, branch.region_id)


async def resolve(
    db: AsyncSession, item: ModerationItem, action: str, user: User, comment: str | None = None
) -> None:
    if action == "approve":
        await apply_item(db, item)
        item.status = "approved"
    else:
        item.status = "rejected"
    item.comment = comment
    item.resolved_by = user.id
    item.resolved_at = datetime.now(UTC)
