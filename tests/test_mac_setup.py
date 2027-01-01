"""No device, network, keychain or launchd access. Use a disposable home and test CA."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import plistlib
import shutil
import ssl
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from collector import setup_mac as setup
from scripts import build_collector as package


class MacSetup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        space = tempfile.TemporaryDirectory()
        cls.addClassCleanup(space.cleanup)
        cls.root = Path(space.name)
        source = Path(__file__).resolve().parents[1]
        shutil.copytree(source / 'collector', cls.root / 'collector', ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copyfile(source / 'COLLECTOR-SETUP.md', cls.root / 'COLLECTOR-SETUP.md')
        shutil.copyfile(source / 'COLLECTOR-SETUP.en.md', cls.root / 'COLLECTOR-SETUP.en.md')
        path = cls.root / '.local'
        path.mkdir()
        (cls.root / '.env').write_text('BIND_IP=192.168.10.3\nPORT=8098\nDB_PASSWORD=DO_NOT_INCLUDE\n')
        (cls.root / 'collector/device.json').write_text('DO_NOT_INCLUDE')
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                        '-subj', '/CN=Disposable-Test', '-keyout', str(path / 'ca.key'),
                        '-out', str(path / 'ca.crt')], check=True, stderr=subprocess.DEVNULL)
        cls.archive = cls.root / 'collector.zip'
        cls.files = cls.root / 'Test Package'
        cls.cert = path / 'ca.crt'
        with contextlib.redirect_stdout(io.StringIO()):
            package.build(cls.root)
        with ZipFile(cls.archive) as z:
            z.extractall(cls.files)

    def setUp(self):
        space = tempfile.TemporaryDirectory(dir=self.root)
        self.addCleanup(space.cleanup)
        self.home = Path(space.name)
        self.state = self.home / '.codex-monitor'
        self.agent = self.home / 'Library/LaunchAgents/local.codex-monitor.collector.plist'
        sessions = self.home / '.codex/sessions'
        sessions.mkdir(parents=True)
        (sessions / 'log.jsonl').write_text(json.dumps(dict(type='session_meta',
            timestamp='2026-01-02T03:04:05Z', payload={'id': 'test', 'cwd': 'TestDir'})))
        self.module = setup.load_collector(self.files)
        self.log = io.StringIO()
        redirect = contextlib.redirect_stdout(self.log)
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)
        old = os.umask(0o077)
        self.addCleanup(os.umask, old)
        self.loaded = False
        for p in (patch.dict(os.environ, {'CODEX_HOME': str(sessions.parent)}),
                  patch.object(setup, 'load_collector', return_value=self.module),
                  patch.object(setup, 'launchctl', side_effect=self.launch),
                  patch.object(setup.getpass, 'getpass', return_value='12345678')):
            p.start()
            self.addCleanup(p.stop)
        self.post = self.mock(patch.object(self.module, 'post', side_effect=[
            {'token': 'SECRET_DEVICE_TOKEN'}, {'ok': True}]))

    def mock(self, p):
        self.addCleanup(p.stop)
        return p.start()

    def launch(self, action, *_):
        if action == 'bootstrap':
            self.loaded = True
        return self.loaded

    def install(self, *answers):
        with patch('builtins.input', side_effect=answers):
            setup.install(self.files, self.home)

    def test_artifact(self):
        with ZipFile(self.archive) as z:
            self.assertEqual(set(z.namelist()), {'MacBook einrichten.command', 'main.py', 'setup_mac.py',
                                                 'COLLECTOR-SETUP.md', 'COLLECTOR-SETUP.en.md', 'ca.crt', 'server.txt'})
            self.assertEqual(z.read('server.txt'), b'https://192.168.10.3:8098\n')
            self.assertEqual((z.getinfo('MacBook einrichten.command').external_attr >> 16) & 0o777, 0o755)
            for name in z.namelist():
                self.assertNotIn(b'DO_NOT_INCLUDE', z.read(name))
                self.assertNotIn(b'BEGIN PRIVATE KEY', z.read(name))

    @unittest.skipUnless(shutil.which('ditto'), 'macOS-Archivwerkzeug fehlt')
    def test_macos_unzip(self):
        target = self.home / 'Downloads/Collector Test'
        subprocess.run(['ditto', '-x', '-k', str(self.archive), str(target)], check=True)
        launcher = target / 'MacBook einrichten.command'
        self.assertTrue(os.access(launcher, os.X_OK))
        subprocess.run(['zsh', '-n', str(launcher)], check=True)

    def test_invalid_packages(self):
        for env in ['BIND_IP=192.168.1.1\nPORT=80?password=sensitive', 'BIND_IP=8.8.8.8\nPORT=443']:
            with self.assertRaises(ValueError):
                package.address(env)
        cert = self.cert.read_text()
        try:
            self.cert.write_text(cert + (self.cert.parent / 'ca.key').read_text())
            with self.assertRaises(ValueError):
                package.build(self.root)
        finally:
            self.cert.write_text(cert)

    def test_install_sync_and_repeat(self):
        self.install('ja', '')
        self.assertTrue(self.loaded)
        self.assertEqual(self.post.call_args_list[0].args[1:], ('pair', {'name': 'MacBook Pro', 'code': '12345678'}))
        sync = self.post.call_args_list[1].args
        self.assertEqual(sync[1], 'sync')
        self.assertEqual(sync[2]['events'][0]['project'], 'TestDir')
        self.assertIsNone(sync[2]['events'][0]['title'])
        cfg = self.state / 'device.json'
        self.assertEqual(cfg.stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(cfg.read_text())['ca'], str(self.state / 'ca.crt'))
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o700)
        plist = plistlib.loads(self.agent.read_bytes())
        self.assertEqual(plist['StartInterval'], 90)
        self.assertTrue(plist['RunAtLoad'])
        self.assertIn(str(self.state / 'main.py'), plist['ProgramArguments'])
        self.assertIn('watch', plist['ProgramArguments'])
        self.assertNotIn('--live', plist['ProgramArguments'])
        self.assertNotIn('--titles', plist['ProgramArguments'])
        self.install()
        self.assertEqual(self.post.call_count, 2)
        der = ssl.PEM_cert_to_DER_cert(self.cert.read_text())
        self.assertIn(hashlib.sha256(der).digest().hex(':').upper(), self.log.getvalue())
        for data in (self.agent.read_text(), self.log.getvalue(), cfg.read_text()):
            self.assertNotIn('12345678', data)
        self.assertNotIn('SECRET_DEVICE_TOKEN', self.log.getvalue() + self.agent.read_text())

    def test_reject_unverified_before_state(self):
        with self.assertRaises(setup.SetupError):
            self.install('')
        self.assertFalse(self.state.exists())
        self.post.assert_not_called()

    def test_invalid_code(self):
        with patch.object(setup.getpass, 'getpass', return_value='wrong'):
            with self.assertRaisesRegex(setup.SetupError, 'acht Ziffern'):
                self.install('ja', '')
        self.post.assert_not_called()
        self.post.side_effect = OSError('HTTP 401')
        with self.assertRaisesRegex(setup.SetupError, 'abgelaufen'):
            self.install('ja', '')
        self.assertFalse((self.state / 'device.json').exists())
        self.assertFalse(self.agent.exists())

    def test_resume_offline_keeps_identity(self):
        self.post.side_effect = [{'token': 'saved'}, OSError('offline'), {'ok': True}]
        with self.assertRaises(OSError):
            self.install('ja', '')
        self.assertFalse(self.loaded)
        self.install('ja')
        self.assertTrue(self.loaded)
        self.assertEqual([call.args[1] for call in self.post.call_args_list], ['pair', 'sync', 'sync'])
        self.assertEqual(self.post.call_args_list[1].args, self.post.call_args_list[2].args)

    def test_resume_failed_autostart(self):
        self.post.side_effect = [{'token': 'saved'}, {'ok': True}, {'ok': True}]
        with patch.object(setup, 'launchctl', return_value=False):
            with self.assertRaisesRegex(setup.SetupError, 'Autostart'):
                self.install('ja', '')
        self.install('ja')
        self.assertTrue(self.loaded)
        self.assertEqual([call.args[1] for call in self.post.call_args_list], ['pair', 'sync', 'sync'])

    def test_existing_foreign_config(self):
        self.state.mkdir()
        cfg = self.state / 'device.json'
        cfg.write_text('{"url":"https://other.invalid"}')
        with self.assertRaisesRegex(setup.SetupError, 'Anderer Gerätezugang'):
            self.install('ja')
        self.post.assert_not_called()
        self.assertEqual(cfg.read_text(), '{"url":"https://other.invalid"}')

    def test_double_click_lock(self):
        self.state.mkdir()
        with (self.state / '.setup.lock').open('w') as stream:
            setup.fcntl.flock(stream, setup.fcntl.LOCK_EX)
            with self.assertRaisesRegex(setup.SetupError, 'anderen Fenster'):
                self.install('ja')
        self.post.assert_not_called()


if __name__ == '__main__':
    unittest.main()
