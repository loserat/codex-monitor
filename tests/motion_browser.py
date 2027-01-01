"""Check visible charts and browser-only motion controls on a populated local installation."""
from pathlib import Path
import os
import sys
from navigation import login, navigate
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport=dict(width=1440, height=1080), ignore_https_errors=True,
        timezone_id='Europe/Berlin', locale='de-DE', service_workers='block', reduced_motion='no-preference')
    page.set_default_timeout(20000)
    page.route('**/api/**', lambda r: r.continue_() if r.request.method == 'GET' or
        r.request.url.split('/')[-1] in ('login', 'logout') else r.abort())
    page.add_init_script("""window.starts = [];
        document.addEventListener('animationstart', e => {
          window.starts.push(e.animationName)
          document.documentElement.setAttribute('data-event-'+e.animationName, 'seen')
        })""")
    errors = []
    page.on('pageerror', lambda e: errors.append(type(e).__name__))

    def shot(name):
        page.wait_for_timeout(1200)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), name
        if os.getenv('SHOTS'):
            page.screenshot(path=os.environ['SHOTS']+'/'+name+'.png', full_page=True)

    def preferences():
        navigate(page, 'Einstellungen')
        page.locator('.preferences-nav [href$="/darstellung"]').click()
        return page.locator('[aria-label="Animationen"]')

    def check_static():
        page.evaluate('window.starts = []')
        page.locator('.wordmark').click()
        page.locator('.donut circle').first.wait_for()
        page.wait_for_timeout(500)
        assert not page.evaluate('window.starts.length')
        assert page.locator('.donut circle').first.evaluate("e=>parseFloat(getComputedStyle(e).strokeDasharray)>0")

    page.goto(url)
    login(page, env['DASHBOARD_PASSWORD'])
    page.locator('.columns').wait_for()
    page.mouse.move(0, 0)
    shot('overview')
    starts = page.evaluate('window.starts')
    assert {'draw-arc','grow-meter','grow-column'}.issubset(starts), set(starts)
    assert page.evaluate('document.getAnimations().filter(a=>a.playState==="running").length') == 0
    page.locator('.legend-list button').first.hover()
    expect(page.locator('.donut circle[data-selected=true]')).to_have_count(1)
    page.mouse.move(0, 0)
    with page.expect_response(lambda r: '/api/data' in r.url and r.ok):
        page.locator('.refresh').click()
    expect(page.locator('.refresh')).to_be_enabled(timeout=20000)
    page.wait_for_timeout(450)
    for name in ('draw-arc','grow-column','grow-meter'):
        assert page.evaluate('window.starts').count(name) == starts.count(name), name
    page.locator('.theme-button').click()
    page.mouse.move(0, 0)
    shot('dark')
    for width in (961, 1024, 1199, 1200, 1440, 1920):
        page.set_viewport_size(dict(width=width, height=1080))
        left = page.locator('.console-panel').bounding_box()['x']
        assert left >= page.locator('.rail').bounding_box()['width'], width
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), width
    page.set_viewport_size(dict(width=390, height=844))
    page.locator('.palette-button').click()
    page.locator('dialog .choices [data-value=light]').click()
    page.keyboard.press('Escape')
    expect(page.locator('html')).to_have_attribute('data-tone','light')
    shot('mobile')
    page.set_viewport_size(dict(width=1440, height=1080))
    page.evaluate('window.starts = []')
    page.locator('html').evaluate("el=>el.removeAttribute('data-event-grow-column')")
    # On the first day of a month the monthly shortcut still shows today.
    page.get_by_label('Zeitraum', exact=True).locator('button[data-value="2"]').click()
    page.locator('html[data-event-grow-column]').wait_for()
    navigate(page, 'Modelle')
    page.locator('.model-columns').scroll_into_view_if_needed()
    page.locator('.model-columns[data-reveal=ready]').wait_for()
    shot('models')
    navigate(page, 'Verbrauch')
    page.locator('.chart svg').first.wait_for()
    shot('consumption')
    page.emulate_media(reduced_motion='reduce')
    check_static()
    page.emulate_media(reduced_motion='no-preference')
    preferences().locator('button[data-value="off"]').click()
    page.reload()
    expect(page.locator('[aria-label="Animationen"]')).to_have_attribute('data-value', 'off', timeout=20000)
    check_static()
    preferences().locator('button[data-value="system"]').click()
    page.locator('.wordmark').click()
    page.locator('html[data-event-draw-arc]').wait_for()
    navigate(page, 'Einstellungen')
    page.get_by_role('button', name='Abmelden').first.click()
    expect(page.locator('[name=password]')).to_be_visible(timeout=20000)
    browser.close()
    assert not errors, errors
    print('OK · Diagramme, Hover, Aktualisierung ohne Neustart, Filter, Systemvorgabe und lokaler Schalter')
