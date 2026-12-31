import unittest
import analytics as a

NOW = 1800000000


def article(title, source=a.CHANGELOG, summary='', **kw):
    return dict(dict(source=source, title=title, summary=summary, ts=NOW, id=source+title), **kw)


class NewsFocus(unittest.TestCase):
    def test_release_and_preview(self):
        rows=a.news_view([article('Codex CLI Release: 0.180.0', summary='New models and pricing'),
                          article('0.180.0',a.GITHUB),
                          article('0.181.0-alpha.34',a.GITHUB,summary='Codex release'),
                          article('0.182.0',a.GITHUB)], NOW)
        self.assertEqual([x['relevant'] for x in rows],[True,False,False,True])
        self.assertEqual(rows[0]['category'],'Version')
        self.assertEqual(rows[2]['category'],'Vorabversion')
        self.assertEqual(rows[3]['version'],'0.182.0')

    def test_focus_includes_product_news_not_status_history(self):
        for item in [article('Retiring GPT-5.6 Sol in Codex',a.HELP),
                     article('Introducing GPT‑6.3 Astra',a.BLOG),
                     article('Codex usage limits reset',a.BLOG),
                     article('Codex not responding',a.STATUS,'Status: Investigating')]:
            self.assertTrue(a.classify_news(item)['relevant'],item)
        for item in [article('The new ChatGPT for Financial Services with GPT-6.3 Astra',a.BLOG),
                     article('Is insurance the answer?',a.BLOG,'Prices have increased.'),
                     article('How our customers use Codex', a.BLOG,'Codex helps teams'),
                     article('Elevated Codex errors',a.STATUS,'Status: Resolved Codex is back.'),
                     article('Account creation issue',a.STATUS,'Status: Investigating')]:
            self.assertFalse(a.classify_news(item)['relevant'],item)
        self.assertEqual(a.classify_news(article('Codex',a.STATUS,'Status: Resolved'))['category'],'Behoben')
        self.assertFalse(a.news_view([article('Codex',ts=NOW+1)],NOW))

    def test_notification_id_read_and_legacy(self):
        news=a.news_view([article('Codex app',id='a')],NOW)
        ids=a.news_read_ids(news,['other',a._identifier('news','a'),'a'])
        self.assertEqual(ids,['other','a'])
        def alerts(read):
            return a.analyze([],[],{'read':read},[],news,NOW)['alerts']
        self.assertEqual(alerts([])[0]['id'],'a')
        self.assertEqual(alerts(ids),[])
        self.assertEqual(alerts(['other'])[0]['id'],'a')
