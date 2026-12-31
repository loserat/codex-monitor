"""Linked chart and inline planning checks on a populated day. Never write to the server."""
from pathlib import Path
import os
import re
import sys
from navigation import login, navigate
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport=dict(width=1440, height=900), ignore_https_errors=True,
        timezone_id='Europe/Berlin', locale='de-DE', has_touch=True, service_workers='block', reduced_motion='reduce')
    page.set_default_timeout(25000)
    saved, errors = [], []
    page.on('pageerror', lambda e: errors.append(type(e).__name__))

    def data(route):
        response = route.fetch()
        if response.status != 200 or not saved:
            route.fulfill(response=response)
            return
        result = response.json()
        result['settings']['schedule'] = saved[-1]
        route.fulfill(response=response, json=result)

    def save(route):
        saved.append(route.request.post_data_json['schedule'])
        route.fulfill(json={'ok': True})

    page.route('**/api/**', lambda r: r.continue_() if r.request.method=='GET' or
        r.request.url.split('/')[-1] in ('login', 'logout') else r.abort())
    page.route('**/api/settings', save)
    page.route('**/api/data*', data)

    def shot(name):
        page.mouse.move(0, 0)
        page.wait_for_timeout(175)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), name
        if os.getenv('SHOTS'):
            page.screenshot(path=os.environ['SHOTS']+'/linked-'+name+'.png')

    bars = page.locator('.column')
    marked = page.locator('.column[data-range=true]')
    distribution = page.get_by_label('Verteilung nach')
    summary = page.locator('.linked-summary')
    def drag(a, b):
        bars.nth(a).hover()
        page.mouse.down()
        box = bars.nth(b).bounding_box()
        page.mouse.move(box['x'] + box['width']/2, box['y'] + 10, steps=20)
        page.mouse.up()
        expect(marked).to_have_count(abs(a-b)+1)

    page.goto(url)
    login(page, env['DASHBOARD_PASSWORD'])
    page.locator('.columns').wait_for()
    shot('day')
    if not page.locator('.day-back').count():
        page.locator('.column[data-zoom=true]').first.click()
    expect(bars).to_have_count(60)
    distribution.locator('button[data-value="4"]').click()
    # Include the busiest part of this hour even on sparsely populated days.
    def tokens(value):
        m = re.search(r'([\d.]+) Tokens', value)
        return int(m[1].replace('.', '')) if m else 0
    values = [tokens(label) for label in bars.evaluate_all("els=>els.map(e=>e.ariaLabel)")]
    a = max(range(40), key=lambda i: sum(values[i:i+21]))
    drag(a, a+20)
    expect(distribution).to_have_attribute('data-value', '1')
    shot('drag')
    page.get_by_role('button', name='Exakte Werte').click()
    assert tokens(summary.locator('b').inner_text()) == sum(values[a:a+21]) > 0
    page.get_by_role('button', name='Kurzform').click()
    legend = page.locator('.legend-list button').first
    legend.click()
    expect(legend).to_have_attribute('data-pinned', 'true')
    assert page.locator('.column[data-range=true] span i').count()
    shot('highlight')
    summary.locator('button').click()
    expect(distribution).to_have_attribute('data-value', '4')
    legend.press('Space')
    expect(summary).to_be_visible()
    legend.press('Escape')
    expect(summary).to_have_count(0)
    bars.nth(10).press('Shift+ArrowLeft')
    page.keyboard.press('Shift+ArrowLeft')
    expect(marked).to_have_count(3)
    page.keyboard.press('Escape')
    expect(marked).to_have_count(0)
    page.locator('.day-back').click()
    drag(3, 0)
    expect(bars).to_have_count(24)
    summary.locator('button').click()
    page.locator('.column[data-zoom=true]').first.click()
    expect(bars).to_have_count(60)
    page.locator('.theme-button').click()
    shot('dark')
    page.locator('.theme-button').click()
    page.set_viewport_size(dict(width=390, height=844))
    page.evaluate('scrollTo(0,0)')
    shot('mobile')
    page.locator('.to-charts').click()
    # Dispatch a continuous horizontal touch, distinct from a mouse drag.
    page.locator('.columns').scroll_into_view_if_needed()
    box = page.locator('.columns').bounding_box()
    touch = page.context.new_cdp_session(page)
    for i in range(1, 22):
        touch.send('Input.dispatchTouchEvent', {
            'type': 'touchStart' if i == 1 else 'touchMove',
            'touchPoints': [{'x': box['x'] + (i+.5)*box['width']/60, 'y': box['y']+12}],
        })
    touch.send('Input.dispatchTouchEvent', {'type':'touchEnd', 'touchPoints':[]})
    expect(marked).to_have_count(21)
    shot('mobile-drag')
    # The first segment starts at twelve o'clock.
    ring = page.locator('.donut svg')
    ring.scroll_into_view_if_needed()
    rect = ring.bounding_box()
    page.touchscreen.tap(rect['x'] + rect['width'] * .54, rect['y'] + rect['height'] * .08)
    expect(legend).to_have_attribute('data-pinned', 'true')
    summary.locator('button').click()
    page.set_viewport_size(dict(width=1440, height=900))
    page.evaluate('scrollTo(0,0)')
    clock = page.locator('.week-cell:has(.slot[aria-pressed=true]) .day-clock').first
    slider = page.locator('#day-pause')
    clock.click()
    old = slider.input_value()
    slider.press('Home')
    slider.press('ArrowRight')
    expect(slider).to_have_value('15')
    slider.press('End')
    expect(slider).to_have_value('1440')
    expect(page.locator('.pause-impact b')).to_contain_text('→')
    shot('pause')
    slider.press('Escape')
    expect(slider).to_have_count(0)
    expect(clock).to_be_focused()
    clock.click()
    expect(slider).to_have_value(old)
    slider.press('Home')
    slider.press('ArrowRight')
    if old == '15':
        slider.press('ArrowRight')
    assert not saved
    page.locator('.pause-actions .primary').click()
    page.get_by_text('Rückgängig', exact=True).click()
    expect(page.get_by_text('Rückgängig', exact=True)).to_have_count(0, timeout=25000)
    assert len(saved) == 2 and saved[0] != saved[1]
    clock.click()
    expect(slider).to_have_value(old)
    page.get_by_text('Abbrechen', exact=True).click()
    assert len(saved) == 2 and not errors
    navigate(page, 'Einstellungen')
    page.get_by_role('button', name='Abmelden').first.click()
    browser.close()
    print('OK · Verknüpfte Auswahl, exakte Tokensumme, Zoom, Tastatur, mobile Ansicht, Pausen und Rückgängig')
