"""Exercise the all-time model page without writing settings or adding telemetry."""
from pathlib import Path
import os,sys
from navigation import login_snapshot, navigate
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.admin import env,url

# Aggregating the full local inventory can exceed the five-second assertion default.
expect.set_options(timeout=25000)
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(viewport=dict(width=1440,height=900),ignore_https_errors=True,service_workers='block',
                          timezone_id='Europe/Berlin',locale='de-DE',reduced_motion='reduce')
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.route('**/api/settings',lambda r:r.abort())
    page.set_default_timeout(25000)
    def shot(name):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),name
        if os.getenv('SHOTS'):
            page.screenshot(path=os.environ['SHOTS']+'/'+name+'.png',animations='disabled')
    page.goto(url)
    reports=login_snapshot(page, env['DASHBOARD_PASSWORD'], 'stats', 'model_history')
    full=reports['all']
    assert full['models'] and full['summary']
    expect(page.locator('.all-activity button b').first).to_have_text(str(full['count']))
    distribution=page.get_by_label('Verteilung nach')
    distribution.locator('button[data-value="4"]').click()
    expect(page.locator('.donut span b')).to_have_text(str(full['count']))
    expect(page.locator('.legend-list')).to_contain_text(full['models'][0]['name'])
    shot('overview-all')
    page.locator('.legend-list button').first.click()
    expect(page.locator('.model-focus h2')).to_have_text(full['models'][0]['name'])
    expect(page.locator('.model-pick')).to_have_count(len(full['models']))
    shot('selected')
    page.locator('.model-focus .model-heading button').click()
    expect(page.locator('.model-total strong')).to_have_text(format(full['summary']['total'],',').replace(',','.'))
    page.mouse.move(0,0)
    shot('models-full')
    page.locator('.model-columns button').first.focus()
    page.get_by_role('button',name='Nur Chats',exact=True).click()
    expect(page.locator('.model-pick')).to_have_count(len(reports['chats']['models']))
    if reports['chats']['summary']:
        expect(page.locator('.model-total strong')).to_have_text(format(reports['chats']['summary']['total'],',').replace(',','.'))
        shot('chats')
    page.get_by_role('button',name='Alle Aktivitäten',exact=True).click()
    sort=page.get_by_label('Modelle sortieren')
    sort.locator('button[data-value="last"]').click()
    expect(page.locator('.model-pick').first).to_contain_text(max(full['models'],key=lambda m:m['last'])['name'])
    sort.locator('button[data-value="days"]').click()
    sort.locator('button[data-value="name"]').click()
    sort.locator('button[data-value="total"]').click()
    for w in [1280,1024,964,900,768,390,375,320]:
        page.set_viewport_size(dict(width=w,height=880))
        page.emulate_media(color_scheme='dark' if w in (1280,390) else 'light')
        assert page.locator('.model-parts dd').evaluate_all(
            'rows => rows.length === 4 && rows.every(el => el.offsetHeight < 2 * parseFloat(getComputedStyle(el).lineHeight) && el.scrollWidth <= el.clientWidth + 1)'
        ),w
        shot('models'+str(w))
    page.locator('.model-pick').last.click()
    expect(page.locator('.model-focus h2')).to_have_text(full['models'][-1]['name'])
    expect(page.locator('.model-focus')).to_be_in_viewport()
    shot('selected320')
    page.locator('.model-return').click()
    page.locator('.wordmark').click()
    expect(distribution).to_have_attribute('data-value', '4')
    expect(page.get_by_label('Zeitraum',exact=True)).to_have_attribute('data-value', '0')
    distribution.scroll_into_view_if_needed()
    shot('overview-all320')
    page.locator('.legend-list button').first.click()
    expect(page.locator('.model-focus h2')).to_have_text(full['models'][0]['name'])
    expect(page.locator('.model-total strong')).to_be_in_viewport()
    page.go_back()
    page.locator('.all-activity button').filter(has_text='Modell').click()
    expect(page.locator('.model-focus h2')).to_have_text('Alle Modelle')
    page.reload()
    expect(page.get_by_role('heading',name='Modelle',exact=True)).to_be_visible()
    navigate(page, 'Einstellungen')
    page.get_by_text('Abmelden',exact=True).click()
    expect(page.locator('[name=password]')).to_be_visible()
    browser.close()
    assert not errors,errors
    print('OK · Gesamtverteilung, Rangliste, Monatsverlauf, Alle Aktivitäten, Nur Chats, Sortierung und mobile Ansicht')
