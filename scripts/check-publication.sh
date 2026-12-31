#!/bin/sh
# Local pre-push check. Reports paths, never prints file contents.
set -eu
cd "$(dirname "$0")/.."
git diff --cached --check
ignored=$(git ls-files -ci --exclude-standard)
if [ -n "$ignored" ]; then
  printf 'Trotz Ignore-Regeln versioniert\n%s\n' "$ignored" >&2
  exit 1
fi
for path in .env .env.local ui/.env.production .local/server.key tls/ca.crt \
  collector.zip device.json queue.sqlite-wal codex-monitor.json server.txt \
  backups/sample.dump Codex-Monitor-Passkey.command screenshot.png trace.har; do
  if ! git check-ignore --no-index -q -- "$path"; then
    printf 'Fehlende Ignore-Regel für %s\n' "$path" >&2
    exit 1
  fi
done
for path in .env.example scripts/Dockerfile.backup migrations/001.sql ui/package-lock.json; do
  git ls-files --error-unmatch -- "$path" >/dev/null
done
if git show :.env.example | grep -Eq '^(DB_PASSWORD|DASHBOARD_PASSWORD)=.+'; then
  echo 'Passwortfelder in .env.example müssen leer sein.' >&2
  exit 1
fi
echo 'Ignore-Regeln und Beispielkonfiguration geprüft.'
