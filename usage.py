"""One shared snapshot of project assignments, pricing and usage history."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
from threading import Lock

import analytics


def project_sources(rows, labels, overrides):
    """Apply device-local assignments without changing the collector event identity."""
    events, projects = [], {}
    owners = defaultdict(set)
    explicit = set()
    for row in rows:
        event, device = row['payload'], row['device']
        original = event['path_id']
        key = sha256((device + ':' + original).encode()).hexdigest()
        if key not in projects:
            # Settings from versions before per-device assignments still apply.
            override = overrides.get(key, overrides.get(original, {}))
            if override.get('name'):
                explicit.add(key)
            projects[key] = dict(path_id=key, device_id=device, device=labels[device],
                                 original=event['project'], name=override.get('name') or event['project'],
                                 group=override.get('group', ''), hidden=override.get('hidden', False),
                                 assignment=override)
        project = projects[key]
        if not project['hidden']:
            owners[project['name']].add(device)
            event.update(path_id=key, device_id=device, device=labels[device])
            events.append(event)
    for key, project in projects.items():
        name = project['name']
        if key not in explicit and len(owners[name]) > 1:
            name += ' · ' + project['device']
        project['display'] = name
    for event in events:
        event['project'] = projects[event['path_id']]['display']
    return events, list(projects.values())


class UsageSnapshot:
    def __init__(self, rows, labels, settings, now):
        self.events, self.projects = project_sources(rows, labels, settings['projects'])
        self.measured = [e for e in self.events if e['total'] is not None]
        chats = {e['chat'] for e in self.measured}
        self.unmeasured = [e for e in self.events if e['total'] is None and e['chat'] not in chats]
        analytics.price_events(self.measured, settings)
        self.totals, self.daily = analytics.usage_totals(self.measured, now)
        self.models = analytics.model_history(self.measured, now)
        self.devices = {}
        by_device = defaultdict(list)
        for event in self.measured:
            by_device[event['device_id']].append(event)
        for device in labels:
            records = by_device[device]
            models, totals = self.models, self.totals
            if len(labels) > 1:
                models = analytics.model_history(records, now)
                totals, _ = analytics.usage_totals(records, now)
            self.devices[device] = dict(totals, model_history=models,
                                        projects=len({r['project'] for r in records}),
                                        chats=len({r['chat'] for r in records if r['kind']=='chat'}),
                                        last_activity=records[-1]['ts'] if records else None)

    def select(self, start, end, before):
        # The comparison flag belongs to the request, never to the shared row.
        def day(event):
            return analytics.local_day(event['ts'])

        def period(rows, first):
            left = bisect_left(rows, first, key=day) if first else 0
            right = bisect_right(rows, end, lo=left, key=day)
            return rows[left:right]

        selected = [dict(e, previous=bool(start and day(e) < start)) for e in period(self.measured, before)]
        unmeasured = [dict(e, previous=False, eur=None, usd=None) for e in period(self.unmeasured, start)]
        return selected, unmeasured


class UsageStore:
    """Read counts and rows in the same repeatable-read transaction.

    Event IDs are insert-only. The local host transition also changes the
    device set. Keep live reports, alert times and news outside this cache.
    """
    def __init__(self):
        self.lock = Lock()
        self.key = self.snapshot = None
        self.valid_from = 0

    def read(self, conn, devices, host, settings, now):
        names = Counter(d['name'] for d in devices)
        for device in devices:
            if names[device['name']] > 1:
                device['name'] += ' · ' + device['id'][:6]
        labels = {d['id']: d['name'] for d in devices}
        where = ' from events where (%s::text is null or device=%s)'
        with self.lock:
            count = conn.execute('select count(*) as n' + where, (host, host)).fetchone()['n']
            key = (host, labels, count, settings['projects'], settings['prices'], settings['rates'],
                   analytics.local_day(now))
            if self.key == key and self.valid_from <= now:
                return self.snapshot
            rows = conn.execute('select payload,device' + where + ' order by ts', (host, host))
            usage = UsageSnapshot(rows, labels, settings, now)
            # A future-dated event must enter the totals at its own timestamp.
            if not usage.measured or usage.measured[-1]['ts'] <= now:
                self.key, self.snapshot = key, usage
                self.valid_from = usage.measured[-1]['ts'] if usage.measured else 0
            return usage
