"""News feed checks. All read-state changes remain in the test browser."""
import os
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from navigation import login, navigate
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url

# Aggregating the full local inventory can exceed the five-second assertion default.
expect.set_options(timeout=25000)
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(viewport=dict(width=1440,height=900),ignore_https_errors=True,service_workers='block',
                          timezone_id='Europe/Berlin',locale='de-DE',reduced_motion='reduce')
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_default_timeout(25000)
    saved=[]
    items=[]
    def intercept(route):
        req=route.request
        if '/api/settings' in req.url and req.method=='POST':
            assert list(req.post_data_json)==['read']
            saved.append(req.post_data_json['read'])
            return route.fulfill(json={'ok':True})
        if '/api/data' in req.url:
            response=route.fetch()
            if response.status!=200:
                return route.fulfill(response=response)
            data=response.json()
            items[:]=data['news']
            if saved:
                data['settings']['read']=saved[-1]
            return route.fulfill(response=response,json=data)
        if req.method=='GET' or req.url.split('/')[-1] in ('login','logout'):
            return route.continue_()
        route.abort()
    page.route('**/api/**',intercept)
    def shot(name):
        page.mouse.move(0,0)
        page.wait_for_timeout(200)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),name
        if os.getenv('SHOTS'):
            page.screenshot(path=os.environ['SHOTS']+'/'+name+'.png',animations='disabled')
    page.goto(url+'/#news')
    login(page,env['DASHBOARD_PASSWORD'])
    rows=page.locator('.news-stream article')
    expect(page.locator('.news-tabs button').first).to_have_attribute('aria-pressed','true')
    focus=[n for n in items if n['relevant'] and n['ts']>int(time.time())-30*86400]
    print('Fokus',len(focus),'Archiv',len(items),flush=True)
    expect(rows).to_have_count(min(len(focus),12))
    expect(page.locator('.news-stream [data-topic=Vorabversion]')).to_have_count(0)
    for w in [1440,1200,1024,768,390,375,320]:
        page.set_viewport_size(dict(width=w,height=900))
        page.emulate_media(color_scheme='dark' if w in (1024,375) else 'light')
        shot('focus'+str(w))
    page.set_viewport_size(dict(width=1440,height=900))
    page.locator('.news-tabs button').last.click()
    expect(rows).to_have_count(min(12,len(items)))
    if len(items)>12:
        page.locator('.news-more').click()
        expect(rows).to_have_count(min(24,len(items)))
    assert not saved
    page.evaluate('scrollTo(0,0)')
    query=page.get_by_label('Alle Meldungen durchsuchen')
    query.fill('no-matching-fake-headline-zzz')
    expect(rows).to_have_count(0)
    page.get_by_text('Filter löschen',exact=True).click()
    expect(query).to_have_value('')
    page.locator('.source-panel button').filter(has_text='GitHub').click()
    assert rows.count() and all('GitHub' in txt for txt in rows.all_text_contents())
    page.get_by_label('Meldungen',exact=True).locator('button[data-value="Vorabversionen"]').click()
    if rows.count():
        shot('previews')
    page.get_by_text('Filter löschen',exact=True).click()
    saved.append(['another-alert'])
    page.reload()
    expect(page.locator('.news-tabs button').first).to_be_visible()
    if focus:
        rows.first.locator('.news-mark').click()
        expect(rows.first).to_have_attribute('data-read','true')
        assert set(saved[-1])=={'another-alert',focus[0]['id']}
        page.get_by_role('button',name='Rückgängig').click()
        expect(rows.first).to_have_attribute('data-read','false')
        page.get_by_label('Ungelesen',exact=True).check()
        page.locator('.mark-batch').click()
        expect(rows).to_have_count(0)
        assert set(saved[-1])=={'another-alert',*(n['id'] for n in focus)}
        page.get_by_role('button',name='Rückgängig').click()
        expect(rows.first).to_be_visible()
        assert saved[-1]==['another-alert']
    model=page.locator('.story-model').first
    if model.count():
        name=model.inner_text().split('·')[-1].strip()
        model.click()
        expect(page.locator('.model-focus h2')).to_have_text(name)
    navigate(page,'Einstellungen')
    page.get_by_text('Abmelden',exact=True).click()
    expect(page.locator('[name=password]')).to_be_visible()
    browser.close()
    assert not errors,errors
    print('OK · Fokus, Archiv, Suche, Filter, Lesestatus, Sammelaktion und Rückgängig in sieben Breiten')
