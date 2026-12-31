"""Custom theme edits stay in this temporary browser profile."""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from navigation import login, navigate
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    context = browser.new_context(viewport=dict(width=1440,height=900), ignore_https_errors=True,
        timezone_id='Europe/Berlin', locale='de-DE', service_workers='block', color_scheme='light',
        reduced_motion='reduce')
    page = context.new_page()
    page.set_default_timeout(35000)
    errors = []
    page.on('pageerror', lambda e: errors.append(type(e).__name__))
    page.route('**/api/**',lambda r:r.continue_() if r.request.method=='GET' or
        r.request.url.split('/')[-1] in ('login','logout') else r.abort())
    page.goto(url)
    login(page,env['DASHBOARD_PASSWORD'])
    page.locator('.columns').wait_for()
    root = page.locator('html')
    launch = page.locator('.palette-button')
    gallery = page.locator('dialog .theme-gallery')
    editor = page.locator('dialog.theme-editor')
    name = editor.get_by_label('Theme-Name')
    hex_field = editor.get_by_label('Hex-Farbe')
    save = editor.locator('button.primary')
    pad = editor.locator('.color-pad')
    def css(key):
        return root.evaluate("(el,k)=>el.style.getPropertyValue('--'+k)",key)
    def shot(title):
        page.mouse.move(0,0)
        page.wait_for_timeout(175)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),title
        if os.getenv('SHOTS'):
            page.screenshot(path=os.environ['SHOTS']+'/custom-'+title+'.png')
    def start():
        launch.click()
        gallery.locator('.theme-new').click()
        expect(editor).to_be_visible()
    def tone(t):
        editor.locator(f'button[data-value="{t}"]').click()
        expect(root).to_have_attribute('data-tone',t)
    def color(k,value):
        editor.locator(f'[data-color="{k}"]').click()
        hex_field.fill(value)
        assert css(k)==value,k
    def saved():
        return page.evaluate("JSON.parse(localStorage.getItem('customThemes.v1')||'[]')")

    start()
    expect(save).to_be_disabled()
    expect(editor.locator('[data-color]')).to_have_count(13)
    pad.click(position={'x':57,'y':54})
    before=css('signal')
    pad.press('ArrowRight')
    assert css('signal')!=before
    editor.get_by_label('Farbton').press('ArrowRight')
    editor.get_by_label('Farbe zurücksetzen').click()
    assert css('signal')=='#098879'
    color('ink','#ffffff')
    expect(editor.locator('.contrast-readout')).to_have_attribute('data-low','true')
    tone('dark')
    page.keyboard.press('Escape')
    expect(root).to_have_attribute('data-tone','light')
    assert not css('ink') and not saved()
    start()
    name.fill('Nordlicht')
    color('blue','#165497')
    color('tint','#dceeff')
    color('series2','#16a691')
    color('signal','#236ace')
    hex_field.press('Tab')
    shot('desktop')
    tone('dark')
    color('blue','#85dbff')
    color('signal','#30bfee')
    hex_field.press('Tab')
    for w,h in [(390,844),(320,667),(768,820),(1280,720)]:
        page.set_viewport_size(dict(width=w,height=h))
        assert editor.evaluate('el=>[el,...el.querySelectorAll(".editor-body,.color-group button")].every(e=>e.scrollWidth<=e.clientWidth+1)'),w
        shot(str(w))
    page.set_viewport_size(dict(width=1440,height=900))
    shot('dark')
    assert not saved()
    save.click()
    expect(editor).to_have_count(0)
    assert css('signal')=='#236ace'
    key=saved()[0]['id']
    expect(root).to_have_attribute('data-palette',key)
    page.reload()
    page.locator('.columns').wait_for()
    assert css('signal')=='#236ace'
    page.emulate_media(color_scheme='dark')
    expect(root).to_have_attribute('data-tone','dark')
    assert css('signal')=='#30bfee'
    launch.click()
    shot('gallery')
    gallery.locator('.theme-edit').click()
    name.fill('Iris')
    save.click()
    expect(editor.get_by_role('alert')).to_be_visible()
    name.fill('Polarlicht')
    color('signal','#64bbff')
    save.click()
    assert saved()[0]['name']=='Polarlicht'
    # Two editors must not silently overwrite each other.
    other=context.new_page()
    other.route('**/api/**',lambda r:r.continue_() if r.request.method=='GET' else r.abort())
    other.goto(url)
    other.locator('.palette-button').click(timeout=35000)
    other.locator('dialog .theme-edit').click()
    other.get_by_label('Theme-Name').fill('Nacht')
    launch.click()
    gallery.locator('.theme-edit').click()
    name.fill('Aurora')
    save.click()
    other.locator('.theme-editor button.primary').click()
    expect(other.locator('.theme-editor [role=alert]')).to_contain_text('anderen Tab')
    other.keyboard.press('Escape')
    other.locator('.palette-button').click()
    expect(other.locator('dialog .theme-own .theme-caption')).to_have_text('Aurora')
    other.close()
    start()
    name.fill('Kopie')
    save.click()
    assert len(saved())==2
    launch.click()
    gallery.locator('.theme-edit').first.click()
    editor.locator('.remove-theme').click()
    editor.get_by_text('Zurück',exact=True).click()
    assert len(saved())==2
    editor.locator('.remove-theme').click()
    editor.get_by_text('Theme löschen',exact=True).click()
    assert len(saved())==1 and css('signal')=='#64bbff'
    navigate(page,'Verbrauch')
    page.locator('.chart svg').first.wait_for()
    start()
    color('signal','#88cc33')
    page.wait_for_function("""() => [...document.querySelectorAll('.chart svg path')].some(p=>
        [p.getAttribute('fill'),p.getAttribute('stroke')].includes('#88cc33'))""",timeout=5000)
    editor.get_by_text('Abbrechen').click()
    assert css('signal')=='#64bbff'
    navigate(page,'Einstellungen')
    page.locator('.preferences-nav [href$="/darstellung"]').click()
    page.locator('.preferences .theme-edit').click()
    editor.locator('.remove-theme').click()
    editor.get_by_text('Theme löschen',exact=True).click()
    expect(root).to_have_attribute('data-palette','classic')
    assert not saved() and not css('signal')
    page.get_by_role('button',name='Abmelden').first.click()
    assert not errors,errors
    browser.close()
    print('OK · Live-Vorschau, Diagramm, Farbfeld, Varianten, Bearbeiten, Kopieren, Löschen, Abbrechen und Neuladen')
