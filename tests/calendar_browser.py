"""Simulate local settings writes, never change the user's planning preferences."""
from pathlib import Path
from datetime import date
import os, sys
from navigation import login, navigate
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.admin import env,url

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    for width in [1440,768,375]:
        page=browser.new_page(viewport={'width':width,'height':900},ignore_https_errors=True,
                              service_workers='block',locale='de-DE',timezone_id='Europe/Berlin',
                              is_mobile=width<800,has_touch=width<800)
        page.set_default_timeout(25000)
        saved={}
        def data(route):
            response=route.fetch()
            if response.status!=200:
                route.fulfill(response=response)
                return
            result=response.json()
            result['settings']['schedule']=saved.get('schedule',{'weekdays':[],'exceptions':{}})
            route.fulfill(response=response,json=result)
        def save(route):
            saved.update(route.request.post_data_json)
            route.fulfill(json={'ok':True})
        page.route('**/api/settings',save)
        page.route('**/api/data*',data)
        page.goto(url)
        login(page, env['DASHBOARD_PASSWORD'])
        expect(page.locator('.weekly')).to_be_visible(timeout=25000)
        page.get_by_role('button', name='Planverlauf', exact=True).click()
        expect(page.locator('.curve-plot')).to_be_visible()
        page.get_by_text('Verlauf ausblenden', exact=True).click()
        page.get_by_role('button',name='Simulieren').click()
        expect(page.locator('.curve-plot')).to_be_visible()
        expect(page.locator('.slot').first).to_be_disabled()
        page.get_by_label('Heute zusätzlich verbrauchen').press('Home')
        expect(page.locator('.slot').first.locator('.day-value b')).to_have_text('0')
        page.get_by_label('Simulation schließen').click()
        assert not saved
        breaks=page.get_by_role('button',name='Auszeiten',exact=True)
        save_button=page.get_by_role('button',name='Speichern',exact=True)
        scope=page.get_by_label('Gültig für')
        dialog=page.locator('dialog.breaks')
        breaks.click()
        today=page.get_by_label('Datum der Auszeit').input_value()
        days=page.locator('.break-days button')
        expect(days).to_have_count(7)
        days.last.click()
        assert (date.fromisoformat(page.get_by_label('Datum der Auszeit').input_value())-date.fromisoformat(today)).days==6
        days.first.click()
        expect(page.get_by_label('Datum der Auszeit')).to_have_value(today)
        assert not saved
        page.get_by_role('button',name='12 h',exact=True).click()
        expect(page.locator('.break-chart b')).to_have_text('12 h eingeplant')
        expect(page.locator('.breaks p')).to_contain_text('50 %')
        assert dialog.evaluate('(d)=>d.scrollWidth<=d.clientWidth+1')
        if os.getenv('SHOTS'):
            page.screenshot(animations='disabled',path=os.environ['SHOTS']+'/auszeit'+str(width)+'.png')
        page.locator('#pause-length').press('ArrowRight')
        expect(page.locator('.duration-label b')).to_have_text('12 h 15 min')
        page.get_by_role('button',name='Nächster Tag', exact=True).click()
        tomorrow=page.get_by_label('Datum der Auszeit').input_value()
        assert tomorrow!=today
        scope.locator('button[data-value="1"]').click()
        page.get_by_role('button',name='Von / bis').click()
        page.get_by_label('Von',exact=True).fill('08:00')
        expect(save_button).to_be_disabled()
        expect(scope.locator('button').first).to_be_disabled()
        page.get_by_label('Von',exact=True).fill('09:00')
        page.get_by_label('Bis',exact=True).fill('13:00')
        expect(page.locator('.break-chart b')).to_have_text('20 h eingeplant')
        expect(page.locator('.breaks p')).to_contain_text('09:00 bis 13:00')
        assert dialog.evaluate('(d)=>d.scrollWidth<=d.clientWidth+1')
        save_button.click()
        expect(dialog).to_have_count(0)
        wkey='w'+str(date.fromisoformat(tomorrow).weekday())
        assert saved['schedule']['breaks']=={today:{'minutes':735},wkey:{'start':540,'minutes':240}}
        expect(page.locator('.slot').first.locator('.paused-hours')).to_contain_text('12 h 15 min')
        expect(page.locator('.slot').nth(1).locator('.paused-hours')).to_contain_text('4 h')
        assert page.locator('.slot').first.evaluate('''d => {
            const box = d.getBoundingClientRect(), pause = d.querySelector('.paused-hours').getBoundingClientRect()
            const check = d.querySelector('.day-label i').getBoundingClientRect()
            const value = d.querySelector('.day-value').getBoundingClientRect()
            return pause.right < box.right && check.right < box.right &&
              (pause.bottom <= value.top || pause.right <= value.left)
        }''')
        if os.getenv('SHOTS'):
            page.screenshot(animations='disabled',path=os.environ['SHOTS']+'/plan'+str(width)+'.png')
        page.get_by_text('Rückgängig',exact=True).click()
        expect(page.locator('.paused-hours')).to_have_count(0)
        breaks.click()
        scope.locator('button[data-value="2"]').click()
        page.get_by_role('button',name='8 h',exact=True).click()
        page.get_by_role('button',name='Abbrechen',exact=True).click()
        assert not saved['schedule'].get('breaks')
        breaks.click()
        scope.locator('button[data-value="2"]').click()
        page.get_by_role('button',name='8 h',exact=True).click()
        save_button.click()
        expect(dialog).to_have_count(0)
        page.reload()
        expect(page.locator('.slot').first.locator('.paused-hours')).to_contain_text('8 h', timeout=25000)
        slot=page.locator('.slot').nth(1)
        expect(slot).to_have_attribute('aria-pressed','true')
        slot.click()
        expect(slot).to_have_attribute('aria-pressed','false')
        page.get_by_text('Rückgängig',exact=True).click()
        expect(slot).to_have_attribute('aria-pressed','true')
        slot.click()
        expect(slot).to_have_attribute('aria-pressed','false')
        page.get_by_text('Kalender',exact=True).click()
        page.get_by_role('button',name='Sa',exact=True).click()
        page.get_by_role('button',name='Nächster Monat').click()
        page.locator('.dates button').nth(2).click()
        if os.getenv('SHOTS'):
            page.screenshot(animations='disabled',path=os.environ['SHOTS']+'/calendar'+str(width)+'.png')
        assert page.locator('dialog').evaluate('(d)=>d.scrollWidth<=d.clientWidth+1')
        page.get_by_role('button',name='Speichern').click()
        expect(page.locator('dialog')).to_have_count(0)
        assert saved['schedule']['breaks']=={'daily':{'minutes':480}}
        assert saved['schedule']['weekdays']==[5]
        assert len(saved['schedule']['exceptions'])==2
        page.reload()
        expect(slot).to_have_attribute('aria-pressed','false',timeout=25000)
        page.get_by_label('Verteilung nach').locator('button[data-value="1"]').click()
        expect(page.locator('.donut small')).to_have_text('Modelle')
        page.locator('.time-totals button').nth(2).click()
        expect(page.get_by_label('Zeitraum', exact=True)).to_have_attribute('data-value', '10')
        # Wait for the selected period before closing the intercepted request context.
        expect(page.locator('.refresh')).to_be_enabled(timeout=25000)
        expect(page.locator('.trend-panel .column').first).to_be_visible(timeout=25000)
        navigate(page, 'Einstellungen')
        page.get_by_text('Abmelden',exact=True).click()
        expect(page.locator('[name=password]')).to_be_visible()
        page.close()
        print('Kalender OK',width)
    browser.close()
