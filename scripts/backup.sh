#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p backups
STAMP=$(date +%Y%m%d_%H%M%S)
DB_USER=${POSTGRES_USER:-emergency}
DB_NAME=${POSTGRES_DB:-emergency103}
docker compose exec -T db pg_dump -U "$DB_USER" "$DB_NAME" | gzip > "backups/emergency103_$STAMP.sql.gz"
echo "Backup: backups/emergency103_$STAMP.sql.gz"
