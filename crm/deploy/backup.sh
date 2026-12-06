#!/usr/bin/env bash
# IMax CRM — har kungi zaxira nusxa (baza + yuklangan rasmlar). 30 kunlik nusxalar saqlanadi.
# cron (har kuni 03:00):  0 3 * * * /srv/imax/app/crm/deploy/backup.sh >> /srv/imax/backups/backup.log 2>&1
set -euo pipefail

BACKUP_DIR=/srv/imax/backups
KEEP_DAYS=30
STAMP=$(date +%Y-%m-%d_%H%M)
set -a; source /srv/imax/app/crm/.env; set +a

mkdir -p "$BACKUP_DIR"
pg_dump --no-owner --format=custom "$DATABASE_URL" > "$BACKUP_DIR/db_$STAMP.dump"
tar -czf "$BACKUP_DIR/media_$STAMP.tar.gz" -C "$(dirname "$DJANGO_MEDIA_ROOT")" "$(basename "$DJANGO_MEDIA_ROOT")"

find "$BACKUP_DIR" -name 'db_*.dump' -mtime +$KEEP_DAYS -delete
find "$BACKUP_DIR" -name 'media_*.tar.gz' -mtime +$KEEP_DAYS -delete
echo "$(date '+%F %T') zaxira tayyor: db_$STAMP.dump"
