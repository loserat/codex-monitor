"""No Docker, real credentials, autostart, or internet required."""

import io
import json
import plistlib
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import install
from scripts import connect
from scripts import quickstart as q

VERSION = 'a' * 40


class Installation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def archive(self, name, version=VERSION):
        data = io.BytesIO()
        with zipfile.ZipFile(data, 'w') as archive:
            archive.comment = version.encode()
            archive.writestr(name, 'text')
        return data.getvalue()

    def test_bind_only_new_local_server(self):
        state = self.root / 'state'
        with patch.object(q, 'STATE', state), patch.object(q, 'server'), \
                patch.object(connect, 'local_install'), patch('scripts.local_only.activate') as bind, \
                patch.object(q.sys, 'argv', ['quickstart.py', VERSION, '--local']):
            q.main()
            bind.assert_called_once_with(state / 'server', state)
            (state / 'server' / '.env').touch()
            q.main()
            bind.assert_called_once()

    def test_extract(self):
        self.assertEqual(
            install.extract(self.archive('codex-monitor-main/ui/index.html'), self.root), VERSION
        )
        self.assertEqual((self.root / 'ui/index.html').read_text(), 'text')

    def test_paths_and_version(self):
        for suffix in ('../escape', '../.env', 'D:/escape', '..\\escape', '/test'):
            with self.assertRaises(ValueError):
                install.extract(self.archive('codex-monitor-main/' + suffix), self.root)
        with self.assertRaises(ValueError):
            install.extract(self.archive('codex-monitor-main/README.md', 'invalid'), self.root)

    def test_mutually_exclusive(self):
        with patch('sys.stderr', io.StringIO()), self.assertRaises(SystemExit):
            q.arguments([VERSION, '--local', '--collector', 'https://example.invalid'])

    def test_migrate_collector_job(self):
        state = self.root / 'state'
        script = state / 'main.py'
        spec = connect.collector.agent_spec(state, script)
        path = self.root / 'Library/LaunchAgents' / (spec['Label'] + '.plist')
        path.parent.mkdir(parents=True)
        spec['ProgramArguments'][-1] = 'sync'
        spec['EnvironmentVariables'] = {'PATH':'/usr/bin'}
        path.write_bytes(plistlib.dumps(spec))
        with (patch.object(connect.sys, 'platform', 'darwin'), patch.object(Path, 'home', return_value=self.root),
              patch.object(connect.subprocess, 'run') as run):
            run.return_value.returncode = 0
            connect.autostart(state, script)
            updated = plistlib.loads(path.read_bytes())
            self.assertEqual(updated['ProgramArguments'][-1], 'watch')
            self.assertEqual(updated['EnvironmentVariables'], spec['EnvironmentVariables'])
            self.assertEqual([x.args[0][1] for x in run.call_args_list], ['print','bootout','bootstrap'])
            with self.assertRaises(ValueError):
                connect.autostart(state, state / 'other.py')

    def test_existing_database_without_setup(self):
        with patch.object(q, 'docker', side_effect=[b'qa_data\n', b'']), self.assertRaises(ValueError):
            q.validate_owner(self.root, 'qa', False)

    def test_other_project(self):
        (self.root / '.env').touch()
        with (
            patch.object(q, 'docker', side_effect=[b'qa_data\n', b'/different\n']),
            self.assertRaises(ValueError),
        ):
            q.validate_owner(self.root, 'qa', True)
        with patch.object(q, 'docker', side_effect=[b'qa_data\n', str(self.root).encode()]):
            self.assertTrue(q.validate_owner(self.root, 'qa', True))

    def test_missing_database(self):
        (self.root / '.env').touch()
        with patch.object(q, 'docker', return_value=b''), self.assertRaises(ValueError):
            q.validate_owner(self.root, 'qa', True)

    def test_no_first_install_when_update_requested(self):
        with (
            patch.object(q, 'docker', return_value=b''),
            patch.object(q.shutil, 'which', return_value='docker'),
            self.assertRaises(ValueError),
        ):
            q.server(q.arguments([VERSION, '--update']), self.root, 'qa')
        self.assertFalse((self.root / '.env').exists())

    def test_lock(self):
        with q.lock(self.root), self.assertRaises(ValueError), q.lock(self.root):
            self.fail('Concurrent installation')
        self.assertFalse((self.root / '.install-lock').exists())

    def test_no_contact_without_pin(self):
        with patch.object(connect.http.client, 'HTTPSConnection') as conn:
            for origin, pin in [
                ('http://example.invalid', '1' * 64),
                ('https://example.invalid', 'bad'),
                ('https://example.invalid/dir', '2' * 64),
            ]:
                with self.assertRaises(ValueError):
                    connect.fetch_ca(origin, pin)
            conn.assert_not_called()

    def test_no_pair_before_check(self):
        args = q.arguments([VERSION, '--collector', 'https://example.invalid', '--fingerprint', '1' * 64])
        with (
            patch.object(connect, 'fetch_ca', side_effect=ValueError),
            patch.object(connect, 'prompt') as prompt,
        ):
            with self.assertRaises(ValueError):
                connect.install(args, self.root, q.SOURCE)
            prompt.assert_not_called()
        self.assertFalse((self.root / 'device.json').exists())

    def test_keep_manual_device(self):
        device = self.root / 'device.json'
        device.write_text('{}')
        with self.assertRaises(ValueError):
            connect.install(q.arguments([VERSION, '--collector', '--update']), self.root, q.SOURCE)
        self.assertEqual(json.loads(device.read_text()), {})

    def test_no_server_change(self):
        (self.root / 'device.json').write_text(json.dumps({'url': 'https://example.invalid'}))
        (self.root / 'main.py').touch()
        (self.root / '.collector-version').touch()
        with self.assertRaises(ValueError):
            connect.install(
                q.arguments([VERSION, '--collector', 'https://other.invalid']), self.root, q.SOURCE
            )
