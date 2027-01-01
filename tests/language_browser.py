"""Check language selection without changing shared settings or writing personal data."""
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from navigation import login, navigate

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport=dict(width=1440, height=900), locale='en-GB',
                            timezone_id='America/New_York', reduced_motion='reduce',
                            ignore_https_errors=True, service_workers='block')
    page.set_default_timeout(35000)
    errors = []
    page.on('pageerror', lambda e: errors.append(type(e).__name__))
    page.route('**/api/**', lambda r: r.continue_() if r.request.method == 'GET' or
               r.request.url.endswith('/api/login') else r.abort())
    page.goto(url)
    root = page.locator('html')
    picker = page.locator('.language-switch')

    def switch(code):
        picker.locator(f'button[data-value="{code}"]').click()
        expect(root).to_have_attribute('lang', code, timeout=15000)
        expect(picker.locator('[aria-pressed=true]')).to_have_attribute('data-value', code, timeout=35000)

    def layout():
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')

    expect(picker).to_contain_text('Sprache', timeout=15000)
    switch('en')
    expect(page.locator('h1')).to_have_text('Sign in')
    switch('de')
    login(page, env['DASHBOARD_PASSWORD'])
    page.locator('.columns').wait_for()
    navigate(page, 'Einstellungen')
    page.locator('.preferences-nav').get_by_text('Darstellung', exact=True).click()
    switch('en')
    assert page.url.endswith('#einstellungen/darstellung')
    expect(picker).to_contain_text('Language')
    expect(page.locator('.preferences-panel')).to_contain_text('Europe/Berlin')
    page.reload()
    picker.wait_for()
    expect(root).to_have_attribute('lang', 'en')
    for title in ('Overview', 'Limits and resets', 'Projects', 'Chats', 'Models', 'Usage',
                  'Costs', 'Hermes', 'MCP usage', 'News', 'Devices', 'Live', 'Topologies', 'Settings'):
        if title == 'Devices' and not page.locator('[data-page=geraete]').count():
            continue
        page.locator('.rail nav').get_by_role('button', name=title, exact=True).click()
        page.wait_for_timeout(200)
        layout()
        assert not page.get_by_text('Übersicht', exact=True).count()
    page.locator('.preferences-nav').get_by_text('Appearance', exact=True).click()
    picker.wait_for()
    page.set_viewport_size(dict(width=375, height=812))
    layout()
    switch('de')
    layout()
    expect(picker).to_contain_text('Sprache')
    assert not errors, errors
    browser.close()
    print('OK · Sprache bei Anmeldung, Navigation, mobile Einstellungen, Neuladen und Rückwechsel')
