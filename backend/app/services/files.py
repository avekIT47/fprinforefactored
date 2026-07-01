"""Создание файлов: загрузка в S3 + метаданные + превью + извлечение текста."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import StoredFile
from app.storage.minio_client import build_key, upload_bytes
from app.storage.thumbnails import make_thumbnail


async def store_file(
    db: AsyncSession,
    *,
    data: bytes,
    content_type: str,
    filename: str,
    kind: str,
    with_thumbnail: bool = False,
) -> StoredFile:
    key = build_key(kind, filename)
    sha256 = await upload_bytes(key, data, content_type)

    thumb_key: str | None = None
    if with_thumbnail:
        thumb = make_thumbnail(data, content_type)
        if thumb:
            thumb_key = build_key(f"{kind}/thumbs", "thumb.png")
            await upload_bytes(thumb_key, thumb, "image/png")

    stored = StoredFile(
        bucket=settings.s3_bucket,
        key=key,
        filename=filename[:300],
        content_type=content_type,
        size=len(data),
        sha256=sha256,
        kind=kind,
        thumb_key=thumb_key,
    )
    db.add(stored)
    await db.flush()
    return stored
