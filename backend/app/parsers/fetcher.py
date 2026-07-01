"""Аккуратный HTTP-клиент парсера: таймаут 15с, до 3 повторов,
пауза 1-2с между запросами, фиксированный User-Agent.
Агрессивное сканирование исключено by design."""

import asyncio
import random

import httpx
from charset_normalizer import from_bytes

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class PoliteFetcher:
    def __init__(self) -> None:
        self._client = httpx.AsyncClient(
            timeout=settings.importer_timeout_seconds,
            headers={"User-Agent": settings.importer_user_agent},
            follow_redirects=True,
        )
        self._lock = asyncio.Lock()

    async def fetch(self, url: str) -> tuple[str, str, int]:
        """Возвращает (html, encoding, status_code). Декодирует старые кодировки
        (windows-1251 и т.п.) через charset-normalizer."""
        async with self._lock:  # последовательные запросы с паузой
            last_error: Exception | None = None
            for attempt in range(settings.importer_retries):
                try:
                    response = await self._client.get(url)
                    raw = response.content
                    encoding = self._detect_encoding(raw, response)
                    html = raw.decode(encoding, errors="replace")
                    await asyncio.sleep(
                        random.uniform(settings.importer_delay_min, settings.importer_delay_max)
                    )
                    return html, encoding, response.status_code
                except httpx.HTTPError as exc:
                    last_error = exc
                    logger.warning("fetch_retry", url=url, attempt=attempt + 1, error=str(exc))
                    await asyncio.sleep(1.5 * (attempt + 1))
            raise RuntimeError(f"Не удалось загрузить {url}: {last_error}")

    @staticmethod
    def _detect_encoding(raw: bytes, response: httpx.Response) -> str:
        # 1) заголовок/мета-тег через httpx
        declared = response.charset_encoding
        if declared:
            try:
                raw.decode(declared)
                return declared
            except (UnicodeDecodeError, LookupError):
                pass
        # 2) метатег в первых байтах (старый HTML)
        head = raw[:2048].lower()
        for candidate in (b"windows-1251", b"cp1251", b"koi8-r", b"utf-8"):
            if candidate in head:
                return candidate.decode()
        # 3) статистическое определение
        best = from_bytes(raw).best()
        return best.encoding if best else "utf-8"

    async def close(self) -> None:
        await self._client.aclose()
