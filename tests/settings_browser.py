"""Read-only UI checks on the managed installation. Block all settings writes."""
from pathlib import Path
import os
import sys
from navigation import login, navigate
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url

with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(viewport=dict(width=1440,height=900),ignore_https_errors=True,
        timezone_id='Europe/Berlin',locale='de-DE',reduced_motion='reduce',service_workers='block')
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.route('**/api/**',lambda r:r.continue_() if r.request.method=='GET' or
        r.request.url.split('/')[-1] in ('login','logout') else r.abort())
    page.set_default_timeout(10000)
    def shot(name):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),name
        if os.getenv('SHOTS'):
            page.screenshot(path=os.environ['SHOTS']+'/'+name+'.png',animations='disabled',full_page=True)

    page.goto(url+'/#einstellungen/netzwerk')
    login(page, env['DASHBOARD_PASSWORD'])
    expect(page.locator('.network-state.ready')).to_be_visible(timeout=20000)
    expect(page.locator('.network-check')).to_contain_text('Server antwortet')
    selected=page.locator('.network-choices input:checked').input_value()
    port=page.locator('#access-port').input_value()
    page.locator('.wordmark').click()
    navigate(page, 'Einstellungen')
    expect(page.locator('.network-state.ready')).to_be_visible()
    page.get_by_role('button',name='Verbindung prüfen').click()
    expect(page.locator('.network-check')).to_contain_text('Server antwortet')
    page.mouse.move(0,0)
    for w in [1440,1024,768,390,375,320]:
        page.set_viewport_size(dict(width=w,height=900))
        page.emulate_media(color_scheme='dark' if w in (1024,390) else 'light')
        shot('network-'+str(w))
        page.locator('[value=list]').check()
        page.locator('#access-port').fill('14010' if port!='14010' else '14011')
        expect(page.locator('.network-save')).to_be_visible()
        shot('editor-'+str(w))
        page.get_by_role('button',name='Verwerfen').click()
        expect(page.locator('#access-port')).to_have_value(port)
        expect(page.locator('.network-choices input:checked')).to_have_value(selected)
        for slug in ['anmeldung','darstellung','hinweise','datensicherung','netzwerk']:
            page.locator('.preferences-nav [href$="/'+slug+'"]').click()
            expect(page.locator('.preferences-nav [aria-current]')).to_have_attribute('href','#einstellungen/'+slug)
            expect(page.locator('.preferences-panel h2').first).to_be_visible()
            if slug=='netzwerk':
                expect(page.locator('.network-state.ready')).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),(slug,w)
    page.get_by_role('button',name='Abmelden').first.click()
    expect(page.locator('[name=password]')).to_be_visible()
    browser.close()
    assert not errors,errors
    print('OK · Navigation, Netzwerktest, Bearbeiten ohne Übernahme, Abmeldung, alle Bereiche in sechs Breiten')
