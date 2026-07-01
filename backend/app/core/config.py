"""Конфигурация приложения. Все секреты — только из окружения (.env)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Приложение
    app_name: str = "FPR API"
    environment: str = "development"
    debug: bool = False
    site_base_url: str = "http://localhost:8080"

    # База данных
    database_url: str = "postgresql+asyncpg://fpr:fpr@localhost:5432/fpr"

    # Безопасность
    jwt_secret: str = "CHANGE_ME_IN_ENV"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 30
    cookie_secure: bool = False  # True за HTTPS
    cors_origins: list[str] = ["http://localhost:8080", "http://localhost:5173"]

    # Redis (опционально): rate limit на несколько воркеров/реплик.
    # Пусто — in-memory limiter (ок для одной реплики).
    redis_url: str = ""

    # Мониторинг ошибок (опционально): DSN Sentry. Пусто — отключено.
    sentry_dsn: str = ""

    # Первичный администратор (создаётся сидом, если задан)
    admin_email: str = ""
    admin_password: str = ""
    admin_full_name: str = "Администратор ФПР"

    # Модерация правок региональных редакторов
    moderation_required: bool = True

    # MinIO / S3
    s3_endpoint: str = "localhost:9000"
    s3_access_key: str = "fpr-minio"
    s3_secret_key: str = "CHANGE_ME_IN_ENV"
    s3_secure: bool = False
    s3_bucket: str = "fpr-files"
    public_storage_url: str = "/storage/fpr-files"

    # Ограничения загрузки файлов
    max_upload_mb: int = 25
    max_logo_mb: int = 5

    # Парсер fpr-info.ru
    importer_base_url: str = "http://fpr-info.ru"
    importer_timeout_seconds: float = 15.0
    importer_retries: int = 3
    importer_delay_min: float = 1.0
    importer_delay_max: float = 2.0
    importer_user_agent: str = "FPR-Site-Importer"

    # Путь к исходным логотипам (смонтирован в контейнер)
    logo_source_dir: str = "/data/logo_refactored"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
