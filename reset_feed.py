"""Public Codex Reset readings. No account data or collector credentials enter this client."""
import json
import logging
import re
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

SOURCE = 'https://codex-reset.com/'
AGENT = 'Codex-Monitor/0.1.0 (private personal dashboard)'
# Minimum refresh interval and maximum acceptable age of the source measurement.
FEEDS = {'forecast': (75, 600), 'timeline': (90, 900), 'status-history': (300, 1800)}
STATES = ('operational', 'degraded_performance', 'degraded', 'partial_outage',
          'major_outage', 'under_maintenance', 'outage', 'unknown')
SURFACES = ('desktop', 'cli', 'api', 'vscode', 'web')
MAX_BYTES = 2 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError('Keine Weiterleitung externer Abfragen')


def stamp(value):
    if not isinstance(value, str):
        raise ValueError('Zeitstempel fehlt')
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        raise ValueError('Zeitzone fehlt')
    return int(dt.timestamp())


def percent(value):
    if type(value) not in (int, float) or not 0 <= value <= 100:
        raise ValueError('Ungültige Wahrscheinlichkeit')
    return value


def forecast(body):
    ts = stamp(body['updated_at'])
    probabilities = body['probabilities']
    p24 = percent(probabilities['rounded_24h'])
    p48 = percent(probabilities['rounded_48h'])
    last = stamp(body['last_reset_at']) if body.get('last_reset_at') else None
    if p24 > p48 or (last and last > ts + 60):
        raise ValueError('Widersprüchliche Prognose')
    confidence = body.get('confidence')
    return dict(ts=ts, p24=p24, p48=p48, last=last,
                confidence=confidence if confidence in ('low', 'medium', 'high') else None,
                watch=isinstance(body.get('official_signal'), dict))


def timeline(body):
    ts = stamp(body['updated_at'])
    if not isinstance(body['events'], list):
        raise ValueError('Erwartet eine Ereignisliste')
    events = {}
    for row in body['events']:
        # A teaser can also be marked "announced". Require independent confirmation flags.
        if not isinstance(row, dict) or row.get('confirmed') is not True or row.get('preview'):
            continue
        if row.get('banked_grant') is True:
            kind = 'grant'
        elif (row.get('group') == 'reset' and row.get('announcement_state') == 'announced'
              and row.get('banked_grant') is False and not row.get('banked_state')):
            kind = 'reset'
        else:
            continue
        try:
            when = stamp(row.get('announced_at'))
        except ValueError:
            continue
        if when > ts + 60:
            continue
        url = row.get('url')
        if not isinstance(url, str) or not re.fullmatch(
                r'https://(?:www\.)?(?:x\.com|twitter\.com)/[a-zA-Z0-9_]{1,30}/status/[0-9]{1,30}', url):
            url = SOURCE + 'timeline/'
        events[kind, when] = dict(ts=when, kind=kind, url=url)
    ordered = sorted(events.values(), key=lambda event: -event['ts'])
    return dict(ts=ts, resets=[e for e in ordered if e['kind'] == 'reset'][:5],
                grants=[e for e in ordered if e['kind'] == 'grant'][:1])


def status(body):
    def state(raw):
        return raw if raw in STATES else 'unknown'
    current = body['current']
    surfaces = {row['id']: state(row.get('status')) for row in body['surfaces']
                if isinstance(row, dict) and row.get('id') in SURFACES}
    return dict(ts=stamp(body['checked_at']), state=state(current.get('codex')),
                surfaces=surfaces, stale=body.get('stale') is not False)


def fetch(name):
    if name not in FEEDS:
        raise ValueError('Unbekannte Quelle')
    request = Request(SOURCE + 'api/' + name, headers={'User-Agent': AGENT, 'Accept': 'application/json'})
    with build_opener(NoRedirect).open(request, timeout=8) as response:
        raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES or response.headers.get_content_type() != 'application/json':
            raise ValueError('Ungültige Antwort')
        body = json.loads(raw)
        checked = response.headers.get('x-published-checked-at')
        expires = response.headers.get('x-published-expires-at')
        return body, stamp(checked) if checked else None, stamp(expires) if expires else None


def retry_at(error, now):
    value = (error.headers or {}).get('Retry-After', '').strip()
    if value.isdigit() and len(value) < 11:
        return now + max(60, int(value))
    try:
        return max(now + 60, int(parsedate_to_datetime(value).timestamp()))
    except (ValueError, TypeError, OverflowError):
        return now + 900


def update(cache, clock=time.time):
    """Update due feeds independently. Persist the backoff with the local cache."""
    if cache.get('pause', 0) > clock():
        return False
    changed = False
    for name, (interval, age) in FEEDS.items():
        old = cache.get(name, {})
        if old.get('next', 0) > clock():
            continue
        changed = True
        try:
            body, checked, expires = fetch(name)
            item = {'forecast': forecast, 'status-history': status, 'timeline': timeline}[name](body)
            now = int(clock())
            if item['ts'] > now + 90 or (checked and checked > now + 90):
                raise ValueError('Messung liegt in der Zukunft')
            if item['ts'] < old.get('item', {}).get('ts', 0):
                raise ValueError('Ältere Kopie')
            item['until'] = min(item['ts'] + age, (checked or now) + age, expires or now + age)
            cache[name] = dict(item=item, next=now + interval)
        except Exception as exc:
            now = int(clock())
            cache[name] = dict(old, failed=True, next=now + max(120, interval))
            logging.warning('Codex Reset %s: %s', name, type(exc).__name__)
            if isinstance(exc, HTTPError) and exc.code == 429:
                cache['pause'] = retry_at(exc, now)
                break
    return changed


def snapshot(cache, now):
    result = {'source': SOURCE}
    for name in FEEDS:
        entry = cache.get(name, {})
        item = entry.get('item')
        if item:
            stale = bool(entry.get('failed') or item.get('stale') or item['until'] <= now)
            result['status' if name == 'status-history' else name] = dict(item, stale=stale)
    return result


def notices(feed, now):
    """Only dated, verified announcements. Neither a probability nor a watch is an event."""
    history = feed.get('timeline', {})
    items = []
    for event in history.get('resets', [])[:3] + history.get('grants', []):
        ts = event['ts']
        if not 0 <= now - ts <= 7 * 86400:
            continue
        reset = event['kind'] == 'reset'
        title = 'Globaler Codex-Sonderreset gemeldet' if reset else 'Zusätzliches Reset-Guthaben gemeldet'
        summary = ('Der Zeitpunkt bezeichnet die öffentliche Meldung. Ob dein Kontingent erneuert wurde, '
                   'zeigen deine Kontomessungen.' if reset else
                   'Ein zusätzliches Guthaben wurde gemeldet. Ob du es erhalten hast, siehst du in Codex. '
                   'Der reguläre Reset bleibt davon unabhängig.')
        items.append(dict(id=f"global-{event['kind']}-{ts}", ts=ts, source='codex-reset.com',
                          title=title, summary=summary, url=event['url'], relevant=True,
                          category='Sonderreset' if reset else 'Reset-Guthaben'))
    return items


def alert(feed, now):
    f = feed.get('forecast')
    history = feed.get('timeline')
    if not f or f['stale'] or not history or history['stale']:
        return None
    last = f['last']
    if (last and 0 <= now - last < 86400 and history['resets']
            and history['resets'][0]['ts'] == last):
        return dict(id=f'global-reset-{last}', type='global_reset', ts=last,
                    text='Globaler Sonderreset gemeldet · Kontostand separat prüfen')
    return None
