"""Standard price snapshot and calendar-month cost estimates."""
import unittest
from datetime import datetime

from analytics import price_events, usage_totals


def ts(s):
    return int(datetime.fromisoformat(s).timestamp())


NOW = ts("2026-12-31T12:00:00+01:00")


def event(**kw):
    base = dict(ts=NOW, model="gpt-6.1-sol", input=272000, cached=250000, output=1000,
                reasoning=500, write=0, total=273000)
    return dict(base, **kw)


class ReferenceCosts(unittest.TestCase):
    def test_short_long_boundary_cached_and_reasoning(self):
        short, long = event(), event(input=272001, total=273001)
        price_events([short, long], {})
        self.assertEqual(short['price_basis'], 'standard')
        self.assertEqual(short['usd'], .079)
        self.assertAlmostEqual(short['eur'], .079 / 1.0597)
        self.assertEqual(long['price_basis'], 'long')
        self.assertEqual(long['usd'], (22001*4 + 250000*.2 + 1000*15)/1e6)

    def test_incomplete_or_unlisted_stays_unknown(self):
        rows = [event(model=m) for m in ['gemma4','codex-auto-review',None,'gpt-6.1-sol-local']]
        rows += [event(cached=None),event(model='gpt-5.5', write=1),event(cached=272001)]
        price_events(rows, {})
        for row in rows:
            self.assertIsNone(row['usd'])
            self.assertIsNone(row['eur'])

    def test_cache_write_is_not_regular_input(self):
        row = event(model='gpt-6.3-astra', write=2000)
        price_events([row], {})
        self.assertAlmostEqual(row['usd'], (20000*8+250000*.4+2000*10+1000*40)/1e6)

    def test_manual_price_and_fx_are_independent(self):
        row=event(input=300000, total=301000)
        settings={'prices':[dict(date='2027-01-01',model=row['model'],input=3,cached=2,output=5,currency='USD')],
                  'rates':[dict(date='2026-12-31',eur_per_usd=.90)]}
        price_events([row],settings)
        self.assertEqual(row['price_basis'],'long')
        self.assertAlmostEqual(row['eur'],row['usd']*.9)
        settings['prices'][0]['date']='2026-12-31'
        price_events([row],settings)
        self.assertEqual(row['price_basis'],'custom')
        self.assertEqual(row['usd'],.655)
        self.assertAlmostEqual(row['eur'],.655*.9)
        settings['prices'].clear()
        price_events([row],settings)
        self.assertEqual(row['price_basis'],'long')

    def test_calendar_and_partial_amounts(self):
        rows=[event(ts=ts('2026-11-30T22:59:59+00:00')),event(ts=ts('2026-11-30T23:00:00+00:00')),
              event(model='unknown',ts=NOW-86400),event(),event(ts=NOW+1)]
        price_events(rows,{})
        stats,_=usage_totals(rows,NOW)
        costs=stats['api_cost']
        self.assertAlmostEqual(costs['month']['eur'],.158/1.0597)
        self.assertTrue(costs['month']['partial'])
        self.assertTrue(costs['week']['partial'])
        self.assertFalse(costs['today']['partial'])
        self.assertIsNone(costs['yesterday']['eur'])
        self.assertIsNone(usage_totals([],NOW)[0]['api_cost']['month']['eur'])
