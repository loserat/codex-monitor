"""Simulated rollouts. No user source files or external services required."""
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from collector import main as c


def row(kind, **payload):
    return json.dumps(dict(type=kind, payload=payload, timestamp='2026-10-25T02:05:00+02:00')) + '\n'


def tokens(n):
    return dict(total_tokens=n * 10, input_tokens=n * 8, cached_input_tokens=n * 5,
                output_tokens=n * 2, reasoning_output_tokens=n)


def legacy(n, last=1, **fields):
    return row('event_msg', type='token_count',
               info=dict(total_token_usage=tokens(n), last_token_usage=tokens(last)), **fields)


def modern(n, sid='thread'):
    return row('token_usage_record', thread_id=sid, usage=tokens(1), response_id=f'resp{n}',
               turn_id='turn1', thread_token_usage=tokens(n))


class Collector(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'sessions').mkdir()
        self.path = self.root / 'sessions' / 'log.jsonl'
        self.meta = row('session_meta', id='thread', cwd='/fake/private/Test', source='vscode',
                        base_instructions='NEVER-SEND')
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)

    def test_session_without_usage(self):
        self.path.write_text(self.meta)
        c.scan(self.db, self.root)
        record = json.loads(self.db.execute("select payload from queue").fetchone()[0])
        self.assertIsNone(record['total'])
        self.assertNotIn('NEVER-SEND', str(record))

    def test_legacy_repeated_missing_and_delta(self):
        self.path.write_text(self.meta + row('turn_context', model='gpt-test', effort='high', turn_id='turn1')
                             + legacy(1) * 2 + legacy(3) + row('event_msg', type='token_count', info=None))
        events, _, q = c.parse(self.path, {})
        self.assertEqual([x['total'] for x in events], [10, 20])
        self.assertEqual(events[1]['cached'], 10)
        self.assertEqual(events[1]['reasoning'], 2)
        self.assertEqual(events[1]['input'], 16)
        self.assertEqual(events[1]['project'], 'Test')
        self.assertEqual(events[1]['model'], 'gpt-test')
        self.assertEqual(events[1]['task'], c.digest('turn1'))
        self.assertEqual(q['Ohne Summe'], 1)
        self.assertEqual(q['Wiederholungen'], 1)

    def test_dual_format_with_diverging_counters(self):
        self.path.write_text(self.meta + modern(1) + legacy(1) + modern(2) * 2
                             + legacy(3) + modern(3) + legacy(4))
        events, _, _ = c.parse(self.path, {})
        self.assertEqual(sum(e['total'] for e in events), 30)

    def test_switch_between_versions(self):
        self.path.write_text(self.meta + legacy(1) + modern(2) + legacy(2) + legacy(3))
        events, _, _ = c.parse(self.path, {})
        self.assertEqual(sum(r['total'] for r in events), 30)

    def test_inherited_fork_and_later_activity(self):
        child = row('session_meta', id='child', forked_from_id='original',
                    timestamp='2026-10-25T02:06:00+02:00', thread_source='user')
        self.path.write_text(child + legacy(1) + legacy(2) + legacy(3).replace('02:05:', '02:07:'))
        events, _, q = c.parse(self.path, {})
        self.assertEqual(q['Geerbt'], 2)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]['total'], 10)

    def test_guardian_and_agents(self):
        for role, expected in [('guardian_review', 'guardian'), ('subagent', 'agent'), ('internal', 'system')]:
            self.path.write_text(row('session_meta', id='child', parent_thread_id='thread', thread_source=role)
                                 + self.meta + legacy(8) + legacy(9) + modern(1) + modern(2, 'child'))
            events, _, q = c.parse(self.path, {})
            self.assertEqual(len(events), 2)
            self.assertEqual(q['Geerbt'], 2)
            self.assertEqual(events[0]['kind'], expected)
            self.assertEqual(events[0]['parent'], c.digest('thread'))
            self.assertEqual(events[1]['chat'], c.digest('child'))

    def test_partial_and_corrupt(self):
        self.path.write_text(self.meta + 'garbage\n' + row('event_msg', type='token_count',
                             info=dict(total_token_usage=dict(total_tokens=5))))
        events, _, q = c.parse(self.path, {})
        self.assertEqual(q['Fehler'], 1)
        self.assertEqual(events[0]['total'], 5)
        self.assertIsNone(events[0]['input'])
        self.assertIsNone(events[0]['cached'])

    def test_privacy_and_limits(self):
        self.path.write_text(self.meta + row('response_item', content='NEVER-SEND')
                             + legacy(1, rate_limits=dict(limit_id='codex', primary=dict(used_percent=0,
                                 window_minutes=300, resets_at=123), credits=dict(balance='0', id='NEVER-SEND'))))
        (self.root / 'session_index.jsonl').write_text(json.dumps(dict(id='thread', thread_name='Nicht senden')))
        c.scan(self.db, self.root)
        rows = [r[0] for r in self.db.execute('select payload from queue')]
        self.assertEqual(len(rows), 2)
        for word in ('NEVER-SEND', 'private', 'Nicht senden'):
            self.assertNotIn(word, str(rows))
        self.assertEqual(json.loads(rows[1])['credits'], 0)
        self.assertIsNone(json.loads(rows[1])['extra'])
        self.assertEqual(c.load_titles(self.root / 'session_index.jsonl')['thread'], 'Nicht senden')
        self.assertEqual(c.project('/Users/me/Documents/Codex/2026-01-10/slug'), 'Ohne Projekt')

    def test_live_limit_fields(self):
        result = list(c.windows(dict(limitId='codex', rateLimitResetCredits=dict(availableCount=2),
                    planType='test', primary=dict(usedPercent=40, windowDurationMins=300, resetsAt=1234),
                    secondary=dict(usedPercent=70, windowDurationMins=10080, resetsAt=4567)), 123))
        self.assertEqual([r['key'] for r in result], ['codex/300', 'codex/10080'])
        self.assertEqual([r['extra'] for r in result], [2, 2])
        result = c.live_windows(dict(rateLimitsByLimitId=dict(codex=dict(
            primary=dict(usedPercent=40, windowDurationMins=300))),
            rateLimitResetCredits=dict(availableCount=3)), 123)
        self.assertEqual(result[0]['extra'], 3)

    @patch.object(c, 'post')
    def test_replay_two_devices_offline(self, post):
        path = self.path
        path.write_text(self.meta + legacy(1))
        quality = c.scan(self.db, self.root)
        post.side_effect = OSError()
        with self.assertRaises(OSError):
            c.flush(self.db, {}, quality)
        post.side_effect, post.return_value = None, {'ok': True}
        path.write_text(self.meta + legacy(1) + legacy(2))
        self.assertEqual(c.flush(self.db, {}, c.scan(self.db, self.root))['events'], 2)
        first = post.call_args.args[2]['events']
        (self.root / 'archived_sessions').mkdir()
        path.rename(self.root / 'archived_sessions' / path.name)
        self.assertEqual(c.flush(self.db, {}, c.scan(self.db, self.root))['events'], 0)
        another = sqlite3.connect(':memory:')
        self.addCleanup(another.close)
        c.flush(another, {}, c.scan(another, self.root))
        self.assertEqual(post.call_args.args[2]['events'], first)

    @unittest.skipUnless(shutil.which('zstd'), 'zstd CLI fehlt')
    def test_compressed(self):
        zipped = self.path.with_suffix('.jsonl.zst')
        zipped.write_bytes(subprocess.check_output(['zstd', '-qc'], input=(self.meta + legacy(1)).encode()))
        self.assertEqual(c.parse(zipped, {})[0][0]['total'], 10)

    def test_reject_insecure_transport(self):
        with self.assertRaises(ValueError):
            c.post({'url': 'http://localhost'}, 'pair', {})


if __name__ == '__main__':
    unittest.main()
