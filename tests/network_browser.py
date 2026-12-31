"""Private, disposable network settings test, called by passkey_browser.py.

The test relay binds only to loopback. A fixed synthetic peer represents a
second LAN client. The UI always uses the test server's direct loopback port.
"""
import asyncio
import contextlib
import os
from pathlib import Path
import socket
import ssl
import sys
import threading
import urllib.request
from playwright.sync_api import expect

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from network_policy import Network, load, write
from scripts.relay import Relay

ADDRESS='192.168.3.8'
SUBNET='192.168.3.0/24'
PEER='192.168.3.19'


class LoopbackRelay(Relay):
    async def bind(self, port):
        return await asyncio.start_server(self.connection,'127.0.0.1',port)


class LoopbackPolicy(Network):
    def permits(self, policy, peer, port):
        assert peer=='127.0.0.1'
        return super().permits(policy, PEER, port)


def reserve():
    s=socket.socket()
    s.bind(('127.0.0.1',0))
    s.listen()
    return s


def prepare(stack,root,target):
    # The actual listener is reserved on loopback only.
    with reserve() as s:
        base=s.getsockname()[1]
    folder=root/'network'
    folder.mkdir()
    net=LoopbackPolicy(ADDRESS,SUBNET,base,target)
    write(folder/'active.json',net.initial())
    relay=LoopbackRelay(net,folder)
    loop=asyncio.new_event_loop()
    def worker():
        task=loop.create_task(relay.run())
        def stop():
            loop.call_soon_threadsafe(task.cancel)
        stack.callback(stop)
        with contextlib.suppress(asyncio.CancelledError):
            loop.run_until_complete(task)
        loop.close()
    thread=threading.Thread(target=worker,daemon=True)
    stack.callback(thread.join,2)
    thread.start()
    env=['-v',str(folder)+':/network','-e','RELAY_ENABLED=1','-e','COLLECTOR_IP='+ADDRESS,
         '-e','RELAY_TARGET='+str(target),'-e','LAN='+SUBNET,'-e','DASHBOARD_PORT='+str(base)]
    return base,env


def exercise(page,local,name,password,crt,base,folder):
    def available(port):
        try:
            ctx=ssl.create_default_context(cafile=crt)
            with urllib.request.urlopen(f'https://127.0.0.1:{port}/health',timeout=2,context=ctx) as result:
                return result.status==200
        except (OSError,ConnectionError):
            return False

    def apply():
        page.locator('.network-save input').fill(password)
        page.get_by_role('button',name='Änderungen übernehmen').click()

    def saved(mode):
        expect(page.locator('.network-save')).to_have_count(0)
        expect(page.locator('.network-state')).to_have_text(mode)
        expect(page.locator('.network-check')).to_contain_text('Freigabe übernommen')

    assert available(base)
    page.goto(local+'/#einstellungen/netzwerk')
    page.locator('[name=password]').fill(password)
    page.locator('[type=submit]').click()
    expect(page.locator('.network-state')).to_have_text('Heimnetz')
    original=load(folder/'active.json')
    page.locator('[value=list]').check()
    page.locator('.network-list textarea').fill('1.1.1.1')
    apply()
    expect(page.locator('.network-editor [role=alert]')).to_contain_text('Geräteadressen')
    page.locator('.network-list textarea').fill(PEER)
    page.locator('.network-save input').fill('incorrect')
    page.get_by_role('button',name='Änderungen übernehmen').click()
    expect(page.locator('.network-editor [role=alert]')).to_contain_text('Passwort')
    assert load(folder/'active.json')==original
    apply()
    saved('Ausgewählte Geräte')
    assert available(base)
    assert 'password' not in load(folder/'request.json')
    stale=page.evaluate('''async data=>(await fetch('/api/network',{method:'POST',headers:{'X-Monitor':'1','Content-Type':'application/json'},body:JSON.stringify(data)})).status''',dict(original,password=password))
    assert stale==409
    assert load(folder/'active.json')['mode']=='list'
    page.locator('[value=local]').check()
    apply()
    saved('Nur Server')
    assert not available(base)
    with reserve() as held:
        new=held.getsockname()[1]
        page.locator('#access-port').fill(str(new))
        page.locator('[value=lan]').check()
        apply()
        expect(page.locator('.network-editor [role=alert]')).to_contain_text('Port frei')
    assert load(folder/'active.json')['mode']=='local'
    apply()
    saved('Heimnetz')
    assert available(new) and not available(base)
    assert page.evaluate("fetch('/api/passkeys/info').then(r=>r.json()).then(j=>j.origin)")==f'https://{name}:{new}'
    page.reload()
    expect(page.locator('#access-port')).to_have_value(str(new))
    page.locator('#access-port').fill(str(base))
    apply()
    saved('Heimnetz')
    assert available(base) and not available(new)
    page.get_by_text('Abmelden',exact=True).click()
    expect(page.locator('[name=password]')).to_be_visible()
    print('OK · Zugriffsliste, falsches Passwort, IP-Grenzen, Nur Server, Portkonflikt, Wechsel und Rückkehr')
