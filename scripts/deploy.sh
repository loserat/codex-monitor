#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ "${1:-}" != --backend ]; then
  (cd ui && npm ci && npm run build)
fi
python3 scripts/build_collector.py
COPYFILE_DISABLE=1 tar -C .local -cf - server.key server.crt ca.crt | docker compose run --rm -T prepare
docker compose up -d --build --wait db web backup
