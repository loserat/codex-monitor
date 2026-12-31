"""Generate a local, hostname-scoped macOS helper containing only the public leaf certificate."""
import hashlib
from pathlib import Path
import re
import ssl
import subprocess
import sys

SCRIPT = r'''#!/bin/zsh -f
set -eu
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
host='@HOST@'
port='@PORT@'
address="https://$host:$port"
cert=$(mktemp "${TMPDIR:-/tmp}/monitor-server.XXXXXXXX")
trap 'unlink "$cert"' EXIT
cat > "$cert" <<'PEM'
@PEM@
PEM

echo "Codex Monitor · Passkey einrichten"
echo "Lokaler Server   $address"
echo "Zertifikat       @HASH@"
echo
if ! security verify-cert -q -L -c "$cert" -r "$cert" -p ssl -n "$host" >/dev/null 2>&1; then
  echo 'Das Zertifikat ist abgelaufen oder passt nicht zum Namen. Bitte die Einrichtung erneuern.'
  exit 1
fi
expected=$(openssl x509 -in "$cert" -noout -fingerprint -sha256)
actual=$(openssl s_client -connect "$host:$port" -servername "$host" </dev/null 2>/dev/null | openssl x509 -noout -fingerprint -sha256 2>/dev/null || true)
if [[ -z "$actual" || "$expected" != "$actual" ]]; then
  echo 'Der lokale Server ist nicht erreichbar oder zeigt ein anderes Zertifikat. Keine Änderung.'
  exit 1
fi
echo 'Das Zertifikat stimmt mit dem lokalen Server überein.'
if [[ "${1:-}" == '--check' ]]; then exit 0; fi
if ! security verify-cert -q -L -c "$cert" -p ssl -n "$host" >/dev/null 2>&1; then
  echo "macOS benötigt eine einmalige Bestätigung für die HTTPS-Verbindung zu $host."
  echo 'Die Freigabe gilt nur für dieses Serverzertifikat, diesen Namen und deinen Benutzer.'
  printf 'Freigabe im Schlüsselbund starten? [ja/Nein] '
  read -r answer
  if [[ "$answer" != ja ]]; then echo 'Keine Änderung.'; exit 0; fi
  security add-trusted-cert -r trustAsRoot -p ssl -s "$host" -k "$HOME/Library/Keychains/login.keychain-db" "$cert"
  security verify-cert -q -L -c "$cert" -p ssl -n "$host" >/dev/null
fi
echo 'Melde dich im Monitor an und wähle in den Einstellungen „Passkey einrichten“.'
open "$address/#einstellungen"
'''

def build(root, dest):
    cfg = dict(row.split('=', 1) for row in (root/'.env').read_text().splitlines() if '=' in row)
    host = cfg['PASSKEY_HOST']
    port = int(cfg.get('PORT','8098'))
    if not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}', host) or not 1<=port<=65535:
        raise ValueError('Serveradresse prüfen')
    cert = root/'.local/server.crt'
    subprocess.run(['openssl','verify','-purpose','sslserver','-verify_hostname',host,
                    '-CAfile',str(root/'.local/ca.crt'),str(cert)], check=True)
    der = ssl.PEM_cert_to_DER_cert(cert.read_text())
    fingerprint = hashlib.sha256(der).digest().hex(':').upper()
    script = SCRIPT.replace('@HOST@',host).replace('@PORT@',str(port)).replace('@HASH@',fingerprint)
    dest.write_text(script.replace('@PEM@',ssl.DER_cert_to_PEM_cert(der).strip()))
    dest.chmod(0o700)


if __name__ == '__main__':
    build(Path(__file__).resolve().parents[1], Path(sys.argv[1]))
