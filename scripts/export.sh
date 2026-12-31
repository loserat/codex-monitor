#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
mkdir -p backups
python3 scripts/admin.py backup
dest="backups/monitor-$(date -u +%Y%m%d-%H%M%S).dump"
docker compose exec -T backup sh -ec 'cd /backup && cat "$(ls -t monitor-*.dump | head -1)"' > "$dest.part"
docker compose exec -T db pg_restore -l < "$dest.part" >/dev/null
mv "$dest.part" "$dest"
echo "$dest"
