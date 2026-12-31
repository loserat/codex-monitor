"""Only synthetic local databases. No account, tool results or message text needed."""
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from collector.main import digest, hermes_snapshot


class HermesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / 'test #root'

    def database(self, name=None):
        folder = self.root if name is None else self.root / 'profiles' / name
        folder.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(folder / 'state.db')
        self.addCleanup(db.close)
        db.execute('PRAGMA journal_mode=WAL')
        db.execute('PRAGMA wal_autocheckpoint=0')
        db.executescript("""
            CREATE TABLE sessions(id TEXT PRIMARY KEY, source TEXT, input_tokens INTEGER);
            INSERT INTO sessions VALUES ('private-one','cli',99000), ('private-two','subagent',99000);
            CREATE TABLE session_model_usage(
                session_id TEXT, billing_provider TEXT, model TEXT, billing_base_url TEXT,
                task TEXT, first_seen REAL, last_seen REAL, api_call_count INTEGER,
                input_tokens INTEGER, output_tokens INTEGER, cache_read_tokens INTEGER,
                cache_write_tokens INTEGER, reasoning_tokens INTEGER);
            CREATE TABLE messages(session_id TEXT, role TEXT, tool_name TEXT, timestamp REAL,
                tool_call_uid TEXT, tool_call_id TEXT);
        """)
        return db

    def test_usage_readonly_wal_no_double_count(self):
        db = self.database()
        db.executescript("""
            INSERT INTO session_model_usage VALUES
                ('private-one','nv','team/model:fast','https://user:pass@integrate.api.nvidia.com/v1?key=test',
                 '',100.5,102.8,5,20,15,1000,1,7),
                ('private-one','nv','m2','http://[::1]:8000','summary',NULL,NULL,0,1,0,0,0,0),
                ('private-two',NULL,NULL,NULL,NULL,NULL,NULL,3,0,0,0,0,0),
                ('private-one','nv','m3','','',4,4,0,0,0,0,0,0);
        """)
        path = self.root / 'state.db'
        before = path.read_bytes()
        with patch('collector.main.sqlite3.connect', wraps=sqlite3.connect) as connect:
            snapshot = hermes_snapshot(self.root)
        self.assertIn('?mode=ro', connect.call_args.args[0])
        self.assertTrue(connect.call_args.kwargs['uri'])
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(snapshot[0]['name'], 'default')
        usage = snapshot[0]['usage']
        self.assertEqual(len(usage), 3)
        self.assertEqual(usage[0], dict(session=digest('default', 'private-one')[:24], sub=False,
                         provider='nv', model='team/model:fast', host='integrate.api.nvidia.com',
                         task='', calls=5, input=20, output=15, cached=1000, write=1, reasoning=7,
                         first=100, last=102))
        self.assertEqual(usage[1]['host'], 'local')
        self.assertEqual(usage[1]['task'], 'summary')
        self.assertIsNone(usage[1]['first'])
        self.assertTrue(usage[2]['sub'])
        self.assertEqual(usage[2]['model'], 'unknown')
        self.assertEqual(usage[2]['provider'], 'unknown')
        self.assertEqual(usage[2]['host'], '')
        self.assertNotIn('private-one', json.dumps(snapshot))

    def test_mcp_only_grouped_per_session_and_profile(self):
        for name in ('example', 'second'):
            db = self.database(name)
            db.executemany('INSERT INTO messages VALUES (?,?,?,?,?,?)', [
                ('private-one', 'tool', 'mcp__Example_Service__note_submit', 10.5, 'u1', 'c1'),
                ('private-one', 'tool', 'mcp__Example_Service__note_submit', 11, 'u1', 'c1'),
                ('private-one', 'tool', 'mcp__Example_Service__note_submit', 12, None, 'c1'),
                ('private-one', 'tool', 'mcp__Example_Service__note_submit', 18, 'u2', 'c2'),
                ('private-two', 'tool', 'mcp__Example_Service__note_submit', 19, 'u1', 'c1'),
                ('private-one', 'tool', 'mcp__test__save', None, None, None),
                ('private-one', 'assistant', 'mcp__bad__save', 20, 'u3', 'c3'),
                ('private-one', 'tool', 'not_mcp', 22, 'u4', 'c4'),
            ])
            db.commit()
        first, second = hermes_snapshot(self.root)
        self.assertEqual(len(first['tools']), 3)
        self.assertEqual(first['tools'][0], dict(session=digest('example', 'private-one')[:24],
                         sub=False, server='Example_Service', tool='note_submit',
                         calls=2, first=10, last=18, disabled=False))
        self.assertTrue(first['tools'][1]['sub'])
        self.assertIsNone(first['tools'][2]['last'])
        self.assertNotEqual(first['tools'][0]['session'], second['tools'][0]['session'])

    def test_profile_specific_explicit_mcp_disablement(self):
        try:
            import yaml
        except ImportError:
            self.skipTest('PyYAML optional')
        for profile in ('first', 'second'):
            db = self.database(profile)
            db.executemany("INSERT INTO messages VALUES ('private-one','tool',?,1,NULL,NULL)",
                           [(f'mcp__{server}__{tool}',) for server, tool in (
                               ('Example_Service', 'submit'), ('keep', 'read_notes'),
                               ('keep', 'write_notes'), ('filter', 'remove_item'),
                               ('filter', 'add_item'), ('unconfigured', 'old'))])
            db.commit()
        (self.root / 'profiles/first/config.yaml').write_text("""
mcp_servers:
  Example Service:
    enabled: false
    headers: {private: never-export}
  keep:
    tools:
      include: ['read_*']
      exclude: ['*']
  filter:
    tools:
      exclude: ['remove_?tem']
""")
        first, second = hermes_snapshot(self.root)
        self.assertEqual({row['tool'] for row in first['tools'] if row['disabled']},
                         {'submit', 'write_notes', 'remove_item'})
        self.assertFalse(any(row['disabled'] for row in second['tools']))
        self.assertNotIn('never-export', json.dumps(first))

    def test_empty_include_blocks_all(self):
        from collector.main import _hermes_disabled
        self.assertTrue(_hermes_disabled({'server':(False, [], None)}, 'server', 'example'))
        self.assertFalse(_hermes_disabled({'server':(False, 'ex*', ['*'])}, 'server', 'example'))

    def test_unavailable_or_ambiguous_mcp_settings(self):
        db = self.database()
        db.execute("INSERT INTO messages VALUES ('private-one','tool','mcp__test_group__save',1,NULL,NULL)")
        db.commit()
        config = self.root / 'config.yaml'
        config.write_text('mcp_servers: {test_group: {enabled: false}}')
        with patch.dict('sys.modules', {'yaml': None}):
            self.assertFalse(hermes_snapshot(self.root)[0]['tools'][0]['disabled'])
        for text in ('broken: [', 'mcp_servers: {test_group: {tools: {include: [42]}}}',
                     'mcp_servers: {test_group: {enabled: false}, test group: {enabled: true}}'):
            config.write_text(text)
            self.assertFalse(hermes_snapshot(self.root)[0]['tools'][0]['disabled'])

    def test_restricted_names_and_hosts(self):
        db = self.database('sk-forbidden')
        db.executescript("""
            INSERT INTO session_model_usage VALUES
                ('private-one','sk-forbidden','https://forbidden','https://api.openai.com.forbidden/api',
                 'forbidden?test',10,20,1,0,0,0,0,0),
                ('private-one','test','team/1','http://192.168.10.2/v1','','','',1,0,0,0,0,0);
            INSERT INTO messages VALUES ('private-one','tool','mcp__sk-forbidden__forbidden?query',1,'u1','c1');
        """)
        profile = hermes_snapshot(self.root)[0]
        self.assertNotIn('forbidden', json.dumps(profile))
        self.assertNotIn('192.168.', json.dumps(profile))
        self.assertEqual([u['host'] for u in profile['usage']], ['custom', 'local'])

    def test_optional_task_and_uid(self):
        db = self.database()
        db.executescript("""
            CREATE TABLE previous_usage AS SELECT session_id,billing_provider,model,billing_base_url,
                first_seen,last_seen,api_call_count,input_tokens,output_tokens,cache_read_tokens,
                cache_write_tokens,reasoning_tokens FROM session_model_usage;
            DROP TABLE session_model_usage;
            ALTER TABLE previous_usage RENAME TO session_model_usage;
            INSERT INTO session_model_usage VALUES ('private-one','test','model','',1,2,1,0,0,0,0,0);
            DROP TABLE messages;
            CREATE TABLE messages(session_id TEXT, role TEXT, tool_name TEXT, timestamp REAL, tool_call_id TEXT);
            INSERT INTO messages VALUES ('private-one','tool','mcp__s__t',1,'call'),
                                        ('private-one','tool','mcp__s__t',2,'call');
        """)
        profile = hermes_snapshot(self.root)[0]
        self.assertEqual(profile['usage'][0]['task'], '')
        self.assertEqual(profile['tools'][0]['calls'], 1)

    def test_symlinks_are_excluded(self):
        self.assertEqual(hermes_snapshot(self.root), [])
        self.database('ok')
        profiles = self.root / 'profiles'
        (profiles / 'link').symlink_to(profiles / 'ok', target_is_directory=True)
        (self.root / 'state.db').symlink_to(profiles / 'ok/state.db')
        self.assertEqual([p['name'] for p in hermes_snapshot(self.root)], ['ok'])
        link = self.root.parent / 'link'
        link.symlink_to(self.root, target_is_directory=True)
        self.assertEqual(hermes_snapshot(link), [])

    def test_no_partial_results_on_error(self):
        self.database()
        bad = self.root / 'profiles/damaged'
        bad.mkdir(parents=True)
        (bad / 'state.db').write_bytes(b'invalid database')
        with self.assertRaises(sqlite3.DatabaseError):
            hermes_snapshot(self.root)


if __name__ == '__main__':
    unittest.main()
