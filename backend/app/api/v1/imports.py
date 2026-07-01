"""API импорта: запуск (только administrator), история, конфликты."""

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import require_admin
from app.core.rate_limit import rate_limit
from app.db.session import async_session_factory, get_db
from app.models import ImportConflict, ImportRun, User
from app.parsers.importer import PAGES, resolve_conflict, run_import
from app.schemas.common import Paginated
from app.seed.logos import seed_logos
from app.services.audit import write_audit

router = APIRouter(prefix="/imports", tags=["imports"])

VALID_SOURCES = set(PAGES) | {"logos_seed"}


class RunOut(BaseModel):
    id: str
    source: str
    status: str
    started_at: str
    finished_at: str | None
    stats: dict
    error: str | None


def _run_to_schema(run: ImportRun) -> RunOut:
    stats = run.stats or {}
    return RunOut(
        id=str(run.id),
        source=run.source,
        status=run.status,
        started_at=run.started_at.isoformat(),
        finished_at=run.finished_at.isoformat() if run.finished_at else None,
        stats={
            "new": stats.get("new", 0),
            "unchanged": stats.get("unchanged", 0),
            "conflicts": stats.get("conflicts", 0),
            "errors": stats.get("errors", 0),
        },
        error=run.error,
    )


class RunIn(BaseModel):
    source: str


async def _background_import(run_id: uuid.UUID) -> None:
    async with async_session_factory() as db:
        await run_import(db, run_id)


@router.post(
    "/run",
    response_model=RunOut,
    status_code=202,
    dependencies=[Depends(rate_limit("imports", 5, 60))],
)
async def start_import(
    body: RunIn,
    background: BackgroundTasks,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> RunOut:
    if body.source not in VALID_SOURCES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=f"Неизвестный источник: {body.source}")

    active = (
        await db.execute(
            select(ImportRun).where(ImportRun.status.in_(["pending", "running"]))
        )
    ).scalars().first()
    if active:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Импорт уже выполняется")

    run = ImportRun(source=body.source, status="pending", triggered_by=admin.id)
    db.add(run)
    await write_audit(
        db, user=admin, action="import.start", entity_type="import_run",
        payload={"source": body.source},
    )
    await db.commit()
    await db.refresh(run)

    if body.source == "logos_seed":
        background.add_task(seed_logos)
        run.status = "finished"
        await db.commit()
    else:
        background.add_task(_background_import, run.id)
    return _run_to_schema(run)


@router.get("/runs", response_model=Paginated[RunOut])
async def list_runs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Paginated[RunOut]:
    total = (await db.execute(select(func.count()).select_from(ImportRun))).scalar_one()
    rows = (
        await db.execute(
            select(ImportRun)
            .order_by(ImportRun.started_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return Paginated.build([_run_to_schema(r) for r in rows], total, page, page_size)


class ConflictOut(BaseModel):
    id: str
    run_id: str
    entity_type: str
    entity_label: str
    field: str
    current_value: str | None
    new_value: str | None
    source_url: str | None
    imported_at: str
    status: str


def _conflict_to_schema(c: ImportConflict) -> ConflictOut:
    return ConflictOut(
        id=str(c.id), run_id=str(c.run_id), entity_type=c.entity_type,
        entity_label=c.entity_label, field=c.field, current_value=c.current_value,
        new_value=c.new_value, source_url=c.source_url,
        imported_at=c.created_at.isoformat(), status=c.status,
    )


@router.get("/conflicts", response_model=Paginated[ConflictOut])
async def list_conflicts(
    status_filter: str | None = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Paginated[ConflictOut]:
    stmt = select(ImportConflict)
    if status_filter:
        stmt = stmt.where(ImportConflict.status == status_filter)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(ImportConflict.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return Paginated.build([_conflict_to_schema(c) for c in rows], total, page, page_size)


class ResolveIn(BaseModel):
    action: str  # accept / reject / merge
    merged_value: str | None = None


@router.post("/conflicts/{conflict_id}/resolve", response_model=ConflictOut)
async def resolve(
    conflict_id: uuid.UUID,
    body: ResolveIn,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> ConflictOut:
    conflict = await db.get(ImportConflict, conflict_id)
    if conflict is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Конфликт не найден")
    if conflict.status != "open":
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Конфликт уже решён")
    if body.action not in ("accept", "reject", "merge"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="action: accept|reject|merge")
    if body.action == "merge" and not body.merged_value:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="merge требует merged_value")

    await resolve_conflict(db, conflict, body.action, body.merged_value, admin.id)
    await write_audit(
        db, user=admin, action=f"import.conflict.{body.action}", entity_type=conflict.entity_type,
        entity_id=str(conflict.id),
        payload={"field": conflict.field, "new_value": conflict.new_value},
    )
    await db.commit()
    await db.refresh(conflict)
    return _conflict_to_schema(conflict)
