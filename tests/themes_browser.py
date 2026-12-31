"""Theme variants, charts and local persistence. Never write dashboard settings."""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from navigation import login, navigate
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.admin import env, url

def luminance(value):
    rgb = bytes.fromhex(value.lstrip('#'))
    if len(rgb) != 3:
        raise ValueError('Theme requires RGB')
    def linear(channel):
        v = channel/255
        return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
    return .05 + sum(k*linear(c) for k,c in zip((.2126,.7152,.0722),rgb))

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
    cards = gallery.locator('.theme-card')
    def shot(name):
        page.mouse.move(0,0)
        page.wait_for_timeout(175)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),name
        if os.getenv('SHOTS'):
            page.screenshot(path=os.environ['SHOTS']+'/theme-'+name+'.png')
    def palette(name):
        launch.click()
        gallery.locator(f'button[data-palette="{name}"]').click()
        expect(root).to_have_attribute('data-palette',name)
        expect(gallery).to_have_count(0)
    def variables():
        return page.evaluate("""() => Object.fromEntries(['ink','muted','bg','blue','signal','surface','field','tint'].map(k=>{
          let c=getComputedStyle(document.body).getPropertyValue('--'+k).trim()
          if(c.length===4)c='#'+c.slice(1).split('').map(v=>v+v).join('')
          return [k,c]
        }))""")

    expect(root).to_have_attribute('data-theme','system')
    expect(root).to_have_attribute('data-palette','classic')
    palettes = ['classic','cobalt','iris','copper','forest','graphite']
    for tone in ['light','dark']:
        page.emulate_media(color_scheme=tone)
        expect(root).to_have_attribute('data-tone',tone)
        launch.click()
        expect(cards).to_have_count(6)
        cards.first.focus()
        page.keyboard.press('ArrowDown')
        expect(cards.nth(3)).to_be_focused()
        page.keyboard.press('Home')
        expect(cards.first).to_be_focused()
        cards.first.evaluate('(b)=>b.blur()')
        shot('gallery-'+tone)
        page.keyboard.press('Escape')
        accents = set()
        for name in palettes:
            palette(name)
            css = variables()
            accents.add(css['signal'])
            for fg in ['ink','muted','blue','signal']:
                for bg in ['surface','field','bg','tint']:
                    a,b=luminance(css[fg]),luminance(css[bg])
                    assert max(a,b)/min(a,b) >= (3 if fg=='signal' else 4.5),(name,tone,fg,bg)
            shot(name+'-'+tone)
        assert len(accents)==6
    palette('cobalt')
    page.locator('.theme-button').click()
    expect(root).to_have_attribute('data-theme','light')
    expect(root).to_have_attribute('data-tone','light')
    page.reload()
    page.locator('.columns').wait_for()
    expect(root).to_have_attribute('data-palette','cobalt')
    expect(root).to_have_attribute('data-tone','light')
    for w in [1280,961,768,570,430,390,375,320]:
        page.set_viewport_size(dict(width=w,height=820))
        launch.click()
        assert gallery.evaluate('el=>el.scrollWidth<=el.clientWidth+1'),w
        if w <= 730:
            assert gallery.evaluate('el=>el.closest("dialog").offsetWidth===innerWidth'),w
        assert launch.evaluate('el=>el.getBoundingClientRect().right<=innerWidth'),w
        shot('dialog-'+str(w))
        page.keyboard.press('Escape')
    page.set_viewport_size(dict(width=1440,height=900))
    navigate(page,'Verbrauch')
    plot=page.locator('.chart svg').first
    plot.wait_for()
    for name in ['iris','forest','copper']:
        palette(name)
        signal=variables()['signal']
        page.wait_for_function("""c => [...document.querySelectorAll('.chart svg path')].some(p=>
            [p.getAttribute('fill'),p.getAttribute('stroke')].some(v=>v?.toLowerCase()===c))""",arg=signal,timeout=5000)
    shot('chart')
    navigate(page,'Einstellungen')
    page.locator('.preferences-nav [href$="/darstellung"]').click()
    group=page.locator('.preferences-panel .theme-gallery')
    group.locator('button[data-value=system]').click()
    expect(root).to_have_attribute('data-tone','dark')
    group.locator('button[data-palette=iris]').click()
    expect(root).to_have_attribute('data-palette','iris')
    expect(group.locator('.theme-card[aria-pressed=true]')).to_have_count(1)
    shot('settings')
    # Both tabs share this test browser's storage, independent of dashboard settings.
    other = page.context.new_page()
    other.emulate_media(color_scheme='light')
    other.route('**/api/**',lambda r:r.continue_() if r.request.method=='GET' else r.abort())
    other.goto(url)
    other.locator('.palette-button').wait_for(timeout=35000)
    expect(other.locator('html')).to_have_attribute('data-palette','iris')
    expect(other.locator('html')).to_have_attribute('data-tone','light')
    other.locator('.palette-button').click()
    other.locator('button[data-palette=forest]').click()
    expect(root).to_have_attribute('data-palette','forest')
    expect(root).to_have_attribute('data-tone','dark')
    other.close()
    group.locator('button[data-palette=iris]').click()
    for width in [390,320]:
        page.set_viewport_size(dict(width=width,height=864))
        page.evaluate('scrollTo(0,0)')
        shot('settings-'+str(width))
    page.get_by_role('button',name='Abmelden').first.click()
    assert not errors,errors
    browser.close()
    print('OK · 6 Themes, je 2 Modi, Systemwechsel, Kontraste, 8 Breiten, Diagramme und Speicherung')
