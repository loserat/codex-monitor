"""Public reset information is always isolated from account measurements."""
from datetime import datetime, timezone
from email.utils import formatdate
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import reset_feed as feed

T = 1800000000


def iso(offset=0):
    return datetime.fromtimestamp(T + offset, tz=timezone.utc).isoformat()


def row(**overrides):
    event = dict(group='reset', announced_at=iso(-100), announcement_state='announced',
                 confirmed=True, banked_grant=False, preview=False, url='https://x.com/example/status/45')
    return {**event, **overrides}


def sample(name):
    if name == 'forecast':
        return dict(updated_at=iso(), last_reset_at=iso(-100), confidence='medium',
                    probabilities=dict(rounded_24h=0, rounded_48h=19), official_signal=None)
    if name == 'timeline':
        return dict(updated_at=iso(), events=[row()])
    return dict(checked_at=iso(), stale=False, current={'codex':'operational'},
                surfaces=[dict(id='cli', status='operational'), dict(id='web', status='unknown')])


def fetched(name):
    return sample(name), T, T+150


class GlobalFeedTest(unittest.TestCase):
    def setUp(self):
        self.cache = {}
        with patch.object(feed, 'fetch', side_effect=fetched):
            feed.update(self.cache, lambda: T)

    def test_confirmed_only(self):
        data = sample('timeline')
        data['events'] += [
            row(announced_at=iso(-10), confirmed=False, preview=True), row(announced_at=iso(-20), preview=True),
            row(announced_at=iso(-30), announcement_state='none'), row(announced_at=iso(-40), group='boost'),
            row(announced_at=iso(-50), banked_state='available'), row(announced_at=iso(-60), confirmed=False),
            row(announced_at=iso(-70), group='credits', banked_grant=True), row(announced_at='bad'),
            row(announced_at=iso(3600)), row(), None]
        history = feed.timeline(data)
        self.assertEqual([r['ts'] for r in history['resets']], [T-100])
        self.assertEqual([r['ts'] for r in history['grants']], [T-70])
        notices = feed.notices({'timeline':history}, T)
        self.assertEqual([n['category'] for n in notices], ['Sonderreset', 'Reset-Guthaben'])
        self.assertEqual(len(feed.notices({'timeline':history}, T + 91 * 86400)), 0)

    def test_no_external_content_in_payload(self):
        for url in ['javascript:evil', 'https://x.com.evil.example/a', 'https://user@x.com/post', None]:
            value = feed.timeline(dict(updated_at=iso(), events=[row(url=url, summary='UNTRUSTED')]))
            self.assertEqual(value['resets'][0]['url'], feed.SOURCE + 'timeline/')
            self.assertNotIn('UNTRUSTED', json.dumps(value))
        with self.assertRaises(ValueError):
            feed.NoRedirect().redirect_request(None, None, 301, '', {}, 'http://localhost/')
        with self.assertRaises(ValueError):
            feed.fetch('../elsewhere')

    def test_forecast_validation(self):
        body = sample('forecast')
        self.assertEqual(feed.forecast(body)['p24'], 0)
        self.assertTrue(feed.forecast(dict(body, official_signal={'text':'not a reset'}))['watch'])
        for bad in [-1, 21, 101, False, '10', float('nan'), None]:
            body['probabilities']['rounded_24h'] = bad
            with self.assertRaises(ValueError):
                feed.forecast(body)

    def test_expiry_and_alert(self):
        snap = feed.snapshot(self.cache, T)
        self.assertEqual(snap['source'], 'https://codex-reset.com/')
        self.assertEqual(snap['status']['surfaces']['web'], 'unknown')
        self.assertFalse(snap['status']['stale'])
        self.assertEqual(feed.alert(snap, T)['id'], feed.notices(snap, T)[0]['id'])
        snap['forecast']['last'] = T - 22
        self.assertIsNone(feed.alert(snap, T))
        late = feed.snapshot(self.cache, T+151)
        self.assertTrue(late['forecast']['stale'])
        self.assertTrue(late['status']['stale'])
        self.assertIsNone(feed.alert(late, T+151))
        self.assertTrue(feed.status(dict(sample('status-history'), stale=True))['stale'])

    def test_partial_outage_and_recovery(self):
        def partial(name):
            if name == 'timeline':
                raise TimeoutError
            return fetched(name)
        with patch.object(feed, 'fetch', side_effect=partial) as download:
            self.assertFalse(feed.update(self.cache, lambda:T+58))
            download.assert_not_called()
            with self.assertLogs(level='WARNING'):
                feed.update(self.cache, lambda:T+100)
        snap = feed.snapshot(self.cache,T+100)
        self.assertTrue(snap['timeline']['stale'])
        self.assertEqual(len(snap['timeline']['resets']), 1)
        self.assertFalse(snap['forecast']['stale'])
        self.assertIsNone(feed.alert(snap, T+100))
        with patch.object(feed, 'fetch', side_effect=lambda n:(sample(n), T+220, T+400)):
            feed.update(self.cache, lambda:T+230)
        self.assertFalse(feed.snapshot(self.cache,T+230)['timeline']['stale'])

    def test_retries_observe_all_endpoints(self):
        for value in ('660', formatdate(T+660, usegmt=True)):
            err = HTTPError(feed.SOURCE,429,'rate limit',{'Retry-After':value},None)
            cache = {}
            with patch.object(feed, 'fetch', side_effect=err) as download:
                with self.assertLogs(level='WARNING'):
                    feed.update(cache, lambda:T)
                self.assertEqual(cache['pause'], T+660)
                self.assertFalse(feed.update(cache, lambda:T+659))
                self.assertEqual(download.call_count,1)
