"""Check the real data paths and exercise failure modes in a local browser response only."""
import os
import sys
import time
from pathlib import Path
from navigation import login, navigate
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(viewport=dict(width=1440,height=900),ignore_https_errors=True,service_workers='block',
                          timezone_id='Europe/Berlin',locale='de-DE',reduced_motion='reduce')
    errors=[]
    outbound=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('request',lambda r: outbound.append(r.url) if not r.url.startswith(url+'/') else None)
    page.set_default_timeout(10000)
    page.route('**/api/settings',lambda r:r.abort())
    mode='real'
    def data(route):
        response=route.fetch()
        if response.status!=200 or mode=='real':
            return route.fulfill(response=response)
        content=response.json()
        t=int(time.time())
        item=dict(until=t+300,ts=t-30,stale=mode=='offline')
        content['codex_reset']=dict(source='https://codex-reset.com/',
            forecast=dict(item,p24=0,p48=100,watch=True,last=t-400,confidence='low'),
            status=dict(item,state='partial_outage',surfaces=dict(cli='operational',web='unknown')),
            timeline=dict(item,resets=[],grants=[]))
        route.fulfill(response=response,json=content)
    page.route('**/api/data*',data)
    def shot(name):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),name
        if os.getenv('SHOTS'):
            page.screenshot(path=os.environ['SHOTS']+'/'+name+'.png',animations='disabled')
    page.goto(url)
    login(page, env['DASHBOARD_PASSWORD'])
    strip=page.locator('.reset-strip')
    expect(strip.locator('.reset-credit')).to_have_attribute('href','https://codex-reset.com/')
    numeric=strip.locator('.global-odds b').all_text_contents()
    strip.locator('button').click()
    panel=page.locator('.global-panel')
    expect(panel).to_be_visible()
    assert numeric==panel.locator('.probability b').all_text_contents()
    expect(panel.locator('.global-heading a')).to_have_attribute('href','https://codex-reset.com/')
    panel.locator('summary').click()
    expect(panel.locator('.global-history')).to_be_visible()
    for w in [1440,1024,768,375,320]:
        page.set_viewport_size(dict(width=w,height=970))
        page.emulate_media(color_scheme='dark' if w in (1024, 375) else 'light')
        shot('resets'+str(w))
    navigate(page, 'News')
    page.get_by_label('Meldungen',exact=True).locator('button[data-value="Sonderresets"]').click()
    assert all('codex-reset.com' in text for text in page.locator('article').all_text_contents())
    shot('news320')
    page.set_viewport_size(dict(width=1440,height=900))
    shot('news1440')
    for mode in ('watch','offline'):
        page.locator('.wordmark').click()
        expect(strip).to_be_visible(timeout=30000)
        page.reload()
        expect(strip).to_be_visible(timeout=30000)
        if mode=='watch':
            expect(strip).to_contain_text('0 %')
            expect(strip).to_contain_text('100 %')
            expect(strip).to_contain_text('Teilausfall')
            expect(strip).to_contain_text('Hinweis aktiv')
        else:
            expect(strip.locator('.global-odds b')).to_have_count(0)
            expect(strip.locator('.codex-service')).to_have_count(0)
        for w in (1440,768,375,320):
            page.set_viewport_size(dict(width=w,height=830))
            title=strip.locator('.global-heading').bounding_box()
            credit=strip.locator('a').bounding_box()
            assert title['x']+title['width']<=credit['x']+1,(w,title,credit)
            shot(mode+str(w))
        strip.locator('button').click()
        expect(panel).to_contain_text('noch unbestätigt' if mode=='watch' else 'Prognose veraltet')
    navigate(page, 'Einstellungen')
    page.get_by_text('Abmelden',exact=True).click()
    expect(page.locator('[name=password]')).to_be_visible()
    browser.close()
    assert not errors,errors
    assert not outbound,outbound
    print('OK · Öffentliche Prognose, Status, Verlauf, Quellenangaben, News, Ausfall und keine externen Browseranfragen')
