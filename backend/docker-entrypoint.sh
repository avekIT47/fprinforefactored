#!/bin/sh
set -e

echo ">> Применяем миграции Alembic"
alembic upgrade head

echo ">> Сидируем регионы (идемпотентно)"
python -m app.seed.regions

echo ">> Создаём администратора из ADMIN_EMAIL/ADMIN_PASSWORD (если задан)"
python -m app.seed.admin_user

if [ "${AUTO_SEED_LOGOS:-true}" = "true" ]; then
  echo ">> Импортируем логотипы из ${LOGO_SOURCE_DIR:-/data/logo_refactored}"
  python -m app.seed.logos || echo "!! Импорт логотипов пропущен (хранилище недоступно?)"
fi

echo ">> Запускаем API"
exec "$@"
