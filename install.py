"""Codex Monitor bootstrap. ASCII only for Windows PowerShell pipelines."""

import io
import re
import stat
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

SOURCE = 'https://codeload.github.com/loserat/codex-monitor/zip/refs/heads/main'


def extract(payload, dest):
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        version = archive.comment.decode('ascii')
        if not re.fullmatch('[0-9a-f]{40}', version):
            raise ValueError('Keine eindeutige GitHub-Version.')
        if sum(item.file_size for item in archive.infolist()) > 64 * 1024**2:
            raise ValueError('Archiv zu gross.')
        for item in archive.infolist():
            parts = item.filename.rstrip('/').split('/')
            if (
                parts[0] != 'codex-monitor-main'
                or any(p in {'', '.', '..'} or any(c in p for c in ':\\') for p in parts)
                or stat.S_ISLNK(item.external_attr >> 16)
            ):
                raise ValueError('Ungueltiger Archivpfad.')
            if item.is_dir():
                continue
            path = dest.joinpath(*parts[1:])
            if not path.resolve().is_relative_to(dest.resolve()):
                raise ValueError('Ungueltiges Ziel.')
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as out:
                out.write(archive.read(item))
        return version


def main():
    if sys.version_info < (3, 11):
        sys.exit('Bitte Python 3.11 oder neuer installieren.')
    print('Codex Monitor | Lade loserat/codex-monitor von GitHub ...', flush=True)
    with urllib.request.urlopen(SOURCE, timeout=60) as response:
        if response.url != SOURCE:
            sys.exit('Unerwartetes Downloadziel.')
        data = response.read(24 * 1024**2)
    with tempfile.TemporaryDirectory(prefix='codex-monitor-') as tmp:
        folder = Path(tmp)
        version = extract(data, folder)
        print('Version', version[:12], flush=True)
        return subprocess.call(
            [sys.executable, '-I', str(folder / 'scripts' / 'quickstart.py'), version, *sys.argv[1:]]
        )


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        sys.exit('GitHub-Download fehlgeschlagen: ' + str(error))
