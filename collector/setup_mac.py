"""Interactive installation for a single macOS login. No elevated privileges."""
from contextlib import closing
import fcntl
import getpass
import hashlib
import http.client
import importlib.util
import json
import os
from pathlib import Path
import plistlib
import re
import sqlite3
import ssl
import subprocess
import sys
from urllib.parse import urlsplit


class SetupError(Exception):
    pass


def load_collector(folder):
    # Isolated Python deliberately excludes Downloads from module lookup.
    spec = importlib.util.spec_from_file_location('monitor_collector', folder / 'main.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def launchctl(*args):
    return subprocess.run(['/bin/launchctl', *args], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


def verify(folder):
    url = (folder / 'server.txt').read_text('ascii').strip()
    if not re.fullmatch(r'https://[0-9.]+:[0-9]+', url) or not urlsplit(url).port:
        raise SetupError('Serveradresse ungültig. Bitte ein neues Paket vom Mac mini holen.')
    pem = (folder / 'ca.crt').read_text('ascii').strip()
    if not re.fullmatch(r'-----BEGIN CERTIFICATE-----\s+[A-Za-z0-9+/=\s]+-----END CERTIFICATE-----', pem):
        raise SetupError('CA-Datei ungültig. Die Kopplung wurde abgebrochen.')
    ssl.create_default_context(cadata=pem)
    fingerprint = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).digest().hex(':').upper()
    print('Server', url)
    print('CA SHA-256', fingerprint)
    print('Die Einrichtung sendet lokale Nutzungs- und Projektmetadaten an diesen Server.')
    print('Chattexte und Titel bleiben lokal. Der Collector startet bei der Anmeldung und läuft alle 90 Sekunden.')
    if input('Stimmen Adresse und CA-Fingerabdruck mit dem Mac mini überein? [ja/Nein] ').strip().lower() != 'ja':
        raise SetupError('Vorgang abgebrochen.')
    return url


def pair(collector, config, url):
    name = input('Gerätename [MacBook Pro] ').strip() or 'MacBook Pro'
    if len(name) > 100 or not name.isprintable():
        raise SetupError('Gerätename ungültig. Maximal 100 sichtbare Zeichen verwenden.')
    print('Im Dashboard unter „Geräte“ auf „Einrichtungscode erzeugen“ klicken.')
    code = getpass.getpass('Einmaliger Code (8 Ziffern, Eingabe bleibt unsichtbar) ').strip()
    if not re.fullmatch('[0-9]{8}', code):
        raise SetupError('Erwartet werden genau acht Ziffern. Einrichtung erneut öffnen.')
    cfg = {'url': url, 'ca': str(config.parent / 'ca.crt')}
    try:
        answer = collector.post(cfg, 'pair', {'name': name, 'code': code})
    except OSError as exc:
        if str(exc) == 'HTTP 401':
            raise SetupError('Code ungültig, verbraucht oder abgelaufen. Einen neuen Code erzeugen und erneut starten.')
        raise
    if not isinstance(answer, dict) or not isinstance(answer.get('token'), str) or not answer['token']:
        raise SetupError('Keine gültige Kopplungsbestätigung. Bitte den Gerätestatus am Mac mini prüfen.')
    cfg['token'] = answer['token']
    with config.open('x') as out:
        json.dump(cfg, out)
    print('Kopplung bestätigt. Der Gerätezugang ist lokal gespeichert.')


def install(folder, home):
    state = home / '.codex-monitor'
    config = state / 'device.json'
    script = state / 'main.py'
    agent = home / 'Library/LaunchAgents/local.codex-monitor.collector.plist'
    if state.is_symlink() or agent.is_symlink() or any((state / n).is_symlink() for n in
            ('main.py', 'device.json', 'ca.crt', 'queue.sqlite', 'collector.log')):
        raise SetupError('Verknüpfungen im Installationsziel erkannt. Bitte den Zielordner prüfen.')
    if agent.exists() and not config.exists():
        raise SetupError('Ein LaunchAgent ist bereits vorhanden. Bitte die vorhandene Einrichtung prüfen.')
    if not config.exists() and (state / 'queue.sqlite').exists():
        raise SetupError('Lokaler Puffer ohne Gerätezugang gefunden. Bitte die ursprüngliche Konfiguration prüfen.')
    service = f'gui/{os.getuid()}/local.codex-monitor.collector'
    if launchctl('print', service):
        if not config.exists():
            raise SetupError('Der Dienst ist bereits geladen. Bitte die vorhandene Einrichtung prüfen.')
        print('Der Collector ist bereits eingerichtet. Letzten Kontakt unter „Geräte“ prüfen.')
        return
    url = verify(folder)
    collector = load_collector(folder)
    with closing(sqlite3.connect(':memory:')) as check:
        check.execute("SELECT json_set('{}','$.a',1)")
    state.mkdir(mode=0o700, exist_ok=True)
    if state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
        raise SetupError('Der Ordner ~/.codex-monitor muss dir gehören und nur für dich zugänglich sein (Modus 700).')
    # A second double-click must not redeem another code while the first is running.
    with os.fdopen(os.open(state / '.setup.lock', os.O_WRONLY | os.O_CREAT |
                          os.O_NOFOLLOW, 0o600), 'w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SetupError('Die Einrichtung läuft schon in einem anderen Fenster.')
        spec = collector.agent_spec(state, script)
        if agent.exists() and plistlib.loads(agent.read_bytes()) != spec:
            raise SetupError('Eine andere Agentenkonfiguration ist vorhanden. Keine Änderung durchgeführt.')
        if config.exists():
            cfg = json.loads(config.read_text())
            if cfg.get('url') != url or cfg.get('ca') != str(state / 'ca.crt') or not cfg.get('token'):
                raise SetupError('Anderer Gerätezugang vorhanden. Der Collector wird nicht erneut gekoppelt.')
        for name in ('main.py', 'ca.crt'):
            source = (folder / name).read_bytes()
            target = state / name
            if target.exists():
                if target.read_bytes() != source:
                    raise SetupError(f'{name} weicht ab. Bitte die bestehende Installation manuell prüfen.')
            else:
                with target.open('xb') as out:
                    out.write(source)
        if not config.exists():
            pair(collector, config, url)
            cfg = json.loads(config.read_text())
        else:
            print('Vorhandener Gerätezugang wird weiterverwendet.')
        print('Protokolle werden gelesen und synchronisiert …')
        source = Path(os.environ.get('CODEX_HOME', str(home / '.codex'))).expanduser()
        with closing(sqlite3.connect(state / 'queue.sqlite', timeout=30)) as db:
            quality = collector.scan(db, source)
            sent = collector.flush(db, cfg, quality)
        print(f"Bestätigte Übertragung · {sent['events']} Ereignisse · {sent['limits']} Limitmessungen")
        if quality.get('zstd fehlt'):
            print('Komprimierte Archive fehlen. Mit zstd oder Python 3.14 mit Zstandard werden sie nachgeladen.')
        if not quality.get('Dateien'):
            print('Keine lesbaren Codex-Protokolle gefunden. Codex starten und den Datenordner prüfen.')
        if quality.get('Fehler') or quality.get('Lesefehler'):
            print('Einzelne Datensätze konnten nicht gelesen werden. Siehe „Geräte“ im Dashboard.')
        agent.parent.mkdir(exist_ok=True, parents=True)
        if not agent.exists():
            with agent.open('xb') as out:
                plistlib.dump(spec, out)
        if not launchctl('print', service):
            launchctl('bootstrap', f'gui/{os.getuid()}', str(agent))
        if not launchctl('print', service):
            raise SetupError('Import abgeschlossen. Der Autostart ist noch inaktiv. Anmeldung und Anmeldeobjekte prüfen.')
        print('Fertig. Automatische Synchronisierung ist aktiv. Im Dashboard „Geräte“ und „Projekte“ öffnen.')


def main():
    if sys.platform != 'darwin' or os.getuid() == 0:
        raise SetupError('Bitte unter macOS im eigenen Benutzerkonto ohne sudo starten.')
    if not sys.stdin.isatty():
        raise SetupError('Die Einrichtung benötigt ein interaktives Terminal.')
    install(Path(__file__).resolve().parent, Path.home())


if __name__ == '__main__':
    os.umask(0o077)
    try:
        main()
    except SetupError as exc:
        sys.exit(str(exc))
    except (KeyboardInterrupt, EOFError):
        sys.exit('Einrichtung abgebrochen.')
    except ssl.SSLError:
        sys.exit('Zertifikat nicht bestätigt. Bitte Serveradresse, Gültigkeit und CA prüfen.')
    except sqlite3.Error:
        sys.exit('SQLite-Fehler. Speicherplatz, SQLite mit JSON-Unterstützung und lokalen Puffer prüfen.')
    except (ValueError, KeyError, AttributeError, plistlib.InvalidFileException):
        sys.exit('Unlesbare Konfiguration. Installationspaket und vorhandene Einrichtung prüfen.')
    except (OSError, http.client.HTTPException) as exc:
        if str(exc) == 'HTTP 401':
            sys.exit('Gerätezugang ungültig oder widerrufen. Bitte unter „Geräte“ prüfen.')
        if str(exc) == 'HTTP 429':
            sys.exit('Zu viele Versuche. Eine Minute warten und die Einrichtung erneut öffnen.')
        if isinstance(exc, (FileNotFoundError, PermissionError)):
            sys.exit('Datei fehlt oder Zugriff verweigert. ZIP vollständig entpacken und Zugriffsrechte prüfen.')
        sys.exit('Einrichtung unterbrochen. Lokales Netz, Server und Speicherplatz prüfen. '
                 'Dann die Einrichtung erneut öffnen. Gespeicherte Kopplung bleibt erhalten.')
