#!/bin/sh
set -eu
test -s "${1:?Pfad zur Sicherung fehlt}"
docker compose up -d --wait db
empty=$(docker compose exec -T db psql -U monitor -Atc "select count(*) from pg_tables where schemaname='public'")
[ "$empty" = 0 ] || { echo "Abbruch. Zieldatenbank enthält Tabellen."; exit 1; }
docker compose exec -T db pg_restore -U monitor --no-owner --no-acl --exit-on-error --single-transaction -d monitor < "$1"
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U monitor -c "truncate sessions,pairing; update kv set value='0' where key in ('saved','backup')"
