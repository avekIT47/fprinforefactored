#!/usr/bin/env bash
# Восстановление БД ФПР из дампа, созданного backup_db.sh (custom format).
#
# Использование:
#   ./scripts/restore_db.sh ./backups/fpr-fpr-20260617-033000.dump
#
# ВНИМАНИЕ: pg_restore --clean удаляет существующие объекты перед восстановлением.
set -euo pipefail

COMPOSE="${COMPOSE:-docker compose}"
SERVICE="${POSTGRES_SERVICE:-postgres}"
DB_USER="${POSTGRES_USER:-fpr}"
DB_NAME="${POSTGRES_DB:-fpr}"

dumpfile="${1:-}"
if [[ -z "$dumpfile" || ! -f "$dumpfile" ]]; then
  echo "Укажите существующий файл дампа: ./scripts/restore_db.sh <файл.dump>" >&2
  exit 1
fi

cd "$(dirname "$0")/.."

echo "[restore] восстанавливаю $DB_NAME из $dumpfile (--clean --if-exists)"
$COMPOSE exec -T "$SERVICE" pg_restore -U "$DB_USER" -d "$DB_NAME" --clean --if-exists --no-owner < "$dumpfile"
echo "[restore] готово"
