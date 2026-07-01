# Развёртывание

## Стек

`docker-compose.yml`: 4 сервиса.

| Сервис | Образ | Назначение | Healthcheck |
|--------|-------|-----------|-------------|
| `postgres` | postgres:16-alpine | БД | `pg_isready` |
| `minio` | minio (RELEASE 2024-11) | S3-хранилище файлов | `mc ready local` |
| `backend` | сборка `./backend` | FastAPI + Alembic + seed | `GET /api/health` |
| `frontend` | сборка `./frontend` | nginx + SPA + reverse proxy | `GET /healthz` |

Зависимости: backend ждёт healthy postgres+minio; frontend ждёт healthy backend.
Наружу открыт только frontend (`SITE_PORT`, по умолчанию 8080).

## Запуск одной командой

```bash
cp .env.example .env      # заполнить секреты!
docker compose up --build
```

Открыть http://localhost:8080. Админка — http://localhost:8080/admin/login
(ADMIN_EMAIL / ADMIN_PASSWORD из `.env`).

При старте backend (`docker-entrypoint.sh`) автоматически:
1. `alembic upgrade head` (создаёт pg_trgm/unaccent + все таблицы);
2. `python -m app.seed.regions` (89 регионов, идемпотентно);
3. `python -m app.seed.admin_user` (если задан ADMIN_EMAIL/PASSWORD);
4. `python -m app.seed.logos` (если AUTO_SEED_LOGOS=true).

## Production: HTTPS + Redis (оверлей)

Базовый `docker-compose.yml` публикует HTTP на 8080 (удобно для локали). Для
прода применяется оверлей `docker-compose.prod.yml`, который добавляет:

- **Caddy** — TLS-терминация на 80/443 с автоматическим сертификатом Let's
  Encrypt (по `DOMAIN`), редирект HTTP→HTTPS и HSTS. Frontend наружу не
  публикуется — доступ только через прокси;
- **Redis** — общий rate limit для нескольких воркеров (см. `REDIS_URL`);
- безопасные настройки backend: `COOKIE_SECURE=true`, `REDIS_URL`, `SENTRY_DSN`.

```bash
cp .env.example .env       # задать DOMAIN, ACME_EMAIL и секреты
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

Требуется Docker Compose ≥ 2.24 (оверлей использует `!reset` для снятия
публичного порта frontend). Опционально: задайте `SENTRY_DSN` в `.env` —
backend включит трекинг ошибок в Sentry.

## Переменные окружения

См. `.env.example`. Обязательны (без них compose не стартует):
`POSTGRES_PASSWORD`, `JWT_SECRET`, `S3_SECRET_KEY`. Секреты только в `.env`,
никогда в коде/образе.

Для production: `COOKIE_SECURE=true` (за HTTPS), сильные секреты,
`SITE_BASE_URL` = реальный домен (используется в sitemap/canonical/CORS).

## Ручные команды

```bash
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.seed.regions
docker compose exec backend python -m app.seed.logos
docker compose exec backend python -m app.seed.admin_user
docker compose exec backend pytest
```

## Миграции

Alembic, async (`alembic/env.py`). Начальная ревизия `0001_initial` создаёт
расширения и всю схему. Новые миграции:

```bash
docker compose exec backend alembic revision --autogenerate -m "описание"
docker compose exec backend alembic upgrade head
```

## Разработка локально

```bash
docker compose -f docker-compose.dev.yml up -d        # postgres + minio + postgres_test
cd backend && .venv/Scripts/python -m uvicorn app.main:app --reload
cd frontend && npm run dev                            # http://localhost:5173 (проксирует на :8000)
```

## Backup / restore

Скрипты `scripts/backup_db.sh` (дамп custom-формата + ротация) и
`scripts/restore_db.sh`:

```bash
./scripts/backup_db.sh                       # -> ./backups/fpr-fpr-<ts>.dump
./scripts/restore_db.sh ./backups/fpr-fpr-<ts>.dump
```

Автоматизация (cron, ежедневно в 03:30):

```cron
30 3 * * * cd /opt/fpr && ./scripts/backup_db.sh >> /var/log/fpr-backup.log 2>&1
```

Файлы MinIO — volume `minio_data` (резервирование: `mc mirror` на внешний S3).

## CI / мониторинг

- **CI** — `.github/workflows/ci.yml`: backend (ruff + pytest на сервисном
  PostgreSQL), frontend (lint + typecheck + vitest + build), затем E2E
  (Playwright против поднятого через docker compose стека).
- **Ошибки** — Sentry включается заданием `SENTRY_DSN` (backend, `_init_sentry`).
- **Логи** — structlog пишет JSON в stdout; в проде собираются драйвером
  логирования Docker / агрегатором (Loki, ELK и т.п.).
- **Health** — `GET /api/health` (приложение + БД) для внешнего uptime-мониторинга.

## Healthchecks и рестарты

Все сервисы — `restart: unless-stopped`. `GET /api/health` возвращает статус
приложения и БД (`degraded`, если БД недоступна). nginx `/healthz` — лёгкая
проверка живости фронтенда.

## Откат

Образы пересобираемы из git по тегам. БД-миграции аддитивны (начальная схема —
одна ревизия). Откат: `docker compose down && git checkout <prev> && docker compose up --build`.
Файлы и данные сохраняются в volumes `postgres_data` / `minio_data`.

## Production-чеклист

- [ ] Сильные `JWT_SECRET`, `POSTGRES_PASSWORD`, `S3_SECRET_KEY` в `.env`
- [ ] Развёртывание через `docker-compose.prod.yml` (HTTPS + Redis + `COOKIE_SECURE=true`)
- [ ] Заданы `DOMAIN` и `ACME_EMAIL` (TLS Let's Encrypt)
- [ ] `SITE_BASE_URL` = реальный домен (https://)
- [ ] Сменён `ADMIN_PASSWORD` после первого входа
- [ ] Настроен cron `scripts/backup_db.sh` и зеркалирование MinIO
- [ ] Задан `SENTRY_DSN` (трекинг ошибок) и сбор stdout-логов
- [ ] CORS ограничен доменом сайта (берётся из SITE_BASE_URL)
