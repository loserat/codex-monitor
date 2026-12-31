"""Read-only checks on a connected installation with Hermes and MCP measurements."""
from pathlib import Path
import os,sys
from navigation import login_snapshot, navigate
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.admin import env,url


def number(n):
    return format(n,',').replace(',','.')


# Aggregating the full local inventory can exceed the five-second assertion default.
expect.set_options(timeout=25000)
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(viewport=dict(width=1440,height=900),ignore_https_errors=True,service_workers='block',
                          timezone_id='Europe/Berlin',locale='de-DE',reduced_motion='reduce')
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.route('**/api/**',lambda r:r.continue_() if r.request.method=='GET' or
        r.request.url.split('/')[-1] in ('login','logout') else r.abort())
    page.set_default_timeout(25000)
    def shot(name):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),name
        if os.getenv('SHOTS'):
            page.mouse.move(0,0)
            page.screenshot(path=os.environ['SHOTS']+'/'+name+'.png',animations='disabled',full_page=True)

    page.goto(url)
    agents=login_snapshot(page, env['DASHBOARD_PASSWORD'], 'agents')
    profiles=[p for r in agents for p in r['hermes']]
    models=[i for p in profiles for i in p['usage']]
    hermes=[t for p in profiles for t in p['tools']]
    codex=[t for r in agents for t in r['codex']]
    tools=codex+hermes

    def total(items,hidden=True):
        return number(sum(x['calls'] for x in items if not (hidden and x.get('disabled'))))

    totals=page.locator('.all-activity button b')
    expect(totals.nth(1)).to_have_text(total(models))
    expect(totals.nth(2)).to_have_text(total(tools))
    page.locator('.all-activity button').nth(2).click()
    expect(page.locator('.mcp-filters')).to_be_visible()
    page.go_back()
    expect(page.locator('.all-activity')).to_be_visible()
    navigate(page, 'Hermes')
    metrics=page.locator('.agent-metrics b')
    expect(metrics.nth(0)).to_have_text(number(len(profiles)))
    expect(metrics.nth(1)).to_have_text(total(models))
    expect(metrics.nth(3)).to_have_text(total(hermes))
    shot('hermes')
    page.locator('.agent-action').first.click()
    expect(page.locator('.agent-open')).to_be_visible()
    shot('hermes-detail')
    agent=page.get_by_label('Agent auswählen')
    if agent.count():
        agent.locator('button.choice').nth(2).click()
        expect(page.locator('.agent-open')).to_be_visible()
        agent.locator('button.choice').nth(0).click()
    page.locator('.agent-open .link').first.click()
    expect(page.locator('.mcp-filters')).to_be_visible()
    assert page.get_by_label('MCP-Quelle').get_attribute('data-value')
    page.get_by_role('button',name='Alle Filter zurücksetzen').click()
    expect(page.get_by_label('MCP-Quelle')).to_have_attribute('data-value', '')
    expect(metrics.nth(2)).to_have_text(total(tools))
    expect(metrics.nth(1)).to_have_text(number(len({(x['server'],x['tool']) for x in tools
                                                    if not x['disabled'] and x['tool']!='unknown'})))
    shot('mcp')
    box=page.get_by_role('checkbox',name='Deaktivierte Werkzeuge ausblenden')
    expect(box).to_be_checked()
    box.uncheck()
    expect(metrics.nth(2)).to_have_text(total(tools,False))
    page.reload()
    expect(box).not_to_be_checked()
    box.check()
    source=page.get_by_label('MCP-Quelle')
    source.locator('button[data-value="codex"]').click()
    expect(metrics.nth(2)).to_have_text(total(codex))
    source.locator('button[data-value="hermes"]').click()
    expect(metrics.nth(2)).to_have_text(total(hermes))
    page.get_by_label('Agententyp').locator('button[data-value="sub"]').click()
    expect(metrics.nth(2)).to_have_text(total([t for t in hermes if t['sub']]))
    page.get_by_label('Agententyp').locator('button[data-value=""]').click()
    page.get_by_label('MCP durchsuchen').fill(hermes[0]['tool'])
    expect(page.locator('.tool-list').first).to_contain_text(hermes[0]['tool'])
    page.get_by_label('MCP durchsuchen').fill('')
    source.locator('button[data-value=""]').click()
    page.locator('.agent-action').first.click()
    shot('mcp-details')
    for w in [1280,1024,768,390,375,320]:
        page.set_viewport_size(dict(width=w,height=880))
        page.emulate_media(color_scheme='dark' if w in (1280,390) else 'light')
        shot('mcp'+str(w))
    navigate(page, 'Hermes')
    page.locator('.agent-action').first.click()
    for w in [320,390,768,1200]:
        page.set_viewport_size(dict(width=w,height=880))
        shot('details'+str(w))
    navigate(page, 'Einstellungen')
    page.get_by_text('Abmelden',exact=True).click()
    expect(page.locator('[name=password]')).to_be_visible()
    browser.close()
    assert not errors,errors
    print('OK · Profilstatistik, Kostenabgrenzung, MCP je Quelle, Deaktivierung, Unteragenten, Werkzeuge und mobile Breiten')
