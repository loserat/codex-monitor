#!/bin/sh
set -eu
test -s "${1:?Pfad zur Sicherung fehlt}"
cid=$(docker run --rm -d --network none --tmpfs /var/lib/postgresql -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18-alpine)
trap 'docker stop -t 3 "$cid" >/dev/null' EXIT
for i in $(seq 1 60); do
  docker exec "$cid" pg_isready -h 127.0.0.1 -U postgres >/dev/null && break
  sleep 1
done
docker exec -i "$cid" pg_restore --exit-on-error --single-transaction --no-owner --no-acl -U postgres -d postgres < "$1"
docker exec "$cid" psql -v ON_ERROR_STOP=1 -U postgres -c "select count(*) events,sum((payload->>'total')::bigint) tokens,(select count(*) from limits) limits,(select count(*) from devices) devices,(select count(*) from kv where key='settings') settings from events"
