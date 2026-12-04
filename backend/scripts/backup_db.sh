#!/bin/bash
# Detex — PostgreSQL Backup Script
# Creates a compressed pg_dump backup with timestamp.
# Usage: ./scripts/backup_db.sh

set -euo pipefail

BACKUP_DIR="/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DB_NAME="${DB_NAME:-detex}"
DB_USER="${DB_USER:-detex}"
DB_HOST="${DB_HOST:-db}"
DB_PORT="${DB_PORT:-5432}"

BACKUP_FILE="${BACKUP_DIR}/detex_backup_${TIMESTAMP}.sql.gz"

mkdir -p "$BACKUP_DIR"

echo "🔄 Starting backup of ${DB_NAME}..."

pg_dump \
  -h "$DB_HOST" \
  -p "$DB_PORT" \
  -U "$DB_USER" \
  -d "$DB_NAME" \
  --no-owner \
  --no-privileges \
  --format=custom \
  | gzip > "$BACKUP_FILE"

echo "✅ Backup saved: ${BACKUP_FILE}"

# Cleanup backups older than 30 days
find "$BACKUP_DIR" -name "detex_backup_*.sql.gz" -mtime +30 -delete

echo "🧹 Old backups cleaned up."
