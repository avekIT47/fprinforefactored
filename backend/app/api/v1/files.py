"""API файлов: метаданные и скачивание (fallback, основной путь — nginx -> MinIO)."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import StoredFile
from app.storage.minio_client import download_bytes

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/{file_id}")
async def file_meta(file_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> dict:
    stored = await db.get(StoredFile, file_id)
    if stored is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Файл не найден")
    return {
        "id": str(stored.id),
        "filename": stored.filename,
        "content_type": stored.content_type,
        "size": stored.size,
        "url": stored.public_url,
        "thumb_url": stored.thumb_public_url,
        "created_at": stored.created_at.isoformat(),
    }


@router.get("/{file_id}/download")
async def file_download(file_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> Response:
    stored = await db.get(StoredFile, file_id)
    if stored is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Файл не найден")
    data = await download_bytes(stored.key)
    safe_name = stored.filename.replace('"', "")
    return Response(
        content=data,
        media_type=stored.content_type,
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )
