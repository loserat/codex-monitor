"""Direct controls and calendar on a populated dashboard. All persistent writes are blocked."""
from datetime import date, timedelta
from pathlib import Path
import os
import sys
from playwright.sync_api import sync_playwright, expect
from navigation import login, navigate
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport=dict(width=1440, height=900), ignore_https_errors=True,
        timezone_id='Europe/Berlin', locale='de-DE', service_workers='block', reduced_motion='reduce')
    page.set_default_timeout(30000)
    page.route('**/api/**', lambda r: r.continue_() if r.request.method=='GET' or
        r.request.url.split('/')[-1] in ('login', 'logout') else r.abort())
    errors = []
    page.on('pageerror', lambda e: errors.append(type(e).__name__))

    def shot(name):
        page.mouse.move(0, 0)
        page.wait_for_timeout(175)
        assert not page.locator('select,datalist,[role=combobox]').count(),name
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),name
        if os.getenv('SHOTS'):
            page.screenshot(path=os.environ['SHOTS']+'/direct-'+name+'.png')

    page.goto(url)
    login(page, env['DASHBOARD_PASSWORD'])
    page.locator('.columns').wait_for()
    group = page.locator('.distribution-tabs')
    group.locator('button').last.click()
    group.locator('button').last.press('ArrowLeft')
    expect(group.locator('button').nth(3)).to_have_attribute('aria-pressed','true')
    group.locator('button').nth(3).press('End')
    expect(group.locator('button').last).to_be_focused()
    if page.locator('.hour-step button:enabled').count():
        original = page.locator('.hour-step b').inner_text()
        page.locator('.hour-step button:enabled').first.click()
        expect(page.locator('.hour-step b')).not_to_have_text(original)
    page.locator('.period-buttons button[data-value="9"]').click()
    form = page.locator('.date-range')
    last = date.fromisoformat(form.locator('[name=to]').get_attribute('max'))
    first = last - timedelta(days=4)
    form.locator('.range-grid button[aria-current=date]').click()
    day = form.get_by_role('button', name=first.strftime('%d.%m.%Y'), exact=True)
    if not day.count():
        form.get_by_role('button', name='Vorheriger Monat').click()
    day.click()
    expect(form.locator('[name=from]')).to_have_value(first.isoformat())
    expect(form.locator('[name=to]')).to_have_value(last.isoformat())
    shot('calendar')
    page.set_viewport_size(dict(width=320,height=700))
    assert form.evaluate('el=>el.scrollWidth<=el.clientWidth+1')
    form.locator('.primary').click()
    expect(page.locator('.column')).to_have_count(5,timeout=30000)
    page.set_viewport_size(dict(width=1440,height=900))
    page.locator('.time-totals button').first.click()
    page.locator('.columns').wait_for()
    navigate(page, 'Projekte')
    name = page.locator('.sort-heading').first
    name.click()
    expect(name).to_have_attribute('aria-label','Name · aufsteigend')
    name.click()
    expect(name).to_have_attribute('aria-label','Name · absteigend')
    page.get_by_text('Zuordnung',exact=True).click()
    page.locator('.assignment-fields .suggest input').first.fill('')
    suggestion = page.locator('.assignment-fields .suggest-links button').first
    if suggestion.count():
        text = suggestion.inner_text()
        suggestion.click()
        expect(page.locator('.assignment-fields .suggest input').first).to_have_value(text)
    page.keyboard.press('Escape')
    navigate(page,'MCP-Nutzung')
    sources=page.locator('.mcp-sources')
    if sources.locator('input').count():
        sources.locator('input').fill('Codex')
        expect(sources.locator('button')).to_have_count(1)
        sources.locator('input').press('Enter')
        expect(sources).to_have_attribute('data-value','codex')
        sources.locator('button').first.click()
    navigate(page, 'Kosten')
    section = page.get_by_role('group', name='Kostenbereich')
    section.locator('button[data-value="bookings"]').click()
    page.get_by_text('Eintrag hinzufügen', exact=True).click()
    editor = page.locator('.ledger-editor')
    editor.locator('button[data-value="EUR"]').click()
    editor.locator('button[data-value="api"]').click()
    assert editor.evaluate("f=>new FormData(f).get('kind')==='api' && new FormData(f).get('currency')==='EUR'")
    section.locator('button[data-value="prices"]').click()
    page.get_by_text('Eintrag hinzufügen', exact=True).click()
    if editor.locator('.suggest-links button').count():
        first_model=editor.locator('.suggest-links button').first
        text=first_model.inner_text()
        first_model.click()
        expect(editor.locator('[name=model]')).to_have_value(text)
    navigate(page,'Einstellungen')
    page.locator('.preferences-nav [href$="/darstellung"]').click()
    page.locator('.choices [data-value=dark]').click()
    expect(page.locator('html')).to_have_attribute('data-theme','dark')
    shot('theme')
    page.get_by_role('button',name='Abmelden').first.click()
    assert not errors
    browser.close()
    print('OK · Tastatur, Stunden, Kalender, Sortierung, Projektzuordnung, Profilsuche, Kostenformular und Farbwahl')
