"""Админ-API: пользователи и роли, очередь модерации, audit log."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import require_admin, require_moderator
from app.core.security import hash_password
from app.db.session import get_db
from app.models import AuditLog, ModerationItem, Region, RegionAssignment, Role, User
from app.schemas.common import Paginated
from app.schemas.user import UserCreate, UserOut, UserUpdate, user_to_schema
from app.services.audit import write_audit
from app.services.moderation import resolve as resolve_moderation

router = APIRouter(prefix="/admin", tags=["admin-users"])

VALID_ROLES = {"administrator", "region_editor", "moderator"}


# ===== Пользователи =====


@router.get("/users", response_model=Paginated[UserOut])
async def users_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Paginated[UserOut]:
    total = (await db.execute(select(func.count()).select_from(User))).scalar_one()
    rows = (
        await db.execute(
            select(User).order_by(User.created_at).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    return Paginated.build([user_to_schema(u) for u in rows], total, page, page_size)


@router.post("/users", response_model=UserOut, status_code=201)
async def create_user(
    body: UserCreate,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    if len(body.password) < 10:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Пароль короче 10 символов")
    invalid = set(body.roles) - VALID_ROLES
    if invalid:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=f"Неизвестные роли: {invalid}")
    email = body.email.lower()
    exists = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Пользователь с таким email уже есть")

    user = User(email=email, full_name=body.full_name, password_hash=hash_password(body.password))
    roles = (await db.execute(select(Role).where(Role.name.in_(body.roles)))).scalars().all()
    user.roles.extend(roles)
    db.add(user)
    await write_audit(
        db, user=admin, action="user.create", entity_type="user",
        payload={"email": email, "roles": body.roles},
    )
    await db.commit()
    await db.refresh(user)
    return user_to_schema(user)


@router.patch("/users/{user_id}", response_model=UserOut)
async def update_user(
    user_id: uuid.UUID,
    body: UserUpdate,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")

    # Изменения, после которых ранее выпущенные токены должны перестать
    # действовать (уволенный/заблокированный/сменивший роль теряет доступ сразу).
    revoke_sessions = False

    if body.full_name is not None:
        user.full_name = body.full_name
    if body.password is not None:
        if len(body.password) < 10:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Пароль короче 10 символов")
        user.password_hash = hash_password(body.password)
        revoke_sessions = True
    if body.is_active is not None:
        if user.id == admin.id and not body.is_active:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Нельзя заблокировать себя")
        if not body.is_active:
            revoke_sessions = True
        user.is_active = body.is_active
    if body.roles is not None:
        invalid = set(body.roles) - VALID_ROLES
        if invalid:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=f"Неизвестные роли: {invalid}")
        roles = (await db.execute(select(Role).where(Role.name.in_(body.roles)))).scalars().all()
        if set(body.roles) != set(user.role_names):
            revoke_sessions = True
        user.roles.clear()
        user.roles.extend(roles)

    if revoke_sessions:
        user.token_version += 1
    if body.region_codes is not None:
        regions = (
            await db.execute(select(Region).where(Region.code.in_(body.region_codes)))
        ).scalars().all()
        user.region_assignments.clear()
        for region in regions:
            user.region_assignments.append(RegionAssignment(user_id=user.id, region_id=region.id))

    await write_audit(
        db, user=admin, action="user.update", entity_type="user", entity_id=str(user.id),
        payload=body.model_dump(exclude_none=True, exclude={"password"}),
    )
    await db.commit()
    await db.refresh(user)
    return user_to_schema(user)


# ===== Модерация =====


class ModerationOut(BaseModel):
    id: str
    entity_type: str
    entity_id: str | None
    action: str
    payload: dict
    status: str
    author_email: str | None
    created_at: str


class ModerationResolve(BaseModel):
    action: str  # approve / reject
    comment: str | None = None


def _moderation_to_schema(item: ModerationItem) -> ModerationOut:
    return ModerationOut(
        id=str(item.id),
        entity_type=item.entity_type,
        entity_id=str(item.entity_id) if item.entity_id else None,
        action=item.action,
        payload=item.payload or {},
        status=item.status,
        author_email=item.author_email,
        created_at=item.created_at.isoformat(),
    )


@router.get("/moderation", response_model=Paginated[ModerationOut])
async def moderation_queue(
    status_filter: str | None = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    moderator: User = Depends(require_moderator),
    db: AsyncSession = Depends(get_db),
) -> Paginated[ModerationOut]:
    stmt = select(ModerationItem)
    if status_filter:
        stmt = stmt.where(ModerationItem.status == status_filter)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(ModerationItem.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return Paginated.build([_moderation_to_schema(i) for i in rows], total, page, page_size)


@router.post("/moderation/{item_id}/resolve", response_model=ModerationOut)
async def resolve_moderation_item(
    item_id: uuid.UUID,
    body: ModerationResolve,
    moderator: User = Depends(require_moderator),
    db: AsyncSession = Depends(get_db),
) -> ModerationOut:
    item = await db.get(ModerationItem, item_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Запись не найдена")
    if item.status != "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Запись уже обработана")
    if body.action not in ("approve", "reject"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="action: approve|reject")
    await resolve_moderation(db, item, body.action, moderator, body.comment)
    await write_audit(
        db, user=moderator, action=f"moderation.{body.action}", entity_type=item.entity_type,
        entity_id=str(item.id), payload={"item_action": item.action},
    )
    await db.commit()
    await db.refresh(item)
    return _moderation_to_schema(item)


# ===== Audit log =====


class AuditOut(BaseModel):
    id: str
    user_email: str | None
    action: str
    entity_type: str
    entity_id: str | None
    payload: dict | None
    created_at: str


@router.get("/audit-log", response_model=Paginated[AuditOut])
async def audit_log(
    q: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Paginated[AuditOut]:
    stmt = select(AuditLog)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                AuditLog.action.ilike(like),
                AuditLog.user_email.ilike(like),
                AuditLog.entity_type.ilike(like),
            )
        )
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    items = [
        AuditOut(
            id=str(e.id), user_email=e.user_email, action=e.action, entity_type=e.entity_type,
            entity_id=e.entity_id, payload=e.payload, created_at=e.created_at.isoformat(),
        )
        for e in rows
    ]
    return Paginated.build(items, total, page, page_size)
