"""Build only the public collector bundle. Do not copy deployment directories."""
import hashlib
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
import re
import ssl
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def address(env):
    values = {}
    for line in env.splitlines():
        key, _, value = line.partition('=')
        if key in {'BIND_IP', 'PORT'}:
            values[key] = value.strip()
    ip = IPv4Address(values['BIND_IP'])
    networks = ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '127.0.0.0/8')
    if not any(ip in IPv4Network(cidr) for cidr in networks):
        raise ValueError('BIND_IP muss eine private IPv4-Adresse sein.')
    port = int(values['PORT'])
    if not 1 <= port <= 65535:
        raise ValueError('Ungültiger Port.')
    return f'https://{ip}:{port}'


def build(root, config=None):
    config = config or root
    url = address((config / '.env').read_text(encoding='utf-8'))
    pem = (config / '.local/ca.crt').read_text('ascii').strip()
    if not re.fullmatch(r'-----BEGIN CERTIFICATE-----\s+[A-Za-z0-9+/=\s]+-----END CERTIFICATE-----', pem):
        raise ValueError('Genau ein öffentliches CA-Zertifikat erwartet.')
    der = ssl.PEM_cert_to_DER_cert(pem)
    ssl.create_default_context(cadata=pem)
    files = {
        'MacBook einrichten.command': root / 'collector/MacBook einrichten.command',
        'setup_mac.py': root / 'collector/setup_mac.py',
        'main.py': root / 'collector/main.py',
        'COLLECTOR-SETUP.md': root / 'COLLECTOR-SETUP.md',
        'COLLECTOR-SETUP.en.md': root / 'COLLECTOR-SETUP.en.md',
    }
    out = root / 'collector.zip'
    with tempfile.TemporaryDirectory(dir=root) as folder:
        tmp = Path(folder) / out.name
        with ZipFile(tmp, 'w') as archive:
            items = {name: path.read_bytes() for name, path in files.items()}
            items['ca.crt'] = ssl.DER_cert_to_PEM_cert(der).encode('ascii')
            items['server.txt'] = (url + '\n').encode('ascii')
            for name, data in items.items():
                info = ZipInfo(name)
                info.create_system = 3
                info.external_attr = (0o100755 if name.endswith('.command') else 0o100644) << 16
                archive.writestr(info, data, compress_type=ZIP_DEFLATED)
        tmp.replace(out)
    print('Server', url)
    print('CA SHA-256', hashlib.sha256(der).digest().hex(':').upper())
    print('collector.zip SHA-256', hashlib.sha256(out.read_bytes()).hexdigest())


if __name__ == '__main__':
    build(Path(__file__).resolve().parents[1])
