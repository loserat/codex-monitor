"""Host collector source selection with disposable stores and a simulated server."""
from contextlib import closing, redirect_stdout
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from collector import main as c


def sources(codex=False, hermes=False, claude=False):
    return dict(codex=codex, hermes=hermes, claude=claude)


class LocalSourcesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.state = self.home / 'collector'
        self.state.mkdir()
        (self.state / 'device.json').write_text('{}')
        (self.state / 'local.enabled').touch()
        self.root = self.home / 'custom-codex'
        self.hermes = self.home / 'custom-hermes'
        self.claude = self.home / 'custom-claude'
        self.ts = int(time.time()) - 10
        self.args = SimpleNamespace(agents=False, claude=False)
        self.cache = {}
        self.requests = []
        self.reply = {'enabled': sources()}
        for mock in (patch.dict(os.environ, {'HOME': str(self.home), 'CODEX_HOME': str(self.root),
                                              'HERMES_HOME': str(self.hermes), 'CLAUDE_CONFIG_DIR': str(self.claude)}),
                     patch.object(c, 'post', side_effect=self.respond)):
            mock.start()
            self.addCleanup(mock.stop)

    def respond(self, cfg, endpoint, payload):
        self.requests.append((endpoint, payload))
        if endpoint == 'agents/local':
            if isinstance(self.reply, Exception):
                raise self.reply
            return self.reply
        return {'ok': True}

    def codex_data(self):
        folder = self.root / 'sessions'
        folder.mkdir(parents=True)
        stamp = datetime.fromtimestamp(self.ts, timezone.utc).isoformat()
        events = [('session_meta', dict(id='test', cwd='Example')),
                  ('token_usage_record', dict(thread_id='test', response_id='response', usage=dict(
                      input_tokens=8, output_tokens=2, total_tokens=10))),
                  ('response_item', dict(type='function_call', call_id='private-id', name='mcp__test__save',
                                         arguments='private-args'))]
        (folder / 'sample.jsonl').write_text(''.join(
            json.dumps(dict(type=k, timestamp=stamp, payload=p)) + '\n' for k, p in events))

    def other_data(self):
        directory = self.hermes / 'profiles/example'
        directory.mkdir(parents=True)
        with closing(sqlite3.connect(directory / 'state.db')) as db:
            db.executescript("""
                CREATE TABLE sessions(id,source,started_at,last_activity_at);
                CREATE TABLE session_model_usage(session_id,billing_provider,model,billing_base_url,
                    api_call_count,input_tokens,output_tokens,cache_read_tokens,cache_write_tokens,
                    reasoning_tokens,first_seen,last_seen);
                CREATE TABLE messages(session_id,role,tool_name,timestamp);
            """)
            db.execute("INSERT INTO sessions VALUES ('s','cli',?,?)", (self.ts, self.ts))
            db.commit()
        folder = self.claude / 'projects/example'
        folder.mkdir(parents=True)
        (folder / 'test.jsonl').write_text(json.dumps(dict(type='user', sessionId='s', timestamp=self.ts,
                                                          message={'content': 'private-text'})))

    def poll(self):
        c.send_activity({}, self.root, self.state, self.args, self.cache)
        return self.requests[-1][1]['rows']

    def sync(self, *args):
        argv = ['collector', '--state', str(self.state), 'sync', *args]
        with patch.object(sys, 'argv', argv), redirect_stdout(io.StringIO()):
            c.main()

    def test_local_codex_provider_labels_only(self):
        self.codex_data()
        self.reply = {'enabled': sources(codex=True)}
        path = self.root / 'state_5.sqlite'
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE threads(id TEXT, model_provider TEXT, secret TEXT);
                INSERT INTO threads VALUES ('test','openai','private-text'),
                                           ('private-id','private-label','private-text');
            """)
        before = path.read_bytes()
        self.sync()
        self.assertEqual(self.requests[-1][1]['rows'][0]['provider'], 'openai')
        snap = next(payload for name, payload in self.requests if name=='agents/sync')
        self.assertEqual(snap['providers'], ['custom','openai'])
        self.assertEqual(snap['codex'][0]['provider'], 'openai')
        self.assertNotIn('private-', json.dumps(self.requests))
        self.assertEqual(before, path.read_bytes())
        self.reply = {'enabled': sources()}
        with patch.object(c, '_codex_providers', side_effect=AssertionError):
            self.assertEqual(self.poll(), [])

    def test_only_three_bools_and_fresh_independent_choices(self):
        self.codex_data()
        self.other_data()
        self.reply = {'enabled': sources(codex=True)}
        first = self.poll()
        self.assertEqual(self.requests[0], ('agents/local', {'available': sources(True, True, True)}))
        self.assertEqual([r['source'] for r in first], ['codex'])
        self.assertEqual(first[0]['actions'][0]['tool'], 'mcp__test__save')
        self.reply = {'enabled': sources(hermes=True, claude=True)}
        self.assertEqual({r['source'] for r in self.poll()}, {'hermes', 'claude'})
        self.assertEqual(self.requests[2], self.requests[0])
        self.assertNotIn('private-', json.dumps(self.requests))
        self.assertNotIn('mcp__test__save', json.dumps(self.cache))

    def test_fail_closed_even_with_legacy_flags_and_markers(self):
        self.codex_data()
        self.other_data()
        self.args = SimpleNamespace(agents=True, claude=True)
        for name in ('agents.enabled', 'claude.enabled'):
            (self.state / name).touch()
        self.reply = {'enabled': sources(True, True, True)}
        self.assertEqual(len(self.poll()), 3)
        for reply in (OSError('HTTP 404'), None, {}, {'enabled': {'codex': True}},
                      {'enabled': sources(True, True, 'yes')}, {'enabled': sources(1, True, True)}):
            self.reply = reply
            self.assertEqual(self.poll(), [])
            self.assertFalse(self.cache['activity'])

    def test_codex_usage_remains_enabled_on_error_with_explicit_options(self):
        self.codex_data()
        self.other_data()
        self.reply = OSError('HTTP 422')
        with (patch.object(c, 'scan', wraps=c.scan) as scan,
              patch.object(c, 'live_limits', return_value=[]) as live,
              patch.object(c, 'sync_agents') as agents):
            self.sync('--titles', '--live', '--agents', '--claude')
        self.assertEqual(scan.call_args.args[1:], (self.root, True, True))
        live.assert_called_once()
        agents.assert_not_called()
        self.assertEqual([name for name, _ in self.requests], ['agents/local', 'sync', 'agents/local', 'activity'])
        self.assertEqual(self.requests[1][1]['events'][0]['total'], 10)
        self.assertEqual(self.requests[-1][1]['rows'], [])

    def test_hermes_and_claude_without_codex(self):
        self.other_data()
        self.reply = {'enabled': sources(True, True, True)}
        self.sync()
        self.assertEqual(self.requests[0], ('agents/local', {'available': sources(False, True, True)}))
        snapshots = [record for endpoint, record in self.requests if endpoint == 'agents/sync']
        self.assertEqual(len(snapshots), 1)
        self.assertEqual(set(snapshots[0]), {'hermes', 'observed'})
        self.assertEqual({r['source'] for r in self.requests[-1][1]['rows']}, {'hermes', 'claude'})

    def test_watch_renegotiates_every_sync(self):
        self.codex_data()
        self.other_data()
        self.reply = {'enabled': sources(codex=True)}

        def wait(_):
            if self.reply['enabled']['hermes']:
                raise KeyboardInterrupt
            self.reply = {'enabled': sources(hermes=True)}

        argv = ['collector', '--state', str(self.state), 'watch']
        with closing(sqlite3.connect(':memory:')) as queue:
            connect = sqlite3.connect
            def open_db(name, *args, **kwargs):
                return queue if name == self.state / 'queue.sqlite' else connect(name, *args, **kwargs)
            with patch.object(sys, 'argv', argv), patch.object(c.threading.Thread, 'start'), \
                    patch.object(c.time, 'sleep', side_effect=wait), patch.object(sqlite3, 'connect', open_db), \
                    redirect_stdout(io.StringIO()), self.assertRaises(KeyboardInterrupt):
                c.main()
        self.assertEqual([name for name, _ in self.requests], ['agents/local', 'sync', 'agents/sync'] * 2)
        self.assertEqual(set(self.requests[2][1]), {'codex', 'observed'})
        self.assertEqual(set(self.requests[5][1]), {'hermes', 'observed'})

    def test_missing_and_linked_stores_remain_unavailable(self):
        self.root.mkdir()
        self.hermes.mkdir()
        self.claude.mkdir()
        (self.root / 'sessions').symlink_to(self.state, target_is_directory=True)
        (self.hermes / 'state.db').symlink_to(self.state / 'device.json')
        (self.claude / 'projects').symlink_to(self.state, target_is_directory=True)
        self.reply = {'enabled': sources(True, True, True)}
        self.assertEqual(self.poll(), [])
        self.assertEqual(self.requests[0], ('agents/local', {'available': sources()}))

    def test_invalid_marker_cannot_enable_discovery_or_legacy_sources(self):
        self.codex_data()
        marker = self.state / 'local.enabled'
        marker.unlink()
        marker.symlink_to(self.state / 'device.json')
        self.args = SimpleNamespace(agents=True, claude=True)
        self.assertEqual(self.poll(), [])
        self.assertEqual([name for name, _ in self.requests], ['activity'])

    def test_legacy_collector_never_negotiates(self):
        (self.state / 'local.enabled').unlink()
        self.codex_data()
        self.other_data()
        self.assertEqual(self.poll()[0]['tool'], None)
        self.sync('--agents', '--claude')
        self.assertNotIn('agents/local', [name for name, _ in self.requests])
        self.assertEqual({r['source'] for r in self.requests[-1][1]['rows']}, {'codex', 'hermes', 'claude'})


if __name__ == '__main__':
    unittest.main()
