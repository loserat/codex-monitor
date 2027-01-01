"""Isolated test fixtures. No dependency on personal data, network or DB."""
import unittest
from datetime import datetime
from unittest.mock import patch

import analytics as a


def epoch(day):
    return int(datetime.fromisoformat(day).timestamp())


NOW = epoch("2026-03-29T12:00:00+02:00")


def report(events=(), limits=(), settings=None, devices=(), news=(), now=NOW):
    return a.analyze(events, limits, settings or {}, devices, news, now)


def sample(offset, used, due=7200):
    return dict(key="codex/300", ts=NOW + offset, used=used, minutes=300, reset=NOW + due)


def samples():
    return [sample((i-5)*800, i*10, 7200+i%2) for i in range(6)]


class Costs(unittest.TestCase):
    def setUp(self):
        self.event = dict(ts=NOW, model="test-model", input=1_000_000, cached=500_000,
                          output=500_000, reasoning=100_000)
        self.price = dict(model="test-model", date="2026-03-29", currency="USD",
                          input=4, cached=2, output=8)
        self.settings = {"prices": [dict(self.price, date="2026-03-30", output=99),
                                     dict(self.price, date="2026-03-01", output=0), self.price],
                         "rates": [{"date": "2026-03-28", "eur_per_usd": .9},
                                   {"date": "2026-04-01", "eur_per_usd": 1}]}

    def test_inclusions_dates_and_currency(self):
        earlier = dict(self.event, ts=epoch("2026-03-28T22:59:59Z"))
        midnight = dict(self.event, ts=epoch("2026-03-28T23:00:00Z"))
        a.price_events([self.event, earlier, midnight], self.settings)
        self.assertEqual(self.event["usd"], 7)
        self.assertEqual(self.event["eur"], 6.3)
        self.assertEqual(earlier["usd"], 3)
        self.assertEqual(midnight["usd"], 7)
        self.price["currency"] = "EUR"
        a.price_events([self.event], self.settings)
        self.assertAlmostEqual(self.event["usd"], 7/.9)

    def test_unknown_is_not_free(self):
        events = [dict(self.event, **kw) for kw in [{"cached": None}, {"input": 1},
                                                     {"write": 100}, {"model": "other"}]]
        a.price_events(events, self.settings)
        self.assertTrue(all(e["usd"] is None and e["eur"] is None for e in events))
        self.settings["rates"] = []
        self.price["write"] = 10
        a.price_events([events[2]], self.settings)
        self.assertEqual(events[2]["usd"], 7.0006)
        self.assertIsNone(events[2]["eur"])


class Analysis(unittest.TestCase):
    def test_local_calendar(self):
        for start, end, hours in [("2026-03-29T00:00:00+01:00", "2026-03-30T00:00:00+02:00", 23),
                                  ("2026-10-25T00:00:00+02:00", "2026-10-26T00:00:00+01:00", 25)]:
            events = [{"total": 1, "ts": ts} for ts in range(epoch(start), epoch(end)+1, 3600)]
            stats = report(events, now=epoch(end))["stats"]
            self.assertEqual(stats["yesterday"], hours)
            self.assertEqual(stats["today"], 1)
            self.assertEqual(stats["week"], 1)
            self.assertEqual(stats["month"], hours+1)

    def test_missing(self):
        stats = report([dict(ts=NOW, total=None)])["stats"]
        self.assertIsNone(stats["month"])
        self.assertIsNone(stats["today"])
        self.assertIsNone(stats["yesterday"])
        self.assertIsNone(report()["stats"]["first"])

    def test_observed_resets(self):
        rows = [sample(-4500, 98, -4000), sample(-3500, 2, 14500),
                sample(-1000, 22, 14501), sample(-500, 1, 17500)]
        data = report(limits=rows + rows[::-1])
        self.assertEqual([x["early"] for x in data["stats"]["resets"]], [True, False])
        self.assertEqual([x["type"] for x in data["alerts"]], ["early", "reset"])
        rows[-1]["plan"] = "new"
        self.assertEqual(len(report(limits=rows)["stats"]["resets"]), 1)

    def test_forecast(self):
        rows = samples()
        f = report(limits=rows*3)["stats"]["forecasts"]["codex/300"]
        self.assertEqual(f["hour"], 45)
        self.assertEqual(f["exhaust"], NOW+4000)
        self.assertEqual(f["risk"], "Hoch")
        self.assertEqual(f["budget"], 50)
        self.assertEqual(report(limits=rows[:5]*10)["stats"]["forecasts"], {})
        self.assertEqual(report(limits=rows, now=NOW+2000)["stats"]["forecasts"], {})
        rows[-2]["used"] = 60
        self.assertEqual(report(limits=rows)["stats"]["forecasts"], {})

    def test_account_wide_thresholds(self):
        rows = [sample(-80, 80, 1200), sample(-20, 96, 1201)]
        args = dict(settings={"disabled": ["75"]})
        alerts = report(limits=rows*2, **args)["alerts"]
        self.assertCountEqual([x["type"] for x in alerts], ["50", "90", "95", "soon"])
        again = report(limits=rows+[sample(-10,96,1200)], **args)["alerts"]
        self.assertEqual(alerts, again)
        self.assertFalse(report(limits=rows, now=NOW+1500)["alerts"])

    def test_alerts(self):
        events = [dict(ts=NOW-i*a.DAY, total=100) for i in range(1,8)]
        events.append(dict(ts=NOW, total=201))
        devices = [{"name":"Test","id":"one","last":NOW-4000, "quality":{"Fehler":2}}]
        news = [dict(id="read", ts=NOW, title="Test", relevant=True)]
        data = report(events, settings={"read":["read"]}, devices=devices, news=news)
        self.assertCountEqual([x["type"] for x in data["alerts"]], ["high", "sync", "source"])


class News(unittest.TestCase):
    def test_rss(self):
        xml = b"""<rss><channel><item><title>Codex usage limits reset</title>
        <description>&lt;b&gt;New&lt;/b&gt;</description><link>https://openai.com/news</link>
        <pubDate>Sun, 20 Dec 2026 03:45:50 GMT</pubDate></item></channel></rss>"""
        item, = a.parse_news(a.BLOG, xml)
        self.assertEqual(item["summary"], "New")
        self.assertEqual(item["category"], "Reset-Hinweis")
        self.assertTrue(item["relevant"])
        with self.assertRaises(ValueError):
            a.parse_news(a.BLOG, xml.replace(b"openai.com", b"untrusted.example"))
        with self.assertRaises(ValueError):
            a.parse_news(a.BLOG, b"<!DOCTYPE rss>" + xml)

    def test_html(self):
        item, = a.parse_news(a.HELP, b"<h1>April 1, 2026</h1><h2>Codex</h2><p>New <b>model</b></p>")
        self.assertEqual(item["category"], "Modell")

    def test_partial_outage(self):
        def fake(source):
            if source == a.STATUS:
                raise TimeoutError
            return [{"id":source, "ts":NOW}]

        with patch.object(a, "_fetch", fake), self.assertLogs("analytics"):
            batch = a.fetch_news()
            self.assertEqual(len(batch), len(a.FEEDS)-1)
            self.assertEqual(batch.failed, [a.STATUS])


class QuotaIndex(unittest.TestCase):
    def test_append_reset_future_and_duplicate(self):
        old = [sample(-15000, 99, -11000)]
        rows = samples() + [sample(500, 0, 18000)]
        first = a.LimitHistory(old)
        index = a.LimitHistory(rows, first)
        self.assertEqual(len(first.rows), 1)
        for t in (NOW-20000, NOW, NOW+501):
            expected = report(limits=rows+old+rows, now=t)
            self.assertEqual(report(limits=index, now=t), expected)
        self.assertEqual(len(report(limits=index)['stats']['resets']), 1)
        self.assertEqual(len(report(limits=index, now=NOW+501)['stats']['resets']), 2)

    def test_planner_boundary_and_undated(self):
        readings = [sample(offset, 10, 8000) for offset in [-10061, -10060, *range(-30, 0)]]
        index = a.LimitHistory(readings + [dict(sample(0, 50), key='x', reset=None)])
        compact = index.dashboard()
        self.assertEqual(compact['limits'][0]['ts'], NOW-10060)
        self.assertEqual(compact['limits'][-1]['key'], 'x')
        self.assertEqual(compact['limit_summary']['codex/300']['count'], len(readings))
        self.assertEqual(a.LimitHistory().dashboard()['limits'], [])


if __name__ == "__main__":
    unittest.main()
