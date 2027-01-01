"""Read-only quota snapshots shared by the dashboard and the archive."""
from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import chain, pairwise
from operator import itemgetter
from threading import Lock

timestamp = itemgetter('ts')


def observed_reset(before, after):
    """Only call a reset observed if the readings support a drop and a new window."""
    old, new = before.get("reset"), after.get("reset")
    if not old or not new or new <= old + 60 or after["used"] >= before["used"]:
        return None
    if before.get("plan") != after.get("plan") or before.get("minutes") != after.get("minutes"):
        return None
    early = after["ts"] < old - 60
    if early and after["used"] > 5:
        return None
    return {"ts": after["ts"], "key": after["key"], "early": early}


class LimitHistory:
    """The database already enforces a unique reading per (meter, second)."""

    @classmethod
    def from_samples(cls, samples):
        """Normalize unsorted or duplicate input outside the database."""
        unique = {(row['key'], row['ts']): row for row in samples if row.get('used') is not None}
        return cls(sorted(unique.values(), key=timestamp))

    def __init__(self, rows=(), previous=None):
        grouped = defaultdict(list)
        strings = {}
        for row in rows:
            # JSON decoding otherwise allocates a separate string per sample.
            for field in ('key', 'plan'):
                value = row.get(field)
                if value:
                    row[field] = strings.setdefault(value, value)
            grouped[row['key']].append(row)
        self.rows = (previous.rows if previous else ()) + tuple(rows)
        self.meters = previous.meters.copy() if previous else {}
        self.resets = previous.resets.copy() if previous else {}
        for key, additions in grouped.items():
            prior = self.meters.get(key, ())
            self.meters[key] = prior + tuple(additions)
            pairs = pairwise(chain(prior[-1:], additions))
            changes = tuple(r for a, b in pairs if (r := observed_reset(a, b)))
            self.resets[key] = self.resets.get(key, ()) + changes

    def windows(self, now):
        for key, rows in self.meters.items():
            end = bisect_right(rows, now, key=timestamp)
            if end:
                resets = self.resets[key]
                yield key, rows[:end], resets[:bisect_right(resets, now, key=timestamp)]

    def dashboard(self):
        # Keep the entire last window, including the planner's one-minute
        # reset tolerance, plus the first page of the account history.
        recent = self.rows[-15:]
        readings = []
        summary = {}
        for key, rows in self.meters.items():
            last = rows[-1]
            start = len(rows) - 1
            if last['reset'] and last['minutes']:
                start = min(start, bisect_left(rows, last['reset'] - last['minutes'] * 60 - 60, key=timestamp))
            start = min(start, bisect_left(rows, recent[0]['ts'], key=timestamp))
            readings.extend(rows[start:])
            summary[key] = dict(count=len(rows), first=rows[0]['ts'])
        return dict(limits=sorted(readings, key=timestamp), limit_summary=summary,
                    limit_recent=recent, limit_count=len(self.rows))


class HistoryStore:
    """Only /sync inserts readings. Publish complete, immutable snapshots.

    Detect duplicates, out-of-order imports and concurrent inserts using
    the database row count. Never hold the lock while serving responses.
    """

    def __init__(self):
        self.lock = Lock()
        self.snapshot = LimitHistory()

    def read(self, conn):
        with self.lock:
            old = self.snapshot
            size = conn.execute('select count(*) as n from limits').fetchone()['n']
            if size == len(old.rows):
                return old
            if old.rows and size > len(old.rows):
                tail = [r['payload'] for r in conn.execute(
                    'select payload from limits where ts > %s order by ts,id', (old.rows[-1]['ts'],))]
                if len(old.rows) + len(tail) == size:
                    self.snapshot = LimitHistory(tail, old)
                    return self.snapshot
            rows = [r['payload'] for r in conn.execute('select payload from limits order by ts,id')]
            self.snapshot = LimitHistory(rows)
            return self.snapshot
