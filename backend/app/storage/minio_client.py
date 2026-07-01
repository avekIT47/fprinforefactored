"""S3-хранилище (MinIO). Синхронный клиент minio выполняется в thread-pool,
чтобы не блокировать event loop. При недоступности хранилища API возвращает
понятную ошибку 503, а не падает."""

import hashlib
import io
import json
import uuid
from datetime import UTC, datetime

import anyio
from fastapi import HTTPException, status
from minio import Minio
from minio.error import S3Error

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_client: Minio | None = None


def get_client() -> Minio:
    global _client
    if _client is None:
        _client = Minio(
            settings.s3_endpoint,
            access_key=settings.s3_access_key,
            secret_key=settings.s3_secret_key,
            secure=settings.s3_secure,
        )
    return _client


_PUBLIC_READ_POLICY = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {"AWS": ["*"]},
            "Action": ["s3:GetObject"],
            "Resource": [f"arn:aws:s3:::{settings.s3_bucket}/*"],
        }
    ],
}


def _ensure_bucket_sync() -> None:
    client = get_client()
    if not client.bucket_exists(settings.s3_bucket):
        client.make_bucket(settings.s3_bucket)
        client.set_bucket_policy(settings.s3_bucket, json.dumps(_PUBLIC_READ_POLICY))


async def ensure_bucket() -> None:
    try:
        await anyio.to_thread.run_sync(_ensure_bucket_sync)
    except Exception as exc:  # noqa: BLE001 — журналируем и продолжаем (хранилище может подняться позже)
        logger.warning("minio_unavailable_on_startup", error=str(exc))


def _storage_unavailable(exc: Exception) -> HTTPException:
    logger.error("storage_error", error=str(exc))
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Файловое хранилище временно недоступно. Попробуйте позже.",
    )


def build_key(kind: str, filename: str) -> str:
    today = datetime.now(UTC)
    safe_ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    return f"{kind}/{today:%Y/%m}/{uuid.uuid4().hex}.{safe_ext}"


async def upload_bytes(key: str, data: bytes, content_type: str) -> str:
    """Загружает объект, возвращает sha256."""

    def _put() -> None:
        get_client().put_object(
            settings.s3_bucket, key, io.BytesIO(data), length=len(data), content_type=content_type
        )

    try:
        await anyio.to_thread.run_sync(_put)
    except (S3Error, Exception) as exc:  # noqa: BLE001
        raise _storage_unavailable(exc) from exc
    return hashlib.sha256(data).hexdigest()


async def download_bytes(key: str) -> bytes:
    def _get() -> bytes:
        response = get_client().get_object(settings.s3_bucket, key)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    try:
        return await anyio.to_thread.run_sync(_get)
    except (S3Error, Exception) as exc:  # noqa: BLE001
        raise _storage_unavailable(exc) from exc


async def delete_object(key: str) -> None:
    def _remove() -> None:
        get_client().remove_object(settings.s3_bucket, key)

    try:
        await anyio.to_thread.run_sync(_remove)
    except Exception as exc:  # noqa: BLE001 — удаление не критично
        logger.warning("storage_delete_failed", key=key, error=str(exc))
