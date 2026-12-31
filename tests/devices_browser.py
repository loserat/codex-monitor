"""Inject two local profiles in an isolated tab. Never pair or save to the running monitor."""
import os
import sys
import time
from pathlib import Path
from navigation import login, navigate
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.admin import env,url

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(viewport=dict(width=1440,height=900),ignore_https_errors=True,service_workers='block',
                          timezone_id='Europe/Berlin',locale='de-DE',reduced_motion='reduce')
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_default_timeout(10000)
    saved={}
    def data(route):
        response=route.fetch()
        if response.status!=200:
            return route.fulfill(response=response)
        t=int(time.time())
        payload=response.json()
        payload.update(events=[],devices=[],unmeasured=[],projects=[])
        payload['settings']['schedule']=saved.get('schedule',dict(weekdays=[],exceptions={}))
        payload['stats'].update(today=750,week=750,month=750,yesterday=None)
        for id,name,project,n in [('one','Mac mini','Haus',250),('two','MacBook Pro','Büro',500)]:
            payload['devices'].append(dict(id=id,name=name,last=t,quality={},revoked=False,
                stats=dict(today=n,week=n,month=n,yesterday=None,first=t,projects=1,chats=1,last_activity=t)))
            payload['events'].append(dict(id=id,device=name,device_id=id,path_id=id,project=project,chat=id,
                kind='chat',ts=t,total=n,input=n,output=0,cached=0,previous=False,model='test',eur=None,usd=None))
            payload['projects'].append(dict(path_id=id,device=name,device_id=id,original=project,name=project,
                display=project,assignment={},group='',hidden=False))
        payload['limits']=[dict(key='codex/10080',minutes=10080,plan='prolite',ts=t-3600+i*600,
                                reset=t+250000,used=14+i) for i in range(7)]
        payload['stats']['forecasts']={}
        route.fulfill(response=response,json=payload)
    def save(route):
        saved.update(route.request.post_data_json)
        route.fulfill(json={'ok':True})
    def shot(name):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        if os.getenv('SHOTS'):
            page.screenshot(path=os.environ['SHOTS']+'/'+name+'.png',animations='disabled')
    def scope(name):
        page.locator('.sync-state').click()
        page.locator('.source-options button').filter(has_text=name).first.click()
        expect(page.locator('.sync-state')).to_contain_text(name)
    page.route('**/api/settings',save)
    page.route('**/api/code',lambda r:r.abort())
    page.route('**/api/data*',data)
    page.goto(url)
    login(page, env['DASHBOARD_PASSWORD'])
    expect(page.locator('.recent-total')).to_contain_text('+6')
    expect(page.locator('.recent-hint')).to_contain_text('Tempo')
    page.locator('.recent-change').click()
    expect(page.get_by_label('Zeitraum für Wochenlimit')).to_have_attribute('data-value', '5h')
    page.locator('.wordmark').click()
    expect(page.locator('.time-totals b').first).to_have_text('750')
    page.locator('.sync-state').click()
    shot('choose')
    page.keyboard.press('Escape')
    page.get_by_label('Verteilung nach').locator('button[data-value="0"]').click()
    scope('MacBook Pro')
    expect(page.locator('.time-totals b').first).to_have_text('500')
    expect(page.locator('.weekly .machined b')).to_have_text('80%')
    expect(page.locator('.legend-list')).to_contain_text('Büro')
    expect(page.locator('.legend-list')).not_to_contain_text('Haus')
    page.get_by_text('Kalender',exact=True).click()
    page.get_by_role('button',name='Budget & Reserve',exact=True).click()
    page.get_by_label('Budgetverteilung').locator('button[data-value="early"]').click()
    page.get_by_label('Wochenreserve').press('Home')
    page.get_by_label('Wochenreserve').press('ArrowRight')
    expect(page.locator('.plan-settings > small').first).to_contain_text('79 Pkt.')
    shot('new-plan')
    page.get_by_role('button',name='Speichern',exact=True).click()
    expect(page.locator('.plan-note')).to_contain_text('1 % Reserve')
    assert saved['schedule']['strategy']=='early' and saved['schedule']['reserve']==1
    expect(page.locator('.weekly .machined b')).to_have_text('80%')
    navigate(page, 'Projekte')
    expect(page.locator('.tablerow')).to_have_count(1)
    expect(page.locator('.tablerow')).to_contain_text('MacBook Pro')
    scope('Alle Geräte')
    expect(page.locator('.tablerow')).to_have_count(2)
    scope('Mac mini')
    expect(page.locator('.tablerow')).to_contain_text('Haus')
    page.locator('.sync-state').click()
    page.get_by_text('Gerät verbinden oder verwalten').click()
    expect(page.locator('.devices section')).to_have_count(2)
    expect(page.locator('.connect-device li:nth-child(2) code')).not_to_contain_text('nicht verfügbar')
    command = page.locator('.connect-device li:first-child code')
    expect(command).to_contain_text('python3 -I - --collector https://')
    page.get_by_role('button',name='Windows',exact=True).click()
    expect(command).to_contain_text('curl.exe')
    expect(command).to_contain_text('py -3 -I - --collector https://')
    expect(command).to_contain_text('--fingerprint ')
    assert '--auto' in command.text_content() and '--password' not in command.text_content()
    shot('device-list')
    for w in [768,375,320]:
        page.set_viewport_size(dict(width=w,height=850))
        shot('device-list'+str(w))
    page.set_viewport_size(dict(width=375,height=812))
    page.locator('.devices section').last.get_by_text('Projekte ansehen').click()
    expect(page.locator('.tablerow')).to_contain_text('Büro', timeout=30000)
    expect(page.get_by_label('Zeitraum',exact=True)).to_have_attribute('data-value', '8')
    page.locator('.wordmark').click()
    page.locator('.sync-state').click()
    shot('choose375')
    page.keyboard.press('Escape')
    scope('Alle Geräte')
    expect(page.locator('.time-totals b').first).to_have_text('750')
    shot('overview375')
    page.get_by_text('Kalender',exact=True).click()
    page.get_by_role('button',name='Budget & Reserve',exact=True).click()
    assert page.locator('dialog').evaluate('(d)=>d.scrollWidth<=d.clientWidth+1')
    page.get_by_role('button',name='Abbrechen').click()
    navigate(page, 'Einstellungen')
    page.get_by_text('Abmelden',exact=True).click()
    expect(page.locator('[name=password]')).to_be_visible()
    browser.close()
    assert not errors,errors
    print('OK · Gerätefilter, Projekte, Tageswerte, gemeinsames Kontingent, 5h-Verlauf, Reserve und Geräteansicht')
