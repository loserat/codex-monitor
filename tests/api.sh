#!/bin/sh
# Ephemeral DB and server share a private network namespace, no published ports.
set -eu
cd "$(dirname "$0")/.."
image=${API_TEST_IMAGE:-$(docker compose images -q web | head -1)}
cid=$(docker run --rm -d --network none --tmpfs /var/lib/postgresql -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18-alpine)
trap 'docker stop -t 3 "$cid" >/dev/null' EXIT
for i in $(seq 1 60); do
  docker exec "$cid" pg_isready -h 127.0.0.1 -U postgres >/dev/null && break
  sleep 1
done
docker run --rm -i --network "container:$cid" -e PGHOST=127.0.0.1 -e PGUSER=postgres -e LAN=127.0.0.1/32 -e DASHBOARD_PASSWORD="$(openssl rand -hex 18)" "$image" python - < tests/integration.py
