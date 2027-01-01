"""Run from project root with Playwright installed. Screenshots are optional and private."""
import os
import sys
from pathlib import Path
from navigation import login, navigate
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url

sizes = [(1440,900),(375,812),(390,844),(430,932),(768,1024),(1920,1080)]
pages = ['Übersicht','Projekte','Chats','Verbrauch','Kosten','Limits und Resets','News','Geräte','Modelle','Hermes','MCP-Nutzung','Live','Topologien','Einstellungen']
shots = os.getenv('SHOTS')
errors = []
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    print('Chromium', browser.version, flush=True)
    for width,height in sizes:
        ctx = browser.new_context(viewport=dict(width=width,height=height), ignore_https_errors=True,
                                  is_mobile=width<800, has_touch=width<800,
                                  color_scheme='dark' if width in (430,1920) else 'light',
                                  timezone_id='Europe/Berlin',locale='de-DE')
        p = ctx.new_page()
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.set_default_timeout(10000)
        p.goto(url)
        login(p, env['DASHBOARD_PASSWORD'])
        p.locator('.columns').wait_for()
        local = p.locator('[data-page=geraete]').count() == 0
        visible_pages = [title for title in pages if not local or title != 'Geräte']
        for i,title in enumerate(visible_pages):
            if i:
                navigate(p, title)
                expect(p.locator('nav:visible button[aria-current=page]')).to_have_count(1)
            expect(p.locator('h1')).to_have_text(title, timeout=20000 if not i else 5000)
            p.wait_for_timeout(340)
            if not i and width == 1440 and p.locator('.week-grid').count():
                for test_width in (961, 1024, 1200, 1440):
                    p.set_viewport_size(dict(width=test_width, height=height))
                    label = p.locator('.week-grid .legend > span').last
                    assert label.evaluate('s=>s.offsetHeight<=parseFloat(getComputedStyle(s).lineHeight)+1'),test_width
                p.wait_for_timeout(200)
            assert not p.locator('select, datalist, [role=combobox]').count(), (width, title)
            assert p.locator('.period-buttons button,button.choice').evaluate_all(
                'buttons => buttons.every(b=>!b.clientWidth || b.scrollWidth<=b.clientWidth+1)'
            ),(width, title)
            overflow = p.evaluate('document.documentElement.scrollWidth-innerWidth')
            if overflow>1:
                errors.append((width,title,overflow))
            if shots and (not i or title in ('Modelle','Hermes','MCP-Nutzung') or (width==375 and i in (1,2,5))):
                p.screenshot(path=f'{shots}/ui-{width}-{i}.png')
        p.get_by_role('button', name='Abmelden').first.click()
        expect(p.locator('[name=password]')).to_be_visible()
        assert ctx.request.get(url+'/api/data').status == 401
        ctx.close()
        print(width,height,len(visible_pages),'Seiten',errors,flush=True)
    browser.close()
assert not errors, errors
