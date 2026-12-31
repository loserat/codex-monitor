#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
printf 'Dashboard-Passwort für diesen Mac\n'
sed -n 's/^DASHBOARD_PASSWORD=//p' .env
