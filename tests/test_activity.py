"""Ephemeral activity readers against disposable local sources only."""
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import patch

from collector import main as c


def line(record):
    return json.dumps(record) + '\n'


def event(ts, kind, ordinal=1, **payload):
    return line(dict(timestamp=ts, type=kind, ordinal=ordinal, payload=payload))


class ActivityTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.now = int(time.time())
        self.codex = self.root / 'sessions'
        self.codex.mkdir()
        self.file = self.codex / 'thread.jsonl'
        self.claude = self.root / 'claude'
        self.hermes = self.root / 'hermes'
        self.cache = {}
        self.meta = event(self.now - 90, 'session_meta', 0, id='private-thread', cwd='/private-dir',
                          base_instructions='private-text')

    def read(self, now=None):
        return c.activity_snapshot(self.root, self.hermes, self.claude, now or self.now, self.cache)

    def test_codex_lifecycle_cache_and_privacy(self):
        content = (self.meta + event(self.now - 30, 'event_msg', type='task_started', turn_id='a')
                   + event(self.now - 25, 'turn_context', model='gpt-test', turn_id='a')
                   + event(self.now - 20, 'token_usage_record', turn_token_usage=dict(total_tokens=32))
                   + event(self.now - 19, 'event_msg', type='token_count',
                           info=dict(total_token_usage=dict(total_tokens=5000), last_token_usage=dict(total_tokens=5)))
                   + event(self.now - 15, 'response_item', type='function_call', namespace='mcp__test',
                           name='safe', arguments='private-args'))
        self.file.write_text(content)
        first = self.read()[0]
        self.assertEqual(first, dict(source='codex', session=c.digest('private-thread')[:24], parent=None,
                         sub=False, ts=self.now - 15, started=self.now - 30, model='gpt-test',
                         path_id=c.digest('/private-dir'), tool='mcp__test__safe', state='running', total=32))
        self.assertNotIn('private-', json.dumps([self.cache, first]))
        first['tool'] = None
        with patch.object(c, '_activity_lines', side_effect=AssertionError('unexpected reread')):
            self.assertEqual(self.read()[0]['tool'], 'mcp__test__safe')
        content += event(self.now - 10, 'response_item', type='function_call', name='request_user_input')
        self.file.write_text(content)
        self.assertEqual(self.read()[0]['state'], 'waiting')
        content += event(self.now - 9, 'response_item', type='function_call_output', output='private-output')
        self.file.write_text(content)
        self.assertEqual(self.read()[0]['state'], 'running')
        content += event(self.now - 7, 'event_msg', type='task_complete', turn_id='a')
        self.file.write_text(content)
        self.assertEqual(self.read()[0]['state'], 'finished')
        self.file.write_text(content + event(self.now - 5, 'event_msg', type='task_started', turn_id='b')
                             + event(self.now - 2, 'event_msg', type='turn_aborted', turn_id='b'))
        last = self.read()[0]
        self.assertEqual(last['state'], 'aborted')
        self.assertIsNone(last['tool'])
        self.assertIsNone(last['total'])
        self.assertEqual(self.read(self.now + 1801), [])

    def test_no_inferred_running_or_guessed_project(self):
        self.file.write_text(self.meta + 'garbage\n' + event(self.now, 'token_usage_record',
                            model='sk-do-not-expose', usage=dict(total_tokens=11)))
        row = self.read()[0]
        self.assertEqual(row['state'], 'recent')
        self.assertIsNone(row['model'])
        self.assertEqual(row['total'], 11)
        self.file.write_text(event(self.now, 'session_meta', id='missing') +
                             event(self.now, 'event_msg', type='task_started'))
        self.assertEqual(self.read(), [])

    def test_strict_display_identifiers(self):
        for value in ('secret@example.com', '../private', '/Users/example', 'C:/test', 'https://secret', 'sk-key'):
            self.assertIsNone(c._activity_model(value))
            self.assertIsNone(c._activity_tool(value))
        self.assertEqual(c._activity_model('publisher/model:version'), 'publisher/model:version')
        self.assertIsNone(c._activity_tool('mcp__provider__sk-token'))

    def test_subagent_inherited_activity(self):
        header = event(self.now - 20, 'session_meta', 0, id='child', cwd='/child',
                       source={'subagent': {'thread_spawn': {'parent_thread_id': 'parent'}}},
                       subagent_history_start_ordinal=10)
        content = (header + self.meta + event(self.now - 15, 'event_msg', 4, type='task_started')
                   + event(self.now - 10, 'token_usage_record', 12, thread_id='parent', usage={'total_tokens': 90}))
        self.file.write_text(content)
        self.assertEqual(self.read(), [])
        self.file.write_text(content + event(self.now, 'event_msg', 15, type='task_started'))
        row = self.read()[0]
        self.assertEqual(row['parent'], c.digest('parent')[:24])
        self.assertEqual(row['session'], c.digest('child')[:24])
        self.assertEqual(row['path_id'], c.digest('/child'))
        self.assertIs(row['sub'], True)
        self.assertIsNone(row['total'])

    def db(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('PRAGMA wal_autocheckpoint=0')
        return conn

    def test_large_tail_history_wal_and_fallback(self):
        self.file.write_text(self.meta + event(self.now - 100, 'event_msg', 3, type='task_started', turn_id='a')
                             + 'x' * (2 * c._ACTIVITY_TAIL) + '\n'
                             + event(self.now - 5, 'token_usage_record', 5, turn_id='a', usage={'total_tokens': 4}))
        db = self.db(self.root / 'thread_history_1.sqlite')
        db.execute('CREATE TABLE thread_turns(thread_id,turn_id,status,started_at,completed_at,rollout_ordinal)')
        db.execute("INSERT INTO thread_turns VALUES ('private-thread','a','inProgress',?,NULL,3)", (self.now - 100,))
        db.commit()
        self.assertEqual(self.read()[0]['state'], 'running')
        db.execute("UPDATE thread_turns SET status='completed',completed_at=?", (self.now - 2,))
        db.commit()
        self.assertEqual(self.read()[0]['state'], 'finished')
        db.execute('DROP TABLE thread_turns')
        db.commit()
        self.assertEqual(self.read()[0]['state'], 'recent')
        self.assertLessEqual(sum(map(len, c._activity_lines(self.file, True))), 2 * c._ACTIVITY_TAIL)

    def test_hermes_profile_and_open_session(self):
        path = self.hermes / 'profiles/test/state.db'
        db = self.db(path)
        db.execute('CREATE TABLE sessions(id,source,parent_session_id,model,started_at,ended_at,last_activity_at,end_reason)')
        db.execute("INSERT INTO sessions VALUES ('child','subagent','root','test/model',?,NULL,?,NULL)",
                   (self.now - 4000, self.now - 5))
        db.execute('CREATE TABLE messages(session_id,role,tool_name,timestamp)')
        db.execute("INSERT INTO messages VALUES ('child','tool','mcp__test__list',?)", (self.now - 5,))
        db.commit()
        row = self.read()[0]
        self.assertEqual(row['session'], c.digest('test', 'child')[:24])
        self.assertEqual(row['parent'], c.digest('test', 'root')[:24])
        self.assertTrue(row['sub'])
        self.assertEqual(row['tool'], 'mcp__test__list')
        self.assertEqual(row['state'], 'recent')
        db.execute("UPDATE sessions SET ended_at=?,end_reason='cancelled'", (self.now,))
        db.commit()
        self.assertEqual(self.read()[0]['state'], 'aborted')
        self.assertEqual(c.activity_snapshot(self.root, None, None, self.now, self.cache), [])

    def test_claude_sidechain_and_content_exclusion(self):
        path = self.claude / 'projects/test/session/subagents/agent-1.jsonl'
        path.parent.mkdir(parents=True)
        base = dict(sessionId='s', agentId='child', isSidechain=True)
        content = line(dict(base, timestamp=self.now - 4, type='assistant', message=dict(
            model='claude-test', stop_reason='tool_use', usage=dict(input_tokens=42, output_tokens=1,
            cache_read_input_tokens=20, cache_creation_input_tokens=5),
            content=[dict(type='text', text='private-text'),
                     dict(type='tool_use', name='AskUserQuestion', input={'key': 'private-args'})])))
        path.write_text(content)
        row = self.read()[0]
        self.assertEqual(row['source'], 'claude')
        self.assertEqual(row['state'], 'waiting')
        self.assertEqual(row['total'], 68)
        self.assertTrue(row['sub'])
        self.assertNotEqual(row['session'], row['parent'])
        self.assertNotIn('private-', json.dumps(self.cache))
        content += line(dict(base, timestamp=self.now - 2, type='progress', data=dict(type='bash_progress')))
        path.write_text(content)
        self.assertEqual(self.read()[0]['state'], 'running')
        path.write_text(content + line(dict(base, type='assistant', timestamp=self.now,
                                            message=dict(model='claude-test', stop_reason='end_turn'))))
        self.assertEqual(self.read()[0]['state'], 'finished')

    def test_recent_unique_limit_and_symlinks(self):
        outside = self.root / 'other.jsonl'
        outside.write_text(self.meta + event(self.now, 'event_msg', type='task_started'))
        self.file.symlink_to(outside)
        self.assertEqual(self.read(), [])
        for i in range(70):
            path = self.codex / f'log{i}.jsonl'
            path.write_text(event(self.now - i, 'session_meta', id=str(i), cwd='/test')
                            + event(self.now - i, 'event_msg', type='task_complete'))
            os.utime(path, (self.now - i, self.now - i))
        rows = self.read()
        self.assertEqual(len({r['session'] for r in rows}), 64)
        self.assertEqual(rows[0]['ts'], self.now)
        self.assertEqual(rows[-1]['ts'], self.now - 63)


if __name__ == '__main__':
    unittest.main()
