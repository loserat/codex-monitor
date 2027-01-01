"""Ephemeral activity readers against disposable local sources only."""
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import time
from types import SimpleNamespace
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

    def test_action_ids_bounds_order_and_expiry(self):
        calls = [event(self.now - 40 + i, 'response_item', type='function_call', name='exec_command',
                       call_id=f'private-call-{i}', arguments='private-args') for i in range(28)]
        self.file.write_text(self.meta + ''.join(reversed(calls)) + calls[-1]
                             + event(self.now - 10, 'response_item', type='function_call_output',
                                     call_id='private-extra', output='private-result')
                             + event(self.now - 9, 'response_item', type='function_call', name='exec')
                             + event(self.now - 8, 'response_item', type='function_call', name='private-tool',
                                     call_id='private-invalid'))
        actions = self.read()[0]['actions']
        self.assertEqual([a['ts'] for a in actions], [self.now - 40 + i for i in range(4, 28)])
        self.assertEqual(len({a['id'] for a in actions}), 24)
        for action in actions:
            self.assertEqual(set(action), {'id', 'ts', 'tool'})
            self.assertRegex(action['id'], r'^[0-9a-f]{24}$')
            self.assertEqual(action['tool'], 'exec_command')
        self.assertNotIn('private-', json.dumps([self.cache, actions]))
        self.assertEqual(actions, c.activity_snapshot(self.root, None, None, self.now, {})[0]['actions'])
        actions[0]['tool'] = 'edited'
        self.assertEqual(self.read()[0]['actions'][0]['tool'], 'exec_command')
        self.assertNotIn('actions', self.read(self.now + 1791)[0])

    def test_trail_survives_tail_shift_only_for_matching_project(self):
        first = event(self.now - 30, 'response_item', type='custom_tool_call', name='exec', call_id='a')
        second = event(self.now - 20, 'response_item', type='function_call', name='lookup',
                       namespace='mcp__test', call_id='b')
        self.file.write_text(self.meta + first)
        action = self.read()[0]['actions'][0]
        padding = 'x' * (2 * c._ACTIVITY_TAIL) + '\n'
        with self.file.open('a') as f:
            f.write(padding + second)
        row = self.read()[0]
        self.assertEqual(row['actions'][0], action)
        self.assertEqual([a['tool'] for a in row['actions']], ['exec', 'mcp__test__lookup'])
        self.file.write_text(self.meta.replace('/private-dir', '/other') + padding * 2 + second)
        self.assertEqual([a['tool'] for a in self.read()[0]['actions']], ['mcp__test__lookup'])

    def test_action_origin_is_not_the_latest_turn(self):
        meta = event(self.now - 60, 'session_meta', 0, id='child', parent_thread_id='parent',
                     cwd='/private-dir', subagent_history_start_ordinal=10)
        calls = ''.join(event(self.now - 40 + n, 'response_item', n, type='function_call',
                              name='exec', call_id=str(n)) for n in (3, 12, 21))
        self.file.write_text(meta + calls)
        db = self.db(self.root / 'thread_history_1.sqlite')
        db.execute('CREATE TABLE thread_turns(thread_id,turn_id,status,started_at,completed_at,rollout_ordinal)')
        db.execute("INSERT INTO thread_turns VALUES ('child','b','inProgress',?,NULL,20)", (self.now - 20,))
        db.commit()
        self.assertEqual([a['ts'] for a in self.read()[0]['actions']], [self.now - 28, self.now - 19])

    def test_claude_and_hermes_trails(self):
        path = self.claude / 'projects/test/session.jsonl'
        path.parent.mkdir(parents=True)
        block = dict(type='tool_use', id='private-call', name='Bash', input={'command': 'private-text'})
        path.write_text(line(dict(sessionId='s', timestamp=self.now - 1, type='assistant', message=dict(
            content=[block, block, dict(type='tool_use', name='Write')]))))
        db = self.db(self.hermes / 'state.db')
        db.execute('CREATE TABLE sessions(id, started_at, last_activity_at)')
        db.execute("INSERT INTO sessions VALUES ('s',?,?)", (self.now - 80, self.now))
        db.execute('CREATE TABLE messages(session_id,role,tool_name,timestamp,tool_call_uid,tool_call_id)')
        db.executemany("INSERT INTO messages VALUES ('s','tool','mcp__demo__list',?,?,?)",
                       [(self.now - 30, 'private-uid', 'private-id'), (self.now - 20, 'private-uid', 'private-id'),
                        (self.now - 15, None, 'private-id'), (self.now - 10, None, 'private-other'),
                        (self.now, None, None)])
        db.commit()
        by_source = {r['source']: r['actions'] for r in self.read()}
        self.assertEqual([a['tool'] for a in by_source['claude']], ['Bash'])
        self.assertEqual([a['ts'] for a in by_source['hermes']], [self.now - 30, self.now - 10])
        self.assertNotIn('private-', json.dumps([by_source, self.cache]))
        self.assertEqual(c.activity_snapshot(self.root, None, None, self.now, self.cache), [])
        self.assertEqual(self.cache['activity'], {})

    @patch.object(c, 'post')
    def test_post_opt_in_and_old_server_retry(self, post):
        self.file.write_text(self.meta + event(self.now - 10, 'response_item', type='function_call',
                                              name='apply_patch', call_id='private-call'))
        args = SimpleNamespace(agents=True, claude=False)
        post.side_effect = [OSError('HTTP 422'), {'ok': True}, {'ok': True}]
        with patch.dict(os.environ, {'HERMES_HOME': str(self.hermes)}):
            c.send_activity({}, self.root, self.root, args, self.cache)
            c.send_activity({}, self.root, self.root, args, self.cache)
        self.assertEqual(post.call_count, 3)
        first, retry, cached = [call.args[2]['rows'][0] for call in post.call_args_list]
        self.assertEqual(first['actions'][0]['tool'], 'apply_patch')
        self.assertEqual(retry, {k: v for k, v in first.items() if k != 'actions'})
        self.assertEqual(retry, cached)
        args.agents = False
        self.cache.pop('activity_legacy_until')
        post.side_effect = None
        post.return_value = {'ok': True}
        c.send_activity({}, self.root, self.root, args, self.cache)
        private = post.call_args.args[2]['rows'][0]
        self.assertNotIn('actions', private)
        self.assertIsNone(private['tool'])
        self.assertNotIn('apply_patch', json.dumps(self.cache))


if __name__ == '__main__':
    unittest.main()
