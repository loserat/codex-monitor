"""Offline agent tree regression. Only synthetic signals, no login or host access."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import time

root = (Path(__file__).resolve().parents[1] / 'ui/dist').resolve()
now = int(time.time())
history = dict(models=[], count=0, summary=None)
stats = dict(model_history=dict(all=history, chats=history), forecasts={}, news_failed=[], saved=None)
data = dict(devices=[dict(id='A', name='Demo', stats=stats, revoked=False, last=now)],
            settings=dict(read=[], disabled=[], projects={}, rates=[], prices=[], bookings=[]),
            projects=[dict(path_id='abc', display='Studio')], stats=stats, events=[],
            agents=[dict(device_id='A', codex=[], hermes=[dict(name='Demo', tools=[], usage=[
                dict(session='a'*24, provider='xAI', host='api.x.ai', last=now-20)])])],
            unmeasured=[], alerts=[], limits=[], news=[])
parent = dict(session='a'*24, source='codex', started=now-300, ts=now-10, sub=False, model='demo',
              path_id='abc', state='running', tool='read_file', total=123)
child = dict(parent, session='b'*24, parent=parent['session'], sub=True, state='finished', path_id=None)
rows = [child, dict(parent, session='c'*24, ts=now-130), parent,
        dict(parent, source='claude', state='waiting', path_id=None),
        dict(parent, source='hermes', state='recent', path_id=None, model='grok', tool='mcp__test__search')]
snapshot = dict(now=now, reports=[dict(device_id='A', observed=now, rows=rows)])


def serve(route):
    url = route.request.url
    if not url.startswith('https://monitor.invalid/'):
        return route.abort()
    path = url.split('?')[0].split('.invalid/')[1]
    if path == 'api/data':
        return route.fulfill(json=data)
    if path == 'api/activity':
        return route.fulfill(json=snapshot)
    if path.startswith('api/'):
        return route.fulfill(json={})
    target = (root / (path or 'index.html')).resolve()
    if root in target.parents and target.is_file():
        return route.fulfill(path=target)
    return route.abort()


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for lang in ('de', 'en'):
        page = browser.new_page(service_workers='block', reduced_motion='reduce')
        page.route('**/*', serve)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.add_init_script(f"localStorage.setItem('language','{lang}')")
        page.goto('https://monitor.invalid/#einstellungen/darstellung')
        button = page.locator('.activity-button')
        expect(button).to_have_accessible_name('Agenten live' if lang == 'de' else 'Live agents')
        expect(button.locator('b')).to_have_text('1')
        button.click()
        tree = page.locator('.agent-tree')
        expect(tree.locator('.agent-run')).to_have_count(4)
        expect(tree.locator('.agent-run').first.locator('.agent-entry')).to_have_count(2)
        expect(tree.locator('[data-state=stale]')).to_have_count(1)
        expect(tree).to_contain_text('Studio')
        expect(tree).to_contain_text('Claude Code')
        expect(tree).to_contain_text('Hermes')
        tree.locator('.agent-entry > button').first.click()
        expect(tree.locator('dd').get_by_text('read_file', exact=True)).to_be_visible()
        for width in (320,375,430,768,1024,1440):
            page.set_viewport_size(dict(width=width, height=800))
            assert page.locator('dialog').evaluate('d=>d.scrollWidth<=d.clientWidth+1'),width
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),width
        views = page.locator('.agent-views button')
        views.last.click()
        graph = page.locator('.topology')
        expect(graph.locator('[data-kind=agent].topology-node')).to_have_count(5)
        expect(graph.locator('.topo-host')).to_have_count(1)
        expect(graph.locator('.topo-inspector')).to_be_visible()
        expect(graph.locator('button[data-kind=api]')).to_contain_text('xAI')
        expect(graph.locator('button[data-kind=mcp]')).to_contain_text('search')
        graph.locator('button[data-kind=mcp]').click()
        expect(graph.locator('.topo-inspector')).to_contain_text('api.x.ai')
        expect(graph.locator('button[data-kind=agent][data-focus=true]')).to_have_count(1)
        for width in (320,375,430,768,1024,1440):
            page.set_viewport_size(dict(width=width, height=800))
            page.wait_for_timeout(90)
            assert page.locator('dialog').evaluate('d=>d.scrollWidth<=d.clientWidth+1'),width
            assert graph.locator('.topology-canvas').evaluate('''canvas=>{
              const nodes=[...canvas.querySelectorAll('.topology-node')].map(e=>e.getBoundingClientRect())
              return nodes.every((a,i)=>nodes.slice(i+1).every(b=>
                a.right<=b.left || a.left>=b.right || a.bottom<=b.top || a.top>=b.bottom))
            }'''),width
        zoom=graph.locator('.topology-controls button')
        zoom.last.click()
        expect(zoom.nth(1)).to_contain_text('120%')
        zoom.nth(1).click()
        expect(zoom.nth(1)).to_contain_text('100%')
        page.keyboard.press('Escape')
        button.click()
        expect(graph).to_be_visible()
        # The same session key on another device must never adopt this parent.
        snapshot['reports'].append(dict(device_id='B', observed=now, rows=[child]))
        page.keyboard.press('Escape')
        button.click()
        expect(graph.locator('.topo-host')).to_have_count(2,timeout=8500)
        expect(graph.locator('button[data-kind=agent]')).to_have_count(6)
        orphan = 'Übergeordnete Sitzung nicht im Ausschnitt' if lang=='de' else 'Parent session outside this view'
        expect(graph.locator(f'button[title*="{orphan}"]')).to_have_count(1)
        snapshot['reports'].pop()
        page.locator('.agent-tabs:not(.agent-views) button').last.click()
        expect(graph.locator('button[data-kind=agent]')).to_have_count(1)
        views.first.click()
        expect(tree.locator('.agent-entry')).to_have_count(1)
        snapshot['now'] = now + 21
        expect(button.locator('b')).to_have_count(0,timeout=8500)
        expect(page.locator('.agent-empty-state')).to_be_visible()
        page.keyboard.press('Escape')
        expect(tree).to_have_count(0)
        page.close()
        snapshot['now'] = now
        assert not errors, errors
    browser.close()
    print('OK · Live tree, topology, provider and device separation, event and collector expiry, filters, 2 languages, 6 widths')
