"""Install a private server or pair a single computer, using only Python and Docker."""

import argparse
import http.client
import io
import ipaddress
import json
import os
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import tarfile
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE))
from network_policy import Network
from scripts import build_collector

STATE = Path.home() / '.codex-monitor'
PROJECT = 'codex-monitor'
TLS = ('server.key', 'server.crt', 'ca.crt')
CA_FILES = ('ca.key', 'ca.crt')
IMAGE = 'python:3.13-slim-trixie'


def private_dir(path):
    if path.is_symlink():
        raise ValueError('Verknüpfung im Installationsziel. Bitte den Ordner prüfen.')
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if os.name != 'nt' and (path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077):
        raise ValueError(f'Bitte Eigentümer und private Rechte (700) prüfen: {path}')


@contextmanager
def lock(root):
    path = root / '.install-lock'
    try:
        path.mkdir()
    except FileExistsError:
        raise ValueError(f'Einrichtung läuft bereits. Nach einem Abbruch Sperre prüfen: {path}') from None
    try:
        yield
    finally:
        path.rmdir()


def save(path, data):
    tmp = path.with_name('.' + path.name + '-' + secrets.token_hex(6))
    with tmp.open('xb') as f:
        f.write(data)
    tmp.replace(path)


def pack(entries):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode='w') as archive:
        for name, body in entries.items():
            entry = tarfile.TarInfo(name)
            entry.mode = 0o600
            entry.size = len(body)
            archive.addfile(entry, io.BytesIO(body))
    return data.getvalue()


def docker(*args, cwd=None, data=None, output=subprocess.PIPE):
    # Shell variables take precedence over --env-file. Keep the two installations isolated.
    keys = {
        'BIND_IP',
        'LAN',
        'PORT',
        'RETENTION',
        'DB_PASSWORD',
        'DASHBOARD_PASSWORD',
        'PASSKEY_HOST',
        'APP_UID',
        'APP_GID',
        'GATEWAY',
        'PUBLISH_IP',
        'PUBLISH_PORT',
        'RELAY_DIR',
    }
    env = {k: v for k, v in os.environ.items() if not k.startswith('COMPOSE_') and k not in keys}
    return subprocess.run(['docker', *args], cwd=cwd, env=env, input=data, stdout=output, check=True).stdout


def certificates(root, address, port, subnet, hostname, renew=False):
    """Run the existing setup in an ephemeral, offline container. Never mount host directories."""
    local = root / '.local'
    entries = {'scripts/setup.sh': (SOURCE / 'scripts/setup.sh').read_bytes()}
    if renew:
        entries.update({'.local/' + k: (local / k).read_bytes() for k in CA_FILES})
    script = (
        'mkdir /setup; cd /setup; tar xf -; '
        'sh scripts/setup.sh "$@" >/dev/null 2>setup.log || { echo "TLS-Setup fehlgeschlagen" >&2; exit 1; }; '
        'tar cf - .env .local/ca.key .local/ca.crt .local/server.key .local/server.crt'
    )
    result = docker(
        'run',
        '--rm',
        '--network=none',
        '-i',
        '-e',
        'PASSKEY_HOST=' + hostname,
        IMAGE,
        'sh',
        '-ec',
        script,
        'setup',
        address,
        subnet,
        str(port),
        data=pack(entries),
    )
    local.mkdir(mode=0o700, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(result)) as archive:
        for name in TLS[:2] if renew else (*TLS, 'ca.key'):
            save(local / name, archive.extractfile('.local/' + name).read())
        if not renew:
            generated = archive.extractfile('.env').read().decode('ascii').split('APP_UID=')[0]
            uid = getattr(os, 'getuid', lambda: 1000)() or 1000
            gid = getattr(os, 'getgid', lambda: 1000)() or 1000
            generated += f'APP_UID={uid}\nAPP_GID={gid}\n'
            if hostname:
                generated += f'PASSKEY_HOST={hostname}\n'
            save(root / '.env', generated.encode('ascii'))


def config(root):
    return dict(
        line.split('=', 1)
        for line in (root / '.env').read_text(encoding='utf-8').splitlines()
        if '=' in line and not line.startswith('#')
    )


def validate_owner(root, project, existing):
    """Never start a second project on top of a pre-existing database."""
    volume = project + '_data'
    volumes = docker('volume', 'ls', '--format', '{{.Name}}').decode().splitlines()
    owners = (
        docker(
            'ps',
            '-a',
            '--filter',
            'label=com.docker.compose.project=' + project,
            '--format',
            '{{.Label "com.docker.compose.project.working_dir"}}',
        )
        .decode()
        .splitlines()
    )
    initialized = (root / '.env').is_file()
    if not initialized and (owners or any(v.startswith(project + '_') for v in volumes)):
        raise ValueError(
            'Ein Server existiert bereits. Zum Update im ursprünglichen Projektordner --existing . verwenden.'
        )
    if initialized and not existing and not (root / '.local' / '.quickstart').exists():
        raise ValueError('Unbekannte Installation. Vorhandenes Projekt mit --existing angeben.')
    if existing and not initialized:
        raise ValueError('Im angegebenen Projektordner fehlt die .env der Installation.')
    if initialized and volume not in volumes and (existing or (root / '.local' / '.installed').exists()):
        raise ValueError('Datenvolume fehlt. Docker-Kontext prüfen. Keine neue Datenbank angelegt.')
    for owner in owners:
        location = Path(owner).resolve()
        if location != root and not location.is_relative_to(root / '.local' / 'releases'):
            raise ValueError('Diese Docker-Installation gehört zu einem anderen Projektordner.')
    return volume in volumes


def backup(root, compose):
    folder = root / 'backups'
    folder.mkdir(mode=0o700, exist_ok=True)
    path = folder / (
        time.strftime('monitor-%Y%m%d-%H%M%S-', time.gmtime()) + secrets.token_hex(3) + '.dump'
    )
    print('Sichere Datenbank und prüfe Wiederherstellung …', flush=True)
    with path.with_suffix('.part').open('xb') as stream:
        compose('exec', '-T', 'db', 'pg_dump', '-U', 'monitor', '-Fc', 'monitor', output=stream)
    path.with_suffix('.part').replace(path)
    cid = (
        docker(
            'run',
            '--rm',
            '-d',
            '--network=none',
            '--tmpfs',
            '/var/lib/postgresql',
            '-e',
            'POSTGRES_HOST_AUTH_METHOD=trust',
            'postgres:18-alpine',
        )
        .decode()
        .strip()
    )
    try:
        docker(
            'exec',
            cid,
            'sh',
            '-ec',
            'for i in $(seq 1 60); do pg_isready -h 127.0.0.1 -U postgres && exit 0; sleep 1; done; exit 1',
        )
        with path.open('rb') as dump:
            subprocess.run(
                [
                    'docker',
                    'exec',
                    '-i',
                    cid,
                    'pg_restore',
                    '--exit-on-error',
                    '--single-transaction',
                    '--no-owner',
                    '--no-acl',
                    '-U',
                    'postgres',
                    '-d',
                    'postgres',
                ],
                stdin=dump,
                check=True,
            )
        docker(
            'exec',
            cid,
            'psql',
            '-U',
            'postgres',
            '-v',
            'ON_ERROR_STOP=1',
            '-c',
            'SELECT 1 FROM events LIMIT 1',
        )
    finally:
        docker('stop', '-t', '3', cid)
    print('Geprüfte Sicherung:', path)


def health(url, ca):
    from urllib.parse import urlsplit

    address = urlsplit(url)
    context = ssl.create_default_context(cafile=str(ca))
    conn = http.client.HTTPSConnection(address.hostname, address.port, timeout=8, context=context)
    try:
        conn.request('GET', '/health')
        response = conn.getresponse()
        if response.status != 200 or json.loads(response.read(4096)).get('ok') is not True:
            raise ValueError('HTTPS-Test fehlgeschlagen. Netzwerkfreigabe und Docker-Gateway prüfen.')
    finally:
        conn.close()


def server(args, root, project=PROJECT):
    if not shutil.which('docker'):
        raise ValueError('Docker mit Compose fehlt. Bitte Docker installieren und starten.')
    docker('compose', 'version')
    docker('info', '--format', '{{.ServerVersion}}')
    db_present = validate_owner(root, project, args.existing is not None)
    local = root / '.local'
    current = local / '.installed'
    fresh = not (root / '.env').exists()
    if fresh:
        if args.update or args.renew or local.exists():
            raise ValueError('Keine vollständige Serverkonfiguration gefunden. Installation prüfen.')
        address, subnet = '127.0.0.1', '127.0.0.1/32'
        if args.lan:
            interface = ipaddress.IPv4Interface(args.lan)
            address, subnet = str(interface.ip), str(interface.network)
            Network(address, subnet, args.port, 18098)
            if sys.platform not in ('darwin', 'linux'):
                raise ValueError(
                    'LAN-Server über macOS oder Linux einrichten. Windows unterstützt den lokalen Server.'
                )
        if not (1024 <= args.port <= 65535) or (args.lan and args.port == 18098):
            raise ValueError('Freien HTTPS-Port zwischen 1024 und 65535 wählen.')
        with socket.socket() as test:
            test.bind((address, args.port))
        print('Erzeuge Passwörter und private TLS-Zertifikate …', flush=True)
        certificates(root, address, args.port, subnet, args.hostname or '')
        save(local / '.quickstart', b'1')
    elif args.lan or args.hostname or args.port != 8098:
        raise ValueError('Netzwerkparameter gelten nur für die Erstinstallation.')
    env = config(root)
    if any(not (local / k).is_file() for k in TLS):
        raise ValueError('TLS-Dateien unvollständig. Bitte Originalkonfiguration wiederherstellen.')
    if args.renew:
        if not all((local / k).is_file() for k in CA_FILES):
            raise ValueError('Private CA fehlt. Keine Änderungen durchgeführt.')
        certificates(root, env['BIND_IP'], env['PORT'], env['LAN'], env.get('PASSKEY_HOST', ''), True)
    releases = local / 'releases'
    release = releases / args.version
    if not release.is_dir():
        releases.mkdir(mode=0o700, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=releases) as work:
            tmp = Path(work) / 'app'
            shutil.copytree(
                SOURCE,
                tmp,
                copy_function=shutil.copyfile,
                ignore=shutil.ignore_patterns(
                    '.git',
                    '.env',
                    '.env.*',
                    '.local',
                    '*.key',
                    '*.crt',
                    '*.pem',
                    'collector.zip',
                    'backups',
                    'node_modules',
                    'dist',
                    '__pycache__',
                    '.venv',
                ),
            )
            tmp.rename(release)

    def compose(*cmd, **options):
        return docker(
            'compose',
            '--project-name',
            project,
            '--env-file',
            str(root / '.env'),
            '-f',
            'compose.yaml',
            *cmd,
            cwd=release,
            **options,
        )

    same = current.exists() and current.read_text().strip() == args.version
    url = build_collector.address((root / '.env').read_text(encoding='utf-8'))
    if same and not args.renew:
        try:
            health(url, local / 'ca.crt')
            print('Bereits aktuell.', url)
            return
        except (OSError, ValueError):
            print('Starte vorhandene Installation erneut.')
    print('Baue Dashboard und Server …', flush=True)
    docker('build', '--output', 'type=local,dest=ui/dist', '-f', 'scripts/Dockerfile.ui', 'ui', cwd=release)
    build_collector.build(release, root)
    compose('build', 'web', 'backup')
    if db_present and not fresh:
        compose('up', '--no-recreate', '-d', '--wait', 'db')
        if not same:
            # A failed first run can leave an empty cluster with no application schema.
            tables = compose(
                'exec',
                '-T',
                'db',
                'psql',
                '-U',
                'monitor',
                '-Atc',
                "SELECT count(*) FROM pg_tables WHERE schemaname='public'",
            ).strip()
            if tables != b'0':
                backup(root, compose)
            elif current.exists() or args.existing:
                raise ValueError('Unerwartet leere Datenbank. Update abgebrochen.')
    else:
        compose('up', '-d', '--wait', 'db')
    relay = (
        sys.platform == 'darwin'
        and env['BIND_IP'] != '127.0.0.1'
        and (not args.existing or env.get('RELAY_DIR'))
    )
    if env['BIND_IP'] == '127.0.0.1' or relay:
        gateway = (
            docker(
                'network', 'inspect', project + '_default', '--format', '{{(index .IPAM.Config 0).Gateway}}'
            )
            .decode()
            .strip()
        )
        gateway = str(ipaddress.IPv4Address(gateway))
        if env.get('GATEWAY') != gateway or (relay and 'PUBLISH_IP' not in env):
            text = (root / '.env').read_text(encoding='utf-8')
            text = (
                re.sub('^GATEWAY=.*\n?', '', text, flags=re.MULTILINE).rstrip()
                + '\nGATEWAY='
                + gateway
                + '\n'
            )
            if relay and 'PUBLISH_IP' not in env:
                text += 'PUBLISH_IP=127.0.0.1\nPUBLISH_PORT=18098\n'
            save(root / '.env', text.encode('utf-8'))
    if relay:
        subprocess.run(
            [
                sys.executable,
                str(release / 'scripts/mac-relay.py'),
                '--config',
                str(root),
                *(['--update'] if env.get('RELAY_DIR') else []),
            ],
            check=True,
        )
    compose('run', '--rm', '-T', 'prepare', data=pack({k: (local / k).read_bytes() for k in TLS}))
    compose('up', '-d', '--wait', '--no-build', 'db', 'web', 'backup')
    if args.renew:
        compose('restart', 'web')
        compose('up', '-d', '--wait', '--no-build', 'web')
    health(url, local / 'ca.crt')
    save(current, args.version.encode('ascii'))
    print('Codex Monitor bereit:', url)
    print('Passwort unter DASHBOARD_PASSWORD in', root / '.env')
    print('Das CA-Zertifikat liegt in', local / 'ca.crt')


def arguments(argv):
    parser = argparse.ArgumentParser(description='Codex Monitor installieren oder aktualisieren')
    parser.add_argument('version', help=argparse.SUPPRESS)
    parser.add_argument(
        '--update', action='store_true', help='Nur eine vorhandene Installation aktualisieren'
    )
    server_options = parser.add_argument_group('Server')
    server_options.add_argument(
        '--local', action='store_true', help='Bei Erstinstallation nur lokale Agenten anbinden, inklusive Codex-Werkzeugnamen'
    )
    server_options.add_argument('--port', type=int, default=8098)
    server_options.add_argument(
        '--lan', metavar='IP/PREFIX', help='Private Adresse mit Netzpräfix für den LAN-Zugriff'
    )
    server_options.add_argument('--hostname', help='Optionaler DNS-Name für Passkeys')
    server_options.add_argument(
        '--existing', type=Path, help='Bestehender manueller Projektordner mit .env'
    )
    server_options.add_argument(
        '--renew', action='store_true', help='Serverzertifikat mit vorhandener CA erneuern'
    )
    clients = parser.add_argument_group('Datenquelle')
    clients.add_argument(
        '--collector', nargs='?', const='', metavar='URL', help='Gerät koppeln oder Collector aktualisieren'
    )
    clients.add_argument('--fingerprint', help='CA SHA-256 vom vertrauenswürdigen Dashboard')
    clients.add_argument('--name', help='Angezeigter Gerätename')
    clients.add_argument('--auto', action='store_true', help='Automatischen Abgleich einrichten')
    args = parser.parse_args(argv)
    if not re.fullmatch('[a-f0-9]{40}', args.version):
        parser.error('Bitte den GitHub-Installer verwenden.')
    if args.collector is None and (args.name or args.fingerprint or args.auto):
        parser.error('Bitte --collector angeben.')
    if args.collector is not None and (
        args.local or args.lan or args.existing or args.hostname or args.renew or args.port != 8098
    ):
        parser.error('Server und Collector getrennt installieren.')
    return args


def main():
    os.umask(0o077)
    args = arguments(sys.argv[1:])
    if args.collector is not None:
        from scripts.connect import install

        private_dir(STATE)
        with lock(STATE):
            install(args, STATE, SOURCE)
        return
    if args.existing:
        root = args.existing.expanduser().resolve()
        if not (root / '.env').is_file() or not (root / 'compose.yaml').is_file():
            raise ValueError('Kein bestehendes Codex-Monitor-Projekt an diesem Ort.')
    else:
        private_dir(STATE)
        root = STATE / 'server'
        private_dir(root)
    with lock(root):
        new_local = args.local and not (root / '.env').exists()
        server(args, root)
        if args.local or (root / '.local' / '.local-collector').is_file():
            from scripts.connect import local_install

            private_dir(STATE)
            local_install(args, STATE, SOURCE, root)
            if new_local:
                from scripts.local_only import activate
                activate(root, STATE)
                print('Lokaler Modus aktiv. Quellen unter Einstellungen → Agenten verwalten.')


if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError:
        sys.exit('Einrichtung fehlgeschlagen. Docker, freien Speicher und die obigen Meldungen prüfen.')
    except (OSError, ValueError, KeyError, http.client.HTTPException) as error:
        sys.exit('Codex Monitor · ' + str(error))
