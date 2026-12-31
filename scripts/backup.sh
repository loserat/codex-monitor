#!/bin/sh
set -eu
umask 077
cd /backup
while true; do
  request=$(psql -Atc "select value::text from kv where key='backup'")
  saved=$(psql -Atc "select value::text from kv where key='saved'")
  now=$(date +%s)
  if [ "$request" -gt "$saved" ] || [ $((now - saved)) -ge 86400 ]; then
    file="monitor-$(date -u +%Y%m%d-%H%M%S).dump"
    pg_dump -Fc -f "$file.part"
    pg_restore -l "$file.part" >/dev/null
    mv "$file.part" "$file"
    psql -c "UPDATE kv SET value='$now' WHERE key='saved'"
    find . -name 'monitor-*.dump' -mtime "+${RETENTION}" -delete
  fi
  sleep 10
done
