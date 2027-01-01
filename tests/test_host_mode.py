"""Metadata-only unit tests. No Docker process, real database or paired device."""
from contextlib import nullcontext
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

import host_mode
from scripts import local_only


def digest(text):
    return sha256(text.encode()).hexdigest()


TOKEN = 'synthetic-device-token'
EMPTY = dict(devices=0, events=0, agent_reports=0, projects=0, pairing=0)


class Activation(unittest.TestCase):
    def setUp(self):
        self.conn = Mock()
        self.conn.transaction.return_value = nullcontext()
        self.host = Mock()
        self.host.fetchall.return_value = [{'id': 'mine'}]
        self.binding = Mock()
        self.binding.fetchone.return_value = None
        self.others = Mock()
        self.others.fetchone.return_value = {'exists': True}
        self.start = [None, self.host, self.binding, self.others]

    def test_refuse_unverified_host(self):
        with self.assertRaises(ValueError):
            host_mode.activate(self.conn, TOKEN, purge=True)
        self.conn.execute.assert_not_called()
        for matches in ([], [{'id': 'mine'}, {'id': 'other'}]):
            self.host.fetchall.return_value = matches
            self.conn.execute.side_effect = self.start[:2]
            with self.assertRaises(ValueError):
                host_mode.activate(self.conn, digest(TOKEN), purge=True)

    def test_explicit_deletion_required(self):
        self.conn.execute.side_effect = self.start
        with self.assertRaisesRegex(ValueError, '--purge'):
            host_mode.activate(self.conn, digest(TOKEN))
        with self.assertRaises(ValueError):
            host_mode.activate(self.conn, digest(TOKEN), purge='yes')
        self.assertEqual(self.conn.execute.call_count, 4)

    def test_cannot_rebind_even_with_purge(self):
        self.binding.fetchone.return_value = {'value': {'device_id': 'other'}}
        self.conn.execute.side_effect = self.start[:3]
        with self.assertRaises(ValueError):
            host_mode.activate(self.conn, digest(TOKEN), purge=True)

    def test_same_host_keeps_settings(self):
        self.binding.fetchone.return_value = {'value': {'device_id': 'mine', 'enabled': {'claude': True}}}
        self.others.fetchone.return_value = None
        self.conn.execute.side_effect = self.start + [Mock(rowcount=1)]
        counts = host_mode.activate(self.conn, digest(TOKEN))
        self.assertEqual(counts, dict(EMPTY, pairing=1))
        self.conn.execute.assert_called_with('DELETE FROM pairing')

    def test_purge_removes_only_device_scoped_keys(self):
        settings = Mock()
        settings.fetchone.return_value = {
            'projects': {key: {} for key in ('shared', digest('mine:shared'), digest('other:shared'))}
        }
        paths = [{'device': 'other', 'path': 'shared'}, {'device': 'other', 'path': 'unmapped'}]
        self.conn.execute.side_effect = self.start + [
            settings, paths, None, Mock(rowcount=5), Mock(rowcount=2), Mock(rowcount=1), Mock(rowcount=3), None,
        ]
        counts = host_mode.activate(self.conn, digest(TOKEN), purge=True, hermes=True)
        self.assertEqual(counts, dict(devices=1, events=5, agent_reports=2, projects=1, pairing=3))
        queries = self.conn.execute.call_args_list
        self.assertEqual(queries[6].args[1], ([digest('other:shared')],))
        self.assertEqual(json.loads(queries[-1].args[1][0]), {
            'device_id': 'mine',
            'enabled': {'codex': True, 'hermes': True, 'claude': False},
            'available': {'codex': False, 'hermes': False, 'claude': False},
        })


class LocalCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.state = Path(temp.name)
        self.root = self.state / 'server'
        self.root.mkdir()
        (self.root / '.env').touch()
        self.config = self.state / 'device.json'
        self.config.write_text(json.dumps({'token': TOKEN}))
        self.marker = self.state / 'local.enabled'
        docker = patch.object(local_only, 'docker', return_value=json.dumps(EMPTY).encode())
        self.docker = docker.start()
        self.addCleanup(docker.stop)

    def test_digest_only_in_stdin(self):
        (self.root / 'compose.yaml').touch()
        (self.state / 'agents.enabled').touch()
        self.assertEqual(local_only.activate(self.root, self.state), EMPTY)
        self.docker.assert_called_once_with(
            'compose', 'exec', '-T', 'web', 'python', '-m', 'host_mode', '--hermes',
            cwd=self.root, data=(digest(TOKEN) + '\n').encode(),
        )
        self.assertEqual(self.marker.read_bytes(), b'1')

    def test_quickstart_and_explicit_purge(self):
        local = self.root / '.local'
        version = 'a' * 40
        compose = local / 'releases' / version / 'compose.yaml'
        compose.parent.mkdir(parents=True)
        compose.touch()
        (local / '.installed').write_text(version)
        (self.state / 'claude.enabled').touch()
        local_only.activate(self.root, self.state, purge=True)
        self.assertEqual(self.docker.call_args.args, (
            'compose', '--project-name', local_only.PROJECT, '--env-file', str(self.root / '.env'),
            '-f', str(compose), 'exec', '-T', 'web', 'python', '-m', 'host_mode', '--purge', '--claude',
        ))

    def test_no_marker_on_error(self):
        (self.root / 'compose.yaml').touch()
        self.docker.side_effect = [subprocess.CalledProcessError(1, ['docker']), b'{}', b'bad']
        for _ in range(3):
            with self.assertRaises(ValueError):
                local_only.activate(self.root, self.state)
            self.assertFalse(self.marker.exists())

    def test_reject_symlink_before_invocation(self):
        (self.root / 'compose.yaml').touch()
        self.marker.symlink_to(self.config)
        with self.assertRaises(ValueError):
            local_only.activate(self.root, self.state, purge=True)
        self.docker.assert_not_called()


if __name__ == '__main__':
    unittest.main()
