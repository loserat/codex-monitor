#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
mkdir -p .local backups
if [ ! -f .env ]; then
  : "${1:?Bitte lokale Server-IP und CIDR angeben}" "${2:?LAN fehlt}"
  printf 'BIND_IP=%s\nLAN=%s\nPORT=%s\nRETENTION=30\nDB_PASSWORD=%s\nDASHBOARD_PASSWORD=%s\n' "$1" "$2" "${3:-8098}" "$(openssl rand -hex 32)" "$(openssl rand -hex 14)" > .env
fi
grep -q APP_UID .env || printf "APP_UID=%s\nAPP_GID=%s\n" "$(id -u)" "$(id -g)" >> .env
. ./.env
cd .local
if [ ! -s ca.key ]; then
  openssl req -x509 -newkey rsa:3072 -nodes -days 3650 -subj '/CN=Codex Monitor Private CA' -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' -addext 'keyUsage=critical,keyCertSign,cRLSign' -keyout ca.key -out ca.crt
fi
names="IP:$BIND_IP,IP:127.0.0.1,DNS:localhost"
if [ -n "${PASSKEY_HOST:-}" ]; then
  python3 -c 'import re,sys
host = sys.argv[1]
if len(host)>253 or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", host):
    sys.exit("PASSKEY_HOST muss ein dauerhafter DNS-Name in Kleinbuchstaben sein.")' "$PASSKEY_HOST"
  names="$names,DNS:$PASSKEY_HOST"
fi
printf 'subjectAltName=%s\nextendedKeyUsage=serverAuth\nbasicConstraints=critical,CA:FALSE\n' "$names" > san
openssl req -newkey rsa:2048 -nodes -keyout server.key -subj "/CN=$BIND_IP" -out server.csr
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt -days 180 -extfile san
openssl verify -CAfile ca.crt server.crt
openssl x509 -in ca.crt -noout -fingerprint -sha256
