"""Валидация загружаемых файлов: whitelist типов, лимит размера,
запрет исполняемых файлов и сверка сигнатуры (magic bytes).

content_type из заголовка загрузки клиент может подделать, поэтому
дополнительно проверяем фактическое содержимое по первым байтам."""

from collections.abc import Callable

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

FORBIDDEN_EXTENSIONS = {
    "exe", "bat", "cmd", "com", "msi", "scr", "js", "mjs", "vbs", "ps1", "sh", "php",
    "py", "pl", "jar", "apk", "dll", "so", "bin", "html", "htm", "svgz",
}

IMAGE_TYPES = {
    "image/png": {"png"},
    "image/jpeg": {"jpg", "jpeg"},
    "image/webp": {"webp"},
    "image/svg+xml": {"svg"},
}

DOCUMENT_TYPES = {
    "application/pdf": {"pdf"},
    "application/vnd.ms-excel": {"xls"},
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {"xlsx"},
    "application/msword": {"doc"},
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": {"docx"},
}

# SVG может содержать скрипты — публичные логотипы отдаём с Content-Type image/svg+xml
# без inline-просмотра в админке; дополнительно режем <script внутри.

# Проверка сигнатуры файла (magic bytes). Заголовок content_type клиент может
# подделать, поэтому сверяем фактическое содержимое. OOXML (docx/xlsx) — zip-контейнер
# (PK), legacy doc/xls — OLE2 Compound File, SVG/XML — текстовый.
_OLE2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def _has(data: bytes, *prefixes: bytes) -> bool:
    return any(data.startswith(p) for p in prefixes)


_SIGNATURES: dict[str, Callable[[bytes], bool]] = {
    "application/pdf": lambda d: b"%PDF" in d[:8],
    "image/png": lambda d: d.startswith(b"\x89PNG\r\n\x1a\n"),
    "image/jpeg": lambda d: d.startswith(b"\xff\xd8\xff"),
    "image/webp": lambda d: d[:4] == b"RIFF" and d[8:12] == b"WEBP",
    "image/svg+xml": lambda d: b"<svg" in d[:2048].lower(),
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":
        lambda d: _has(d, b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"),
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        lambda d: _has(d, b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"),
    "application/vnd.ms-excel": lambda d: d.startswith(_OLE2),
    "application/msword": lambda d: d.startswith(_OLE2),
}


def _extension(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


async def read_validated(
    upload: UploadFile, *, allowed: dict[str, set[str]], max_mb: int
) -> tuple[bytes, str, str]:
    """Читает файл с проверками. Возвращает (data, content_type, filename)."""
    filename = upload.filename or "file"
    ext = _extension(filename)

    if ext in FORBIDDEN_EXTENSIONS:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail=f"Файлы .{ext} запрещены к загрузке"
        )

    content_type = (upload.content_type or "").lower()
    if content_type not in allowed:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail=f"Недопустимый тип файла: {content_type or 'неизвестен'}",
        )
    if ext not in allowed[content_type]:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail=f"Расширение .{ext} не соответствует типу {content_type}",
        )

    max_bytes = max_mb * 1024 * 1024
    data = await upload.read()
    if len(data) > max_bytes:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Файл больше {max_mb} МБ — уменьшите размер",
        )
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Пустой файл")

    signature_ok = _SIGNATURES.get(content_type)
    if signature_ok is not None and not signature_ok(data):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail=f"Содержимое файла не соответствует типу {content_type}",
        )

    if content_type == "image/svg+xml" and b"<script" in data.lower():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="SVG со скриптами запрещён")

    return data, content_type, filename


def logo_limits() -> int:
    return settings.max_logo_mb


def document_limits() -> int:
    return settings.max_upload_mb
