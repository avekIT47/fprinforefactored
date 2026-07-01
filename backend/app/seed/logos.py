"""Импорт логотипов из data/logo_refactored.

Алгоритм сопоставления файла с регионом:
  1. Курируемая таблица LOGO_FILE_MAP (имя файла -> код региона) — уверенно.
  2. difflib-похожесть нормализованного имени файла на slug/алиасы региона:
     score >= 0.84 — авто-привязка, 0.5..0.84 — конфликт на ручное решение,
     ниже — конфликт «кандидат не найден».

Исходные изображения не изменяются: байты читаются и загружаются в MinIO,
превью создаётся в памяти. fpr_logo.webp становится общим логотипом ФПР
(fallback), к регионам не привязывается.

Идемпотемен по sha256 содержимого. Запуск: python -m app.seed.logos
"""

import asyncio
import difflib
import hashlib
from pathlib import Path

from sqlalchemy import select

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.db.session import async_session_factory
from app.models import BranchLogo, ImportConflict, ImportRun, Region, StoredFile
from app.search.normalize import normalize, translit_ru_to_en
from app.seed.regions_data import LOGO_FILE_MAP, REGIONS
from app.services.files import store_file
from app.storage.minio_client import ensure_bucket

logger = get_logger(__name__)

CONTENT_TYPES = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
}

AUTO_THRESHOLD = 0.84
CONFLICT_THRESHOLD = 0.5

# Ключи для fuzzy-сопоставления: code -> строки-кандидаты
_FUZZY_KEYS: dict[str, list[str]] = {}
for _r in REGIONS:
    keys = [_r["slug"].replace("-", " "), normalize(_r["name"]), translit_ru_to_en(_r["name"])]
    keys += [normalize(a) for a in _r["aliases"]]
    keys += [translit_ru_to_en(a) for a in _r["aliases"]]
    _FUZZY_KEYS[_r["code"]] = [k for k in dict.fromkeys(keys) if k]


def _normalize_filename(stem: str) -> str:
    name = stem.lower().removeprefix("logo_").replace("_", " ").replace("-", " ")
    return normalize(name)


def fuzzy_match(stem: str) -> tuple[str | None, float]:
    """Возвращает (код региона, score) по difflib-похожести."""
    target = _normalize_filename(stem)
    best_code, best_score = None, 0.0
    for code, keys in _FUZZY_KEYS.items():
        for key in keys:
            score = difflib.SequenceMatcher(None, target, key).ratio()
            if score > best_score:
                best_code, best_score = code, score
    return best_code, best_score


def match_logo(stem: str) -> tuple[str | None, float, str]:
    """(код, confidence, способ): curated -> 1.0, иначе fuzzy."""
    if stem in LOGO_FILE_MAP:
        return LOGO_FILE_MAP[stem], 1.0, "curated"
    code, score = fuzzy_match(stem)
    return code, score, "fuzzy"


async def seed_logos() -> None:
    source_dir = Path(settings.logo_source_dir)
    if not source_dir.exists():
        logger.error("logo_dir_missing", path=str(source_dir))
        return

    # Сид может выполняться до старта uvicorn (в entrypoint) — гарантируем bucket
    await ensure_bucket()

    async with async_session_factory() as db:
        regions_by_code = {
            r.code: r for r in (await db.execute(select(Region))).scalars()
        }
        logo_files = (
            await db.execute(select(StoredFile).where(StoredFile.kind == "logo"))
        ).scalars()
        existing_hashes = {f.sha256 for f in logo_files}

        run = ImportRun(source="logos_seed", status="running")
        db.add(run)
        await db.flush()

        stats = {"new": 0, "unchanged": 0, "conflicts": 0, "errors": 0}
        for path in sorted(source_dir.iterdir()):
            if not path.is_file() or path.suffix.lower() not in CONTENT_TYPES:
                continue
            data = path.read_bytes()
            sha256 = hashlib.sha256(data).hexdigest()
            if sha256 in existing_hashes:
                stats["unchanged"] += 1
                continue

            content_type = CONTENT_TYPES[path.suffix.lower()]
            stored = await store_file(
                db, data=data, content_type=content_type, filename=path.name,
                kind="logo", with_thumbnail=True,
            )
            existing_hashes.add(sha256)

            stem = path.stem
            if stem == "fpr_logo":
                stats["new"] += 1
                logger.info("fpr_main_logo_stored", file=path.name)
                continue

            code, confidence, method = match_logo(stem)
            region = regions_by_code.get(code) if code else None

            if region and region.branch and confidence >= AUTO_THRESHOLD:
                branch = region.branch
                branch.logo_file_id = stored.id
                db.add(BranchLogo(branch_id=branch.id, file_id=stored.id, is_current=True))
                if branch.data_status == "missing":
                    branch.data_status = "needs_review"
                    region.data_status = "needs_review"
                    region.has_data = True
                stats["new"] += 1
                logger.info(
                    "logo_bound", file=path.name, region=region.code,
                    confidence=round(confidence, 2), method=method,
                )
            else:
                stats["conflicts"] += 1
                db.add(ImportConflict(
                    run_id=run.id, entity_type="branch_logo",
                    entity_id=region.branch.id if region and region.branch else None,
                    entity_label=region.name if region else f"Файл {path.name}",
                    field="logo",
                    current_value=None,
                    new_value=str(stored.id),
                    source_url=f"data/logo_refactored/{path.name}",
                    payload={
                        "branch_id": str(region.branch.id) if region and region.branch else None,
                        "filename": path.name,
                        "candidate_region": code,
                        "confidence": round(confidence, 3),
                    },
                ))
                logger.info(
                    "logo_conflict", file=path.name, candidate=code,
                    confidence=round(confidence, 2),
                )

        run.status = "finished"
        run.stats = stats
        await db.commit()
        logger.info("logos_seeded", **stats)


if __name__ == "__main__":
    configure_logging()
    asyncio.run(seed_logos())
