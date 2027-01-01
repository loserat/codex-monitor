"""Bind the running web service to this computer's paired collector."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))

from scripts.quickstart import PROJECT, docker, save


def activate(root: Path, state: Path, *, purge=False) -> dict[str, int]:
    """Safe for unattended setup. Deletion requires explicit purge=True."""
    config = state / 'device.json'
    marker = state / 'local.enabled'
    if state.is_symlink() or config.is_symlink() or not config.is_file():
        raise ValueError('Kein gültiger lokaler Gerätezugang vorhanden.')
    if marker.is_symlink() or (marker.exists() and not marker.is_file()):
        raise ValueError('Ungültige lokale Markierungsdatei.')
    try:
        token = json.loads(config.read_text(encoding='utf-8'))['token']
    except (ValueError, KeyError, TypeError):
        raise ValueError('Lokaler Gerätezugang ist unvollständig.') from None
    if not isinstance(token, str) or not token.strip():
        raise ValueError('Lokaler Gerätezugang fehlt.')

    # Quickstart stores the Compose file under its active release, separate
    # from the persistent installation directory and its .env file.
    compose = root / 'compose.yaml'
    installed = root / '.local' / '.installed'
    prefix = ['compose']
    if not compose.is_file() and installed.is_file():
        version = installed.read_text(encoding='ascii').strip()
        if not re.fullmatch('[a-f0-9]{40}', version):
            raise ValueError('Ungültige Serverversion.')
        compose = root / '.local' / 'releases' / version / 'compose.yaml'
        prefix.extend(['--project-name', PROJECT, '--env-file', str(root / '.env'), '-f', str(compose)])
    if not compose.is_file() or not (root / '.env').is_file():
        raise ValueError('Keine lokale Serverinstallation gefunden.')

    flags = ['--purge'] if purge is True else []
    for name, flag in [('agents.enabled', '--hermes'), ('claude.enabled', '--claude')]:
        path = state / name
        if not path.is_symlink() and path.is_file():
            flags.append(flag)
    try:
        result = docker(
            *prefix, 'exec', '-T', 'web', 'python', '-m', 'host_mode', *flags,
            cwd=root, data=(sha256(token.encode()).hexdigest() + '\n').encode('ascii'),
        )
    except subprocess.CalledProcessError:
        raise ValueError('Lokaler Betrieb nicht bestätigt. Bitte die Meldung des Servers prüfen.') from None
    try:
        counts = json.loads(result)
    except ValueError:
        raise ValueError('Ungültige Serverbestätigung.') from None
    if (not isinstance(counts, dict) or set(counts) != {'devices', 'events', 'agent_reports', 'projects', 'pairing'}
            or any(type(n) is not int or n < 0 for n in counts.values())):
        raise ValueError('Unvollständige Serverbestätigung.')
    save(marker, b'1')
    return counts


def main():
    parser = argparse.ArgumentParser(description='Monitor auf den lokalen Collector beschränken.',
                                     allow_abbrev=False)
    parser.add_argument('--purge', action='store_true',
                        help='Andere Geräte samt Messungen, Berichten und Gerätezuordnungen dauerhaft löschen.')
    args = parser.parse_args()
    os.umask(0o077)
    state = Path.home() / '.codex-monitor'
    root = ROOT
    if ROOT.parent.name == 'releases' and ROOT.parent.parent.name == '.local':
        root = ROOT.parents[2]
    try:
        counts = activate(root, state, purge=args.purge)
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
    print('Lokaler Betrieb aktiv. Gelöscht:', json.dumps(counts, sort_keys=True))


if __name__ == '__main__':
    main()
