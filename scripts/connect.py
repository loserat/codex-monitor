"""Install an unprivileged data source using the server CA fingerprint shown in Devices."""

import getpass
import hashlib
import http.client
import json
import os
import plistlib
import re
import socket
import ssl
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

from collector import main as collector
from scripts.quickstart import health, save


def fetch_ca(url, fingerprint):
    if not re.fullmatch(r'https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?', url):
        raise ValueError('Nur HTTPS-Serveradresse mit optionalem Port verwenden.')
    target = urlsplit(url)
    pin = (fingerprint or '').replace(':', '').lower()
    if not re.fullmatch('[a-f0-9]{64}', pin):
        raise ValueError('CA-Fingerabdruck aus „Geräte“ fehlt oder ist unvollständig.')
    # Nothing confidential is transmitted until the out-of-band pin has been verified.
    conn = http.client.HTTPSConnection(
        target.hostname, target.port, timeout=10, context=ssl._create_unverified_context()
    )
    try:
        conn.request('GET', '/ca.crt')
        response = conn.getresponse()
        pem = response.read(16384).decode('ascii').strip()
        if response.status != 200 or not re.fullmatch(
            r'-----BEGIN CERTIFICATE-----\s+[A-Za-z0-9+/=\s]+-----END CERTIFICATE-----', pem
        ):
            raise ValueError('Kein eindeutiges CA-Zertifikat empfangen.')
    finally:
        conn.close()
    der = ssl.PEM_cert_to_DER_cert(pem)
    if hashlib.sha256(der).hexdigest() != pin:
        raise ValueError('CA-Fingerabdruck stimmt nicht. Keine Kopplung durchgeführt.')
    return ssl.DER_cert_to_PEM_cert(der).encode('ascii')


def autostart(state, script):
    if sys.platform == 'darwin':
        agent = collector.agent_spec(state, script)
        path = Path.home() / 'Library/LaunchAgents' / (agent['Label'] + '.plist')
        path.parent.mkdir(parents=True, exist_ok=True)
        domain = 'gui/' + str(os.getuid())
        job = domain + '/' + agent['Label']
        if path.is_symlink():
            raise ValueError('Verknüpfung am Zielort. Keine Änderung.')
        previous = path.read_bytes() if path.exists() else None
        if previous:
            older = plistlib.loads(previous)
            args = agent['ProgramArguments']
            legacy = args[:1] + args[3:-1] + ['sync']
            if (older.get('Label') != agent['Label'] or
                    older.get('ProgramArguments') not in (args, args[:-1] + ['sync'], legacy)):
                raise ValueError('Anderer LaunchAgent vorhanden. Keine Änderung.')
            # Retain the user's PATH and restrictions when migrating a one-shot job.
            older['ProgramArguments'] = args
            agent = older
        loaded = subprocess.run(['launchctl', 'print', job], check=False, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL).returncode == 0
        if loaded:
            if not previous:
                raise ValueError('Anderer LaunchAgent aktiv. Keine Änderung.')
            subprocess.run(['launchctl', 'bootout', job], check=True)
        try:
            save(path, plistlib.dumps(agent))
            subprocess.run(['launchctl', 'bootstrap', domain, str(path)], check=True)
        except (OSError, subprocess.CalledProcessError):
            if previous:
                save(path, previous)
                if loaded:
                    subprocess.run(['launchctl', 'bootstrap', domain, str(path)], check=False)
            raise
    elif sys.platform == 'win32':
        # No password or elevated account. Run only for this interactive user.
        pythonw = Path(sys.executable).with_name('pythonw.exe')
        if not pythonw.is_file():
            raise ValueError('pythonw.exe fehlt für den automatischen Abgleich.')
        cmd = subprocess.list2cmdline(
            [str(pythonw), '-I', '-B', str(script), '--state', str(state), 'sync']
        )
        subprocess.run(
            [
                'schtasks.exe',
                '/Create',
                '/SC',
                'MINUTE',
                '/MO',
                '2',
                '/TN',
                'Codex Monitor Collector',
                '/TR',
                cmd,
                '/IT',
            ],
            input=b'N\n',
            check=True,
        )
    elif sys.platform.startswith('linux'):
        folder = Path.home() / '.config/systemd/user'
        folder.mkdir(parents=True, exist_ok=True)
        unit = folder / 'codex-monitor-collector.service'

        def quote(value):
            if any(c in str(value) for c in '\n\r'):
                raise ValueError('Ungültiger Pfad für systemd.')
            return json.dumps(str(value), ensure_ascii=False).replace('%', '%%').replace('$', '$$')

        cmd = ' '.join(map(quote, [sys.executable, '-I', '-B', script, '--state', state, 'sync']))
        timer = unit.with_suffix('.timer')
        files = {
            unit: '[Unit]\nDescription=Codex Monitor Collector\n[Service]\nType=oneshot\nExecStart='
            + cmd
            + '\n',
            timer: '[Timer]\nOnStartupSec=90s\nOnUnitInactiveSec=90s\nAccuracySec=5s\n[Install]\nWantedBy=timers.target\n',
        }
        for path, body in files.items():
            if path.exists() and path.read_text() != body:
                raise ValueError('Andere systemd-Konfiguration vorhanden. Keine Änderung.')
        for path, body in files.items():
            if not path.exists():
                with path.open('x') as out:
                    out.write(body)
        subprocess.run(['systemctl', '--user', 'daemon-reload'], check=True)
        subprocess.run(['systemctl', '--user', 'enable', '--now', timer.name], check=True)
    else:
        raise ValueError('Bitte den Collector mit „watch“ manuell starten.')


def local_code(url, ca, password):
    """Use the verified local API just once, without printing a password or an enrollment code."""
    import http.cookiejar
    import urllib.request

    client = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(ca))),
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
    )

    def request(endpoint, body):
        req = urllib.request.Request(
            url + '/api/' + endpoint,
            data=json.dumps(body).encode(),
            headers={'X-Monitor': '1', 'Content-Type': 'application/json'},
        )
        with client.open(req, timeout=15) as result:
            return json.load(result)

    request('login', {'password': password})
    try:
        return request('code', {})['code']
    finally:
        request('logout', {})


def local_install(args, state, source, root):
    from scripts import build_collector
    from scripts.quickstart import config, lock

    binding = root / '.local' / '.local-collector'
    if not args.local and not binding.is_file():
        return
    with lock(state):
        url = build_collector.address((root / '.env').read_text(encoding='utf-8'))
        pem = (root / '.local' / 'ca.crt').read_text(encoding='ascii')
        args.fingerprint = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()
        args.collector = url
        args.auto = not binding.exists()

        def issue():
            return local_code(url, root / '.local' / 'ca.crt', config(root)['DASHBOARD_PASSWORD'])

        install(args, state, source, issue)
        save(binding, b'1')


def prompt():
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        try:
            return getpass.getpass('Einmalcode (8 Ziffern): ').strip()
        except (getpass.GetPassWarning, EOFError):
            raise ValueError(
                'Bitte im interaktiven Terminal starten. Keine sichtbare Code-Eingabe erlaubt.'
            ) from None


def install(args, state, source, issue=None):
    config = state / 'device.json'
    script = state / 'main.py'
    ca = state / 'ca.crt'
    marker = state / '.collector-version'
    if any(p.is_symlink() for p in (config, script, ca, marker, state / 'queue.sqlite')):
        raise ValueError('Verknüpfungen im Zielordner. Bitte die Installation prüfen.')
    if config.exists():
        if not marker.exists() or not script.exists():
            raise ValueError(
                'Manuell installierter Collector vorhanden. Gerätezugang bleibt erhalten. Siehe COLLECTOR-SETUP.md.'
            )
        cfg = json.loads(config.read_text(encoding='utf-8'))
        if args.collector and args.collector.rstrip('/') != cfg['url']:
            raise ValueError('Bereits mit einem anderen Monitor verbunden.')
        if args.fingerprint:
            fingerprint = hashlib.sha256(ssl.PEM_cert_to_DER_cert(ca.read_text())).hexdigest()
            if fingerprint != args.fingerprint.replace(':', '').lower():
                raise ValueError('Der Fingerabdruck weicht von der vorhandenen Kopplung ab.')
        print('Vorhandener Gerätezugang bleibt erhalten.')
    else:
        if args.update or not args.collector or (state / 'queue.sqlite').exists() or script.exists():
            raise ValueError('Keine passende Kopplung gefunden. Bitte den Befehl aus „Geräte“ verwenden.')
        url = args.collector.rstrip('/')
        pem = fetch_ca(url, args.fingerprint)
        if ca.exists() and ca.read_bytes() != pem:
            raise ValueError('Eine andere lokale CA ist bereits vorhanden.')
        save(ca, pem)
        health(url, ca)
        name = args.name or socket.gethostname().split('.')[0]
        if not name.isprintable() or not name.strip() or len(name) > 100:
            raise ValueError('Ungültiger Gerätename.')
        print('Sende Verbrauch und Projektmetadaten an', url, 'als', name)
        print('Keine Chattitel, Nachrichten oder Quelltexte.')
        if not issue:
            print('Code unter „Geräte“ erzeugen.')
        code = issue() if issue else prompt()
        if not re.fullmatch('[0-9]{8}', code):
            raise ValueError('Einmalcode muss acht Ziffern enthalten.')
        cfg = {'url': url, 'ca': str(ca)}
        cfg['token'] = collector.post(cfg, 'pair', {'name': name, 'code': code})['token']
        with config.open('x', encoding='utf-8') as out:
            json.dump(cfg, out)
    save(script, (source / 'collector/main.py').read_bytes())
    save(marker, args.version.encode('ascii'))
    command = [sys.executable, '-I', '-B', str(script), '--state', str(state), 'sync']
    print('Collector installiert. Starte ersten Abgleich …', flush=True)
    subprocess.run(command, check=True)
    updating_job = (args.update and sys.platform == 'darwin' and
                    (Path.home() / 'Library/LaunchAgents/local.codex-monitor.collector.plist').is_file())
    if args.auto or updating_job:
        try:
            autostart(state, script)
            print('Automatischer Abgleich eingerichtet.')
        except (OSError, ValueError, subprocess.CalledProcessError):
            sys.exit(
                'Kopplung erfolgreich. Autostart nicht bestätigt. Manueller Abgleich siehe COLLECTOR-SETUP.md.'
            )
    print('Collector bereit. Den letzten Kontakt findest du unter „Geräte“.')
