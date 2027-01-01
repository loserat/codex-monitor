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
            agents=[dict(device_id='A', codex=[dict(server='demo',tool='hidden',disabled=True)], hermes=[dict(name='Demo', tools=[], usage=[
                dict(session='a'*24, provider='xAI', host='api.x.ai', last=now-20)])])],
            unmeasured=[], alerts=[], limits=[], news=[])
parent = dict(session='a'*24, source='codex', started=now-300, ts=now-10, sub=False, model='demo',
              path_id='abc', state='running', tool='read_file', total=123)
child = dict(parent, session='b'*24, parent=parent['session'], sub=True, state='finished', path_id=None)
rows = [child, dict(parent, session='c'*24, ts=now-130), parent,
        dict(parent, source='claude', state='waiting', path_id=None),
        dict(parent, source='hermes', state='recent', path_id=None, model='grok', tool='mcp__test__search')]
parent['actions'] = [dict(id=str(n)*24, ts=now-20+n, tool=tool)
                     for n,tool in enumerate(('exec_command','mcp__demo__hidden','exec_command'))]
snapshot = dict(now=now, reports=[dict(device_id='A', observed=now, rows=rows)])


def serve(route):
    url = route.request.url
    if not url.startswith('https://monitor.invalid/'):
        return route.abort()
    path = url.split('?')[0].split('.invalid/')[1]
    if path == 'api/integrations':
        patch = route.request.post_data_json
        local = data['local']
        if 'source' in patch:
            local['enabled'][patch['source']] = patch['enabled']
        elif 'codex_provider' in patch:
            local['codex_excluded'] = [] if patch['enabled'] else [patch['codex_provider']]
        else:
            local['excluded'] = [] if patch['enabled'] else [patch['provider']]
        return route.fulfill(json={'ok':True})
    if path == 'api/data':
        return route.fulfill(json=data)
    if path == 'api/activity':
        if '?actions=true' in url:
            return route.fulfill(json=snapshot)
        return route.fulfill(json=dict(now=snapshot['now'], reports=[dict(device_id='A', observed=now,
                                 rows=[{k:v for k,v in row.items() if k!='actions'} for row in rows])]))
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
        button = page.locator('.rail nav [data-page=live]')
        expect(button).to_have_accessible_name('Live')
        expect(button.locator('b')).to_have_text('1')
        button.click()
        expect(page).to_have_url('https://monitor.invalid/#live')
        expect(button).to_have_attribute('aria-current','page')
        expect(page.locator('dialog')).to_have_count(0)
        tree = page.locator('.agent-tree')
        log = page.locator('.event-log')
        expect(log.locator('[data-type=call]')).to_have_count(2)
        expect(log).not_to_contain_text('hidden')
        log.locator('[data-type=call]').first.click()
        expect(log.locator('.log-clear')).to_contain_text('aaaaaa')
        expect(log).not_to_contain_text('Claude')
        log.locator('.log-clear').click()
        expect(log).to_contain_text('Claude')
        pause = page.locator('.live-pause')
        pause.click()
        parent['actions'].append(dict(id='f'*24, ts=now-10,tool='apply_patch'))
        with page.expect_response('**/api/activity?actions=true'):
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(log).not_to_contain_text('apply_patch')
        pause.click()
        expect(log).to_contain_text('apply_patch')
        parent['actions'].pop()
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
            assert page.locator('.live-page').evaluate('d=>d.scrollWidth<=d.clientWidth+1'),width
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),width
        topologies = page.locator('.rail nav [data-page=topologien]')
        page.set_viewport_size(dict(width=320, height=800))
        page.locator('.show-log').click()
        assert log.bounding_box()['y'] < tree.bounding_box()['y']
        expect(page.locator('.dock button').nth(2)).to_have_attribute('data-page','topologien')
        pause.click()
        page.locator('.dock [data-page=topologien]').click()
        expect(page).to_have_url('https://monitor.invalid/#topologien')
        expect(page.locator('h1')).to_have_text('Topologien' if lang == 'de' else 'Topologies')
        expect(page.locator('.live-page')).to_have_attribute('data-paused','true')
        pause.click()
        expect(log).to_have_count(0)
        page.set_viewport_size(dict(width=1440,height=900))
        expect(topologies).to_have_attribute('aria-current','page')
        graph = page.locator('.topology')
        expect(graph.locator('[data-kind=agent].topology-node')).to_have_count(5)
        expect(graph.locator('.topo-host')).to_have_count(1)
        expect(graph.locator('.topo-inspector')).to_be_visible()
        expect(graph.locator('button[data-kind=api]')).to_contain_text('xAI')
        expect(graph.locator('button[data-kind=mcp]')).to_contain_text('search')
        graph.locator('button[data-kind=mcp]').click()
        expect(graph.locator('.topo-inspector')).to_contain_text('api.x.ai')
        expect(graph.locator('button[data-kind=agent][data-focus=true]')).to_have_count(1)
        page.locator('.show-log').click()
        expect(log.locator('.log-clear')).to_contain_text('Hermes')
        page.locator('.show-log').click()
        graph.locator('.open-live').click()
        expect(page).to_have_url('https://monitor.invalid/#live')
        expect(tree.locator('[aria-expanded=true]')).to_contain_text('Hermes')
        expect(log.locator('.log-clear')).to_contain_text('Hermes')
        page.go_back()
        expect(graph.locator('.topo-inspector')).to_contain_text('api.x.ai')
        for width in (320,375,430,768,1024,1440):
            page.set_viewport_size(dict(width=width, height=800))
            page.wait_for_timeout(90)
            assert page.locator('.live-page').evaluate('d=>d.scrollWidth<=d.clientWidth+1'),width
            assert graph.locator('.topology-canvas').evaluate('''canvas=>{
              const nodes=[...canvas.querySelectorAll('.topology-node')].map(e=>e.getBoundingClientRect())
              return nodes.every((a,i)=>nodes.slice(i+1).every(b=>
                a.right<=b.left || a.left>=b.right || a.bottom<=b.top || a.top>=b.bottom))
            }'''),width
        zoom=graph.locator('.topology-controls button')
        initial=int(zoom.nth(1).inner_text().strip('%'))
        zoom.last.click()
        assert int(zoom.nth(1).inner_text().strip('%'))>initial
        zoom.nth(1).click()
        expect(zoom.nth(1)).to_contain_text(str(initial)+'%')
        page.reload()
        expect(graph).to_be_visible()
        # The same session key on another device must never adopt this parent.
        snapshot['reports'].append(dict(device_id='B', observed=now, rows=[child]))
        page.reload()
        expect(graph.locator('.topo-host')).to_have_count(2,timeout=8500)
        expect(graph.locator('button[data-kind=agent]')).to_have_count(6)
        orphan = 'Übergeordnete Sitzung nicht im Ausschnitt' if lang=='de' else 'Parent session outside this view'
        expect(graph.locator(f'button[title*="{orphan}"]')).to_have_count(1)
        snapshot['reports'].pop()
        page.locator('.agent-tabs:not(.agent-views) button').last.click()
        expect(graph.locator('button[data-kind=agent]')).to_have_count(1)
        button.click()
        expect(tree.locator('.agent-entry')).to_have_count(1)
        snapshot['now'] = now + 21
        expect(button.locator('b')).to_have_count(0,timeout=8500)
        expect(page.locator('.agent-empty-state')).to_be_visible()
        page.locator('.rail nav [data-page=einstellungen]').click()
        expect(tree).to_have_count(0)
        page.close()
        snapshot['now'] = now
        assert not errors, errors
    for lang in ('de', 'en'):
        data['local'] = dict(enabled=dict(codex=True,hermes=True,claude=False),
                             available=dict(codex=True,hermes=True,claude=False),
                             observed=now,providers=['openai','xai'],excluded=[],
                             codex_providers=['openai'],codex_excluded=[])
        page = browser.new_page(service_workers='block', reduced_motion='reduce')
        page.route('**/*', serve)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.add_init_script(f"localStorage.setItem('language','{lang}')")
        page.goto('https://monitor.invalid/#geraete')
        expect(page).to_have_url('https://monitor.invalid/#einstellungen/agenten')
        expect(page.locator('[data-page=geraete]')).to_have_count(0)
        expect(page.locator('[data-detection=claude]')).to_have_attribute('data-state','missing')
        expect(page.locator('[data-detection=codex]')).to_have_attribute('data-state','detected')
        for field in ('data-source=hermes', 'data-provider=openai', 'data-codex-provider=openai'):
            toggle=page.locator('[role=switch]['+field+']')
            for expected in ('false','true'):
                toggle.click()
                expect(toggle).to_have_attribute('aria-checked',expected)
        expect(page.locator('input[type=password],select')).to_have_count(0)
        page.locator('.sync-state').click()
        expect(page.locator('.source-options [data-agent=claude]')).to_have_count(0)
        page.locator('.source-options [data-agent=hermes]').click()
        expect(page).to_have_url('https://monitor.invalid/#live')
        expect(page.locator('.agent-tree .agent-entry')).to_have_count(1)
        expect(page.locator('.agent-tree')).to_contain_text('Hermes')
        page.locator('.rail [data-page=topologien]').click()
        expect(page.locator('.topo-host')).to_have_count(1)
        expect(page.locator('.topo-host')).to_contain_text('Hermes')
        page.locator('.local-agents button').first.click()
        expect(page.locator('.topo-host')).to_have_count(2)
        expect(page.locator('.topo-host').first).not_to_contain_text('Demo')
        for width in (320,375,430,768,1024,1060,1440):
            page.set_viewport_size(dict(width=width, height=800))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),width
        page.set_viewport_size(dict(width=320,height=810))
        page.locator('.sync-state').click()
        page.locator('.source-options .link').click()
        expect(page.locator('.integrations')).to_be_visible()
        for width in (320,375,430,768,1024,1440):
            page.set_viewport_size(dict(width=width, height=800))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),width
        assert not errors, errors
        page.close()
    print('OK · local agent choices, agent and provider switches, redirects, no device navigation')
    browser.close()
    print('OK · Live tree, topology, provider and device separation, event and collector expiry, filters, 2 languages, 6 widths')
