"""Read-only checks on a populated dashboard, including the hourly chart and focus order."""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from navigation import login, navigate
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport=dict(width=1280, height=800), ignore_https_errors=True,
        timezone_id='Europe/Berlin', locale='de-DE', service_workers='block', reduced_motion='reduce')
    page.set_default_timeout(25000)
    page.route('**/api/**', lambda r: r.continue_() if r.request.method=='GET' or
        r.request.url.split('/')[-1] in ('login','logout') else r.abort())
    errors = []
    page.on('pageerror', lambda e: errors.append(type(e).__name__))

    def shot(name):
        page.mouse.move(0,0)
        page.wait_for_timeout(170)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),name
        if os.getenv('SHOTS'):
            page.screenshot(path=os.environ['SHOTS']+'/'+name+'.png')

    page.goto(url)
    login(page, env['DASHBOARD_PASSWORD'])
    page.locator('.columns').wait_for()
    for w,h in [(1280,800),(1366,768),(1440,900),(1512,982),(1920,1080),(961,768),(1024,768),
                (1060,800),(1199,800),(1200,820),(1341,800),(1440,900)]:
        page.set_viewport_size(dict(width=w,height=h))
        shot('screen'+str(w))
        if page.locator('.week-grid').count():
            assert page.locator('.week-grid .legend').evaluate("""e => [...e.children].every(c=>
                c.scrollWidth<=c.clientWidth+1 && c.scrollHeight<=c.clientHeight+1)"""),w
        assert page.locator('.rail').bounding_box()['width'] < page.locator('.console-panel').bounding_box()['x']
        assert page.locator('.plot').evaluate('e=>e.getBoundingClientRect().bottom<=innerHeight+1'),w
        if w in [1280,1366,1440,1512,1920]:
            assert page.locator('.results').evaluate('e=>e.getBoundingClientRect().bottom<=innerHeight+1'),w
    page.locator('.theme-button').click()
    shot('night')
    hours=page.locator('.hour-entry')
    if page.locator('.day-back').count():
        page.locator('.day-back').click()
    expect(page.locator('.column')).to_have_count(24)
    expect(page.locator('.column[tabindex="0"]')).to_have_count(1)
    page.locator('.column[data-zoom=true]').first.click()
    expect(page.locator('.column')).to_have_count(60)
    point=page.locator('.column').first
    point.focus()
    page.keyboard.press('ArrowRight')
    expect(page.locator('.column').nth(1)).to_be_focused()
    page.keyboard.press('End')
    expect(page.locator('.column').last).to_be_focused()
    page.keyboard.press('Escape')
    expect(hours).to_be_focused()
    expect(page.locator('.column')).to_have_count(24)
    page.locator('.column[data-zoom=true]').first.press('Enter')
    expect(page.locator('.column')).to_have_count(60)
    page.locator('.day-back').click()
    expect(page.locator('.column')).to_have_count(24)
    page.get_by_label('Zeitraum', exact=True).locator('button[data-value="9"]').click()
    page.locator('dialog input[name=to]').fill('2000-01-01')
    expect(page.locator('dialog [role=alert]')).to_be_visible()
    expect(page.locator('dialog button.primary')).to_be_disabled()
    page.keyboard.press('Escape')
    page.locator('.theme-button').click()
    navigate(page,'Limits und Resets')
    shot('limits')
    archive=page.locator('.archive-toggle')
    if archive.count() and page.locator('.limits .quota').count():
        expect(page.locator('.historical')).to_have_count(0)
        archive.click()
        expect(page.locator('.historical').first).to_be_visible()
        archive.click()
        expect(page.locator('.historical')).to_have_count(0)
    navigate(page,'News')
    page.mouse.move(425,350)
    page.mouse.wheel(0,500)
    page.wait_for_timeout(300)
    assert page.locator('.news-side').evaluate('e=>e.getBoundingClientRect().top>=document.querySelector(".mast").getBoundingClientRect().bottom-1')
    page.locator('.wordmark').click()
    page.set_viewport_size(dict(width=390,height=844))
    shot('phone')
    if page.locator('.to-charts').count():
        page.locator('.to-charts').click()
        expect(page.locator('.plot')).to_be_in_viewport()
        shot('phone-plot')
    navigate(page, 'Einstellungen')
    page.get_by_role('button', name='Abmelden').first.click()
    expect(page.locator('[name=password]')).to_be_visible(timeout=20000)
    browser.close()
    assert not errors, errors
    print('OK · Laptop, Diagrammwechsel, Tastatur, Datumsprüfung, Archiv, News und mobiler Direktzugriff')
