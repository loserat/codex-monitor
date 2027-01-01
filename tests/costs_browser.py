"""Read-only comparison with the local monitor. Do not book charges or edit prices."""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from navigation import login, navigate
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url


def formatted(value):
    return format(value, ',.2f').translate(str.maketrans(',.', '.,'))


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport=dict(width=1440,height=900), ignore_https_errors=True,
        timezone_id='Europe/Berlin',locale='de-DE',service_workers='block',reduced_motion='reduce')
    page.route('**/api/**',lambda r:r.continue_() if r.request.method=='GET' or
        r.request.url.split('/')[-1] in ('login','logout') else r.abort())
    errors = []
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_default_timeout(30000)
    # Large responses can be evicted from Chromium's inspector before response.json().
    # Retain just the current test snapshot in memory, then forward it unchanged.
    snapshot = {}
    def capture(route):
        if 'start=' not in route.request.url:
            return route.continue_()  # No independent snapshot needed for the entire archive.
        response = route.fetch(timeout=30000)
        if response.ok:
            snapshot.clear()
            snapshot.update(response.json())
        route.fulfill(response=response)
        response.dispose()

    page.route('**/api/data*', capture)

    def shot(name):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),name
        if os.getenv('SHOTS'):
            page.mouse.move(0,0)
            page.wait_for_timeout(300)
            page.screenshot(path=os.environ['SHOTS']+'/'+name+'.png',animations='disabled')

    def query(r):
        return '/api/data?' in r.url and r.status==200

    page.goto(url)
    with page.expect_response(query):
        login(page,env['DASHBOARD_PASSWORD'])
    stats = snapshot['stats']['api_cost']
    expect(page.locator('.api-inline')).to_have_count(4)
    for i,period in enumerate(('today','yesterday','week','month')):
        amount = stats[period]['eur']
        if amount is not None and amount>=1:
            expect(page.locator('.api-inline').nth(i)).to_contain_text(formatted(amount))
    shot('overview')
    # On the first of a month the existing snapshot already covers this period.
    navigate(page,'Kosten')
    expect(page.locator('.price-estimate')).to_be_visible(timeout=30000)
    payload = snapshot
    rows = [r for r in payload['events'] if not r['previous']]
    assert rows
    value = sum(r['eur'] for r in rows if r['eur'] is not None)
    usd = sum(r['usd'] for r in rows if r['usd'] is not None)
    assert abs(value - payload['stats']['api_cost']['month']['eur']) < 1e-6
    # Independently reprice the exact snapshot shown by Chromium.
    if not payload['settings']['prices'] and not payload['settings']['rates']:
        tariffs = payload['api_reference']
        expected = 0
        for row in rows:
            p = tariffs['prices'].get(row['model'])
            if not p:
                assert row['eur'] is None
                continue
            if row['eur'] is None:
                continue
            factor = 2 if row['input']>272000 and p['long'] else 1
            write = row['write'] or 0
            net = (row['input']-write)*p['input']-row['cached']*(p['input']-p['cached'])
            expected += factor*(net+write*(p['write'] or 0))+row['output']*p['output']*(1+factor)/2
        assert abs(expected/1e6-usd)<1e-6
        assert abs(usd/tariffs['usd_per_eur']-value)<1e-6
    expect(page.get_by_label('Zeitraum',exact=True)).to_have_attribute('data-value', '5')
    estimate = page.locator('.price-estimate')
    expect(estimate).to_contain_text(formatted(value))
    expect(page.locator('.cost-bars')).to_contain_text('100,00')
    if any(r['eur'] is None for r in rows):
        expect(page.locator('.unpriced')).to_be_visible()
    print('Monat EUR',round(value,2),'USD',round(usd,2),'Tokenanteil %',
          round(100*sum(r['total'] for r in rows if r['eur'] is not None)/sum(r['total'] for r in rows),2))
    for w in [1440,1200,1024,768,390,375,320]:
        page.set_viewport_size(dict(width=w,height=900))
        page.emulate_media(color_scheme='dark' if w in (1024,375) else 'light')
        shot('costs'+str(w))
        page.locator('.rate-table summary').click()
        expect(page.locator('.rate-table')).to_contain_text('gpt-6.1-sol')
        shot('prices'+str(w))
        page.locator('.rate-table summary').click()
    page.get_by_label('Vergleichswährung').locator('button[data-value="usd"]').click()
    expect(estimate).to_contain_text(formatted(usd))
    page.get_by_text('Monat in Euro vergleichen').click()
    expect(estimate).to_contain_text(formatted(value))
    with page.expect_response(query):
        page.get_by_role('button',name='Letzter Monat',exact=True).click()
    previous = [r for r in snapshot['events'] if not r['previous']]
    if previous:
        total = sum(r['eur'] for r in previous if r['eur'] is not None)
        if total>=1:
            expect(estimate).to_contain_text(formatted(total))
    page.get_by_label('Zeitraum',exact=True).locator('button[data-value="8"]').click()
    expect(page.locator('.rate-table')).to_be_visible(timeout=30000)
    expect(page.locator('.cost-bars')).to_have_count(0)
    page.locator('.wordmark').click()
    expect(page.get_by_label('Zeitraum',exact=True)).to_have_attribute('data-value', '0')
    page.locator('.bottomline button').last.click()
    expect(page.get_by_label('Zeitraum',exact=True)).to_have_attribute('data-value', '0')
    expect(page.locator('.cost-bars')).to_have_count(0)
    page.get_by_text('Monat in Euro vergleichen').click()
    expect(page.locator('.cost-bars')).to_be_visible(timeout=30000)
    # The settings page restores the overview period. No test snapshot is needed for it.
    page.unroute('**/api/data*', capture)
    navigate(page,'Einstellungen')
    page.get_by_text('Abmelden',exact=True).click()
    expect(page.locator('[name=password]')).to_be_visible()
    browser.close()
    assert not errors,errors
    print('OK · API-Schätzung, Monatsabo, Preise, Zeiträume, EUR und USD in sieben Breiten')
