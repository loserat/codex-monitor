"""Inject account limits only into an isolated Chromium page. Never send test readings."""
from pathlib import Path
import os
import re
import sys
import time
from navigation import login, navigate
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900}, ignore_https_errors=True,
                            service_workers='block', locale='de-DE', timezone_id='Europe/Berlin')
    page.set_default_timeout(10000)
    page.clock.install()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    mode = 'both'
    requests = []
    archive = []

    def history(route):
        requests.append(route.request.url.split('?')[-1])
        if 'key=' in requests[-1]:
            return route.fulfill(json=[[r['ts'], r['used']] for r in archive if r['key']=='codex/10080'])
        return route.fulfill(json=archive[:-15][::-1])


    def readings(route):
        response = route.fetch()
        if response.status != 200:
            return route.fulfill(response=response)
        result = response.json()
        t = int(time.time())
        week = dict(ts=t, minutes=10080, key='codex/10080', used=21.5, reset=t+250000, plan='test')
        short = dict(ts=t, minutes=300, key='codex/300', used=37.25, reset=t+30, plan='test')
        result['limits'] = [
            dict(week, ts=t-19000, used=2),
            dict(week, ts=t-9000, used=17.25),
            dict(short, ts=t-600, used=29),
            short, week
        ] if mode == 'both' else [dict(short,reset=t+500), dict(short,key='separat/300',used=90,reset=t+500)]
        archive[:] = [dict(week, ts=t-900000+i, used=i) for i in range(13)] + result['limits']
        result['limit_count'] = len(archive)
        result['limit_recent'] = archive[-15:]
        result['limit_summary'] = {'codex/10080': dict(count=16, first=archive[0]['ts'])}
        result['stats']['forecasts'] = {}
        route.fulfill(response=response, json=result)

    page.route('**/api/settings', lambda route: route.abort())
    page.route('**/api/data*', readings)
    page.route('**/api/limits?*', history)
    page.goto(url)
    login(page, env['DASHBOARD_PASSWORD'])
    week = page.locator('.weekly')
    short = page.locator('.five-hour')
    expect(page.locator('.readings .until-reset')).to_have_count(2, timeout=20000)
    expect(week.locator('.machined b')).to_have_text('78,5%')
    expect(short.locator('.machined b')).to_have_text('62,75%', timeout=20000)
    expect(short).to_contain_text('37,25 % verbraucht')
    expect(short.locator('.until-reset strong')).to_have_text(re.compile(r'^00:00:\d\d$'))
    expect(week.locator('.until-reset strong')).to_contain_text('2 T')
    for width in [1440, 1024, 768, 375, 320]:
        page.set_viewport_size(dict(width=width, height=800))
        page.emulate_media(color_scheme='dark' if width in (1024, 375) else 'light')
        assert page.locator('.limit-reading').evaluate_all('''a => a.length===2 &&
            a.every(e => e.scrollWidth <= e.clientWidth+1 && e.getBoundingClientRect().bottom < innerHeight)
            && a[0].getBoundingClientRect().right <= a[1].getBoundingClientRect().left'''), width
        if os.getenv('SHOTS'):
            page.locator('.readings').screenshot(animations='disabled',
                path=os.environ['SHOTS']+'/both'+str(width)+'.png')
    short.click()
    expect(page.locator('.limits .heading').first).to_have_text('5-Stunden-Limit')
    week_range = page.get_by_label('Zeitraum für Wochenlimit')
    week_range.locator('button[data-value="5h"]').click()
    expect(page.locator('.quota-change b').last).to_have_text('+4,25 Pkt.')
    assert not requests
    week_range.locator('button[data-value="all"]').click()
    expect(page.locator('.chart[aria-label*="16 Messpunkte"] svg')).to_have_count(1)
    more = page.get_by_role('button', name='Weitere Einträge', exact=True)
    more.click()
    expect(more).to_have_count(0)
    assert requests == ['key=codex%2F10080', 'before=3']
    expect(page.locator('.quota-change')).to_have_count(1)
    page.locator('.wordmark').click()
    page.clock.fast_forward(34000)
    expect(short).to_have_attribute('data-state', 'expired')
    expect(short).to_contain_text('Kein aktueller Wert')
    expect(short.locator('.until-reset')).to_have_count(0)
    expect(short).not_to_contain_text('62,75')
    expect(week.locator('.until-reset')).to_be_visible()
    mode = 'only-short'
    page.reload()
    expect(short.locator('.machined b')).to_have_text('62,75%', timeout=20000)
    expect(week).to_contain_text('Keine Messung vorhanden')
    expect(page.locator('.today-block')).to_contain_text('Tagesbudget offen')
    expect(page.locator('.other button')).to_have_count(1)
    expect(page.locator('.other button')).to_contain_text('separat/300')
    navigate(page, 'Einstellungen')
    page.get_by_text('Abmelden', exact=True).click()
    expect(page.locator('[name=password]')).to_be_visible()
    browser.close()
    assert not errors, errors
    print('OK · zwei aktive Fenster, 5 Breiten, Detailauswahl, Reset, fehlende Woche und Modelllimit')
