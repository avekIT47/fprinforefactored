#!/usr/bin/env bash
# Бэкап PostgreSQL ФПР в сжатый дамп (custom format) + ротация старых копий.
#
# Использование:
#   ./scripts/backup_db.sh                 # дамп в ./backups/
#   BACKUP_DIR=/srv/backups ./scripts/backup_db.sh
#
# Автоматизация (cron, ежедневно в 03:30):
#   30 3 * * * cd /opt/fpr && ./scripts/backup_db.sh >> /var/log/fpr-backup.log 2>&1
set -euo pipefail

COMPOSE="${COMPOSE:-docker compose}"
SERVICE="${POSTGRES_SERVICE:-postgres}"
DB_USER="${POSTGRES_USER:-fpr}"
DB_NAME="${POSTGRES_DB:-fpr}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"

cd "$(dirname "$0")/.."
mkdir -p "$BACKUP_DIR"

timestamp="$(date +%Y%m%d-%H%M%S)"
outfile="$BACKUP_DIR/fpr-${DB_NAME}-${timestamp}.dump"

echo "[backup] pg_dump $DB_NAME -> $outfile"
$COMPOSE exec -T "$SERVICE" pg_dump -U "$DB_USER" -d "$DB_NAME" -Fc > "$outfile"

size="$(du -h "$outfile" | cut -f1)"
echo "[backup] готово: $outfile ($size)"

echo "[backup] удаляю дампы старше ${RETENTION_DAYS} дней"
find "$BACKUP_DIR" -name "fpr-*.dump" -type f -mtime "+${RETENTION_DAYS}" -print -delete || true

echo "[backup] восстановление:  ./scripts/restore_db.sh $outfile"
