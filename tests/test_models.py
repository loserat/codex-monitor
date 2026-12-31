"""Model statistics use only metered events that are visible after assignment."""
import unittest
from datetime import datetime
import analytics


def ts(iso):
    return int(datetime.fromisoformat(iso).timestamp())


NOW = ts('2026-07-01T04:30:00+02:00')


def record(model, value, **kw):
    event = dict(model=model, ts=NOW, kind='chat', total=value, input=9, cached=4, output=1,
                 reasoning=1, chat='one', project='Test')
    return {**event, **kw}


class ModelHistory(unittest.TestCase):
    def test_time_boundaries_and_session_switch(self):
        before = ts('2026-06-30T21:59:59+00:00')
        events = [record('alpha', 10), record('beta', 10), record('alpha', 10, ts=before),
                  record('beta',10,ts=before+1), record('future',10,ts=NOW+1)]
        data = analytics.model_history(events, NOW)['all']
        self.assertEqual(data['count'], 2)
        self.assertEqual(data['summary']['sessions'], 1)
        self.assertEqual(data['summary']['months'], {'2026-06':10,'2026-07':30})
        self.assertEqual(data['models'][0]['name'], 'alpha')
        self.assertEqual(data['models'][0]['first'], before)
        self.assertEqual(data['models'][0]['last'], NOW)
        self.assertEqual(data['models'][0]['days'], 2)
        self.assertEqual(data['models'][1]['days'], 1)
        self.assertEqual(data['summary']['cached'], 16)
        self.assertEqual(data['summary']['total'], 40)
        self.assertEqual(data['summary']['reasoning'], 4)

    def test_unknowns_and_automation(self):
        data = analytics.model_history([record(None,10,cached=None),record('Unbekannt',10),
                record(' A ',10),record('A',10,kind='agent',chat='two'),
                record('auto',10,kind='guardian',chat='three',project='Büro'),
                record('missing',None),record('unused',0)], NOW)
        self.assertEqual(data['all']['count'],2)
        self.assertEqual(len(data['all']['models']),3)
        self.assertEqual(data['all']['summary']['total'],50)
        self.assertEqual(data['all']['summary']['projects'],2)
        self.assertIsNone(data['all']['summary']['cached'])
        self.assertEqual(data['chats']['summary']['total'],30)
        self.assertEqual(data['chats']['summary']['sessions'],1)
        self.assertEqual(data['chats']['count'],1)
        self.assertEqual(data['chats']['models'][0]['name'],'Unbekannt')
        self.assertEqual(data['chats']['models'][1]['cached'],4)

    def test_no_measurements(self):
        data = analytics.model_history([], NOW)
        self.assertEqual(data['all'], dict(models=[],count=0,summary=None))
        self.assertEqual(data['all'],data['chats'])
