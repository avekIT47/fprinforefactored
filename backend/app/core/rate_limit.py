"""Rate limiter со sliding-window.

По умолчанию — in-memory (достаточно для одной реплики). Если задан REDIS_URL,
используется Redis (общий счётчик для нескольких воркеров/реплик): без него
лимиты обходятся при горизонтальном масштабировании.
"""

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class InMemoryRateLimiter:
    """Sliding-window в памяти процесса. Состояние не разделяется между репликами."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    async def check(self, key: str, limit: int, window_seconds: float) -> bool:
        now = time.monotonic()
        bucket = self._hits[key]
        while bucket and now - bucket[0] > window_seconds:
            bucket.popleft()
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True

    def reset(self) -> None:
        self._hits.clear()


class RedisRateLimiter:
    """Sliding-window через Redis sorted set (ZADD/ZREMRANGEBYSCORE/ZCARD).

    Общий для всех воркеров/реплик. При недоступности Redis fail-open
    (пропускаем запрос), чтобы сбой кэша не уронил вход в систему.
    """

    def __init__(self, url: str) -> None:
        self._url = url
        self._client = None

    async def _redis(self):
        if self._client is None:
            import redis.asyncio as redis  # ленивый импорт: зависимость опциональна

            self._client = redis.from_url(self._url, encoding="utf-8", decode_responses=True)
        return self._client

    async def check(self, key: str, limit: int, window_seconds: float) -> bool:
        try:
            client = await self._redis()
            now = time.time()
            redis_key = f"rl:{key}"
            async with client.pipeline(transaction=True) as pipe:
                pipe.zremrangebyscore(redis_key, 0, now - window_seconds)
                pipe.zadd(redis_key, {f"{now}:{id(object())}": now})
                pipe.zcard(redis_key)
                pipe.expire(redis_key, int(window_seconds) + 1)
                _, _, count, _ = await pipe.execute()
            return count <= limit
        except Exception as exc:  # noqa: BLE001 — кэш не должен ронять аутентификацию
            logger.warning("rate_limit_redis_unavailable", error=str(exc))
            return True

    def reset(self) -> None:  # совместимость интерфейса; чистку делает Redis TTL
        pass


def _build_limiter():
    if settings.redis_url:
        logger.info("rate_limit_backend", backend="redis")
        return RedisRateLimiter(settings.redis_url)
    return InMemoryRateLimiter()


_limiter = _build_limiter()


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit(scope: str, limit: int, window_seconds: float = 60.0):
    """FastAPI-зависимость: 429 при превышении лимита по IP."""

    async def dependency(request: Request) -> None:
        key = f"{scope}:{client_ip(request)}"
        if not await _limiter.check(key, limit, window_seconds):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Слишком много запросов. Подождите немного.",
            )

    return dependency
