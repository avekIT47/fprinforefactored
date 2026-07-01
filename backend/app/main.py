"""FPR API — точка входа FastAPI."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1 import (
    admin,
    admin_content,
    admin_users,
    calendar,
    documents,
    federations,
    feedback,
    files,
    imports,
    news,
    protocols,
    regions,
    search,
    seo,
)
from app.auth.router import router as auth_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.security import ACCESS_COOKIE
from app.db.session import engine
from app.storage.minio_client import ensure_bucket

logger = get_logger(__name__)

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _init_sentry() -> None:
    """Error-tracking (опционально): включается, если задан SENTRY_DSN."""
    if not settings.sentry_dsn:
        return
    import sentry_sdk  # ленивый импорт: зависимость подключается только с DSN

    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.environment,
        traces_sample_rate=0.1,
        send_default_pii=False,
    )
    logger.info("sentry_enabled", environment=settings.environment)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    _init_sentry()
    await ensure_bucket()
    logger.info("app_started", environment=settings.environment)
    yield
    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="API официального сайта Федерации пауэрлифтинга России",
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Requested-With", "Authorization"],
)


@app.middleware("http")
async def csrf_protection(request: Request, call_next):
    """Cookie-auth + SameSite=Lax дополняем проверкой кастомного заголовка:
    браузерные cross-site формы не могут его выставить."""
    if (
        request.method in UNSAFE_METHODS
        and request.cookies.get(ACCESS_COOKIE)
        and request.headers.get("X-Requested-With") != "XMLHttpRequest"
    ):
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": "CSRF: требуется заголовок X-Requested-With"},
        )
    return await call_next(request)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


@app.get("/api/health", tags=["health"])
async def health() -> dict:
    """Healthcheck: приложение и БД."""
    db_ok = True
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001
        db_ok = False
    status_text = "ok" if db_ok else "degraded"
    return {"status": status_text, "database": db_ok}


API_PREFIX = "/api/v1"
app.include_router(auth_router, prefix=API_PREFIX)
app.include_router(regions.router, prefix=API_PREFIX)
app.include_router(federations.router, prefix=API_PREFIX)
app.include_router(protocols.router, prefix=API_PREFIX)
app.include_router(calendar.router, prefix=API_PREFIX)
app.include_router(documents.router, prefix=API_PREFIX)
app.include_router(news.router, prefix=API_PREFIX)
app.include_router(search.router, prefix=API_PREFIX)
app.include_router(feedback.router, prefix=API_PREFIX)
app.include_router(files.router, prefix=API_PREFIX)
app.include_router(imports.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)
app.include_router(admin_content.router, prefix=API_PREFIX)
app.include_router(admin_users.router, prefix=API_PREFIX)
app.include_router(seo.router)
