"""Synthetic MCP metadata, never a user's files or a remote Codex process."""
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from collector import main as c


def row(kind, ordinal, **payload):
    return json.dumps(dict(timestamp='2026-01-01T00:00:00Z', ordinal=ordinal,
                           type=kind, payload=payload)) + '\n'


def call(key, **overrides):
    fields = dict(type='function_call', namespace='mcp__test', name='read', status='completed',
                  call_id=key, arguments='PRIVATE-ARGUMENT')
    return row('response_item', 10, **dict(fields, **overrides))


class CodexMCP(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.queue = sqlite3.connect(':memory:')
        self.addCleanup(self.queue.close)
        self.history = self.root / 'thread_history_1.sqlite'
        self.db = sqlite3.connect(self.history)
        self.addCleanup(self.db.close)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('CREATE TABLE thread_items(thread_id,item_id,item_type,item_json,'
                        'started_at_ms,created_at_ms)')
        self.path = self.root / 'sessions' / 'a.jsonl'
        self.path.parent.mkdir()
        self.header = row('session_meta', 0, id='PRIVATE-THREAD')
        self.config = self.root / 'config.toml'

    def insert(self, key, server='test', tool='read', status='completed', started=12001):
        details = dict(server=server, tool=tool, status=status,
                       arguments='PRIVATE-ARGUMENT', result='PRIVATE-OUTPUT')
        with self.db:
            self.db.execute('INSERT INTO thread_items VALUES (?,?,?,?,?,?)',
                            ('PRIVATE-THREAD', key, 'mcpToolCall', json.dumps(details), started, 20456))

    def snapshot(self):
        result = c.codex_mcp_snapshot(self.root, self.queue)
        self.assertNotIn('PRIVATE-', str(result))
        self.assertNotIn('PRIVATE-', '\n'.join(self.queue.iterdump()))
        return result

    def test_wal_precedence_and_no_raw_identity(self):
        self.path.write_text(self.header + call('PRIVATE-CALL') + call('PRIVATE-CALL'))
        self.insert('PRIVATE-CALL', server='real', status='failed')
        self.insert('PRIVATE-OTHER', tool='unsafe/tool', status='inProgress', started=None)
        with self.db:
            self.db.execute("INSERT INTO thread_items VALUES ('a','b','mcpToolCall','bad',1,1)")
            self.db.execute("INSERT INTO thread_items SELECT thread_id,'c','other',item_json,1,1 "
                            "FROM thread_items LIMIT 1")
        first, second = self.snapshot()
        self.assertEqual(first, dict(id=c.digest('mcp', 'PRIVATE-CALL')[:24],
                                     session=c.digest('PRIVATE-THREAD')[:24], server='real',
                                     tool='read', ts=12, status='failed', disabled=False))
        self.assertEqual(second['ts'], 20)
        self.assertEqual((second['status'], second['tool']), ('unknown', 'unknown'))
        self.assertEqual(self.db.execute('SELECT count(*) FROM thread_items').fetchone()[0], 4)

    def test_direct_only_cache_and_legacy(self):
        ignored = (row('response_item', 9, type='custom_tool_call', input='tools.mcp__test__tool()')
                   + row('response_item', 11, type='function_call_output', output='PRIVATE-OUTPUT')
                   + call('PRIVATE-PLAIN', namespace='functions') + 'bad json\n')
        self.path.write_text(self.header + ignored + call('PRIVATE-A', namespace=None, name='mcp__node_repl'))
        first, = self.snapshot()
        self.assertEqual((first['server'], first['tool'], first['status']), ('node_repl', 'unknown', 'unknown'))
        with patch.object(c, 'lines', side_effect=AssertionError('unnecessary reread')):
            self.assertEqual(self.snapshot(), [first])
        with self.path.open('a') as log:
            log.write(call('PRIVATE-B', namespace=None, name='mcp__demo__list'))
        self.assertEqual({i['tool'] for i in self.snapshot()}, {'unknown', 'list'})
        self.path.unlink()
        self.assertEqual(self.snapshot(), [])

    def test_inheritance_and_links(self):
        self.path.write_text(row('session_meta', 0, id='child', subagent_history_start_ordinal=12)
                             + call('copied'))
        archive = self.root / 'archived_sessions'
        archive.mkdir()
        (archive / 'fork.jsonl').write_text(row('session_meta', 0, id='child',
                                               timestamp='2026-01-01T01:00:00Z') + call('copied'))
        outside = self.root / 'other'
        outside.mkdir()
        (outside / 'log.jsonl').write_text(self.header + call('ignored'))
        (archive / 'link.jsonl').symlink_to(outside / 'log.jsonl')
        (archive / 'folder').symlink_to(outside, target_is_directory=True)
        self.insert('ignored')
        self.db.close()
        target = self.history.rename(outside / 'elsewhere.sqlite')
        self.history.symlink_to(target)
        self.assertEqual(self.snapshot(), [])

    @unittest.skipUnless(shutil.which('zstd'), 'zstd absent')
    def test_archive_duplicate(self):
        archive = self.root / 'archived_sessions'
        archive.mkdir()
        self.path.write_text(self.header + call('a'))
        blob = subprocess.check_output(['zstd', '-qc'], input=(self.header + call('a') + call('b')).encode())
        (archive / 'a.jsonl.zst').write_bytes(blob)
        self.assertEqual(len(self.snapshot()), 2)

    def test_config_uses_current_global_policy_only(self):
        try:
            import tomllib  # noqa: F401
        except ImportError:
            self.skipTest('tomllib unavailable')
        self.config.write_text('[mcp_servers.offline_demo]\nenabled=false\n'
                               '[mcp_servers.test]\ndisabled_tools=["read"]\n'
                               '[mcp_servers.other]\nenabled_tools=["write"]\n'
                               '[profiles.work.mcp_servers.cua_repl]\nenabled=false\n')
        self.insert('a', 'offline_demo')
        self.insert('b', 'cua_repl')
        self.insert('c', 'other')
        self.path.write_text(self.header + call('d'))
        self.assertEqual({v['server']: v['disabled'] for v in self.snapshot()},
                         dict(offline_demo=True, cua_repl=False, test=True, other=True))
        self.config.write_text('[mcp_servers.test]\nenabled_tools=["read"]\n')
        self.assertFalse(any(v['disabled'] for v in self.snapshot()))
        self.config.write_text('broken config')
        self.assertFalse(any(v['disabled'] for v in self.snapshot()))


if __name__ == '__main__':
    unittest.main()
