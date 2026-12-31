"""End-to-end WebAuthn check with disposable PostgreSQL, TLS and a virtual authenticator."""
import os
import network_browser
import secrets
import ssl
import subprocess
import tempfile
import time
import urllib.request
from contextlib import ExitStack
from pathlib import Path
from navigation import navigate
from playwright.sync_api import sync_playwright, expect

def run(*args):
    return subprocess.check_output(args, text=True).strip()

def docker(*args):
    return run('docker',*args)

def stop_container(cid):
    subprocess.run(['docker','stop','-t','2',cid],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def shot(name):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),name
    if os.getenv('SHOTS'):
        page.screenshot(path=os.environ['SHOTS']+'/'+name+'.png',animations='disabled')

name='monitor-test.local'
image=os.getenv('API_TEST_IMAGE','codex-monitor-web')
with ExitStack() as stack:
    root=Path(stack.enter_context(tempfile.TemporaryDirectory()))
    password=secrets.token_urlsafe(27)
    key,crt=str(root/'key'),str(root/'crt')
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
                   '-subj','/CN='+name,'-addext',f'subjectAltName=DNS:{name},IP:127.0.0.1',
                   '-out',crt,'-keyout',key],check=True,stderr=subprocess.DEVNULL)
    pub = subprocess.check_output(['openssl','x509','-in',crt,'-pubkey','-noout'])
    der = subprocess.check_output(['openssl','pkey','-pubin','-outform','der'],input=pub)
    import base64, hashlib
    pin=base64.b64encode(hashlib.sha256(der).digest()).decode()
    db=docker('run','--rm','-d','--tmpfs','/var/lib/postgresql','-e','POSTGRES_HOST_AUTH_METHOD=trust',
              '-p','127.0.0.1::8443','postgres:18-alpine','-c','listen_addresses=127.0.0.1')
    stack.callback(stop_container, db)
    port=docker('port',db,'8443/tcp').split(':')[-1]
    for _ in range(60):
        if not subprocess.run(['docker','exec',db,'pg_isready','-h','127.0.0.1','-U','postgres'],
                              stdout=subprocess.DEVNULL).returncode:
            break
        time.sleep(1)
    base,relay_args=network_browser.prepare(stack,root,port)
    web=docker('run','--rm','-d','--network','container:'+db,
               '-v',str(root)+':/example:ro','-e','PGHOST=127.0.0.1','-e','PGUSER=postgres',
               *relay_args,'-e','GATEWAY='+docker('inspect','--format','{{.NetworkSettings.Networks.bridge.Gateway}}',db),
               '-e','DASHBOARD_PASSWORD='+password,'-e','PASSKEY_HOST='+name,
               image,'python','-c',
               'import uvicorn,server;server.news_worker=lambda stop:None;uvicorn.run(server.app,host="0.0.0.0",port=8443,access_log=False,ssl_keyfile="/example/key",ssl_certfile="/example/crt")')
    stack.callback(stop_container,web)
    local='https://127.0.0.1:'+port
    url='https://'+name+':'+str(base)
    for _ in range(45):
        try:
            with urllib.request.urlopen(local+'/health',timeout=2,context=ssl.create_default_context(cafile=crt)) as response:
                assert response.status==200
                break
        except OSError:
            time.sleep(.5)
    else:
        print(docker('logs',web)[-650:])
        raise RuntimeError('Testserver nicht erreichbar')
    pw=stack.enter_context(sync_playwright())
    browser=pw.chromium.launch(args=['--host-resolver-rules=MAP '+name+' 127.0.0.1',
                                    '--ignore-certificate-errors-spki-list='+pin,'--no-proxy-server'])
    stack.callback(browser.close)
    page=browser.new_page(viewport=dict(width=1280,height=900),service_workers='block',locale='de-DE',
                          timezone_id='Europe/Berlin',reduced_motion='reduce')
    page.set_default_timeout(10000)
    cdp=page.context.new_cdp_session(page)
    cdp.send('WebAuthn.enable')
    auth=cdp.send('WebAuthn.addVirtualAuthenticator',{'options':dict(protocol='ctap2',transport='internal',
        hasResidentKey=True,hasUserVerification=True,isUserVerified=True,automaticPresenceSimulation=True)})
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    def password_login():
        page.locator('[name=password]').fill(password)
        page.locator('[type=submit]').click()
        expect(page.locator('.key-settings')).to_be_visible()
    def attempt(path,body):
        return page.evaluate("""async ([path,body])=>(await fetch('/api/passkeys/'+path,{method:'POST',
            headers:{'X-Monitor':'1','Content-Type':'application/json'},body:JSON.stringify(body)})).status""",[path,body])
    network_browser.exercise(page,local,name,password,crt,base,root/'network')
    page.goto(local)
    assert attempt('login/options',{}) == 403
    expect(page.locator('.passkey-address')).to_have_attribute('href',url+'/#einstellungen')
    page.locator('.passkey-address').click()
    expect(page.locator('.first-key')).to_be_visible()
    assert attempt('register/options',{}) == 401
    password_login()
    assert attempt('register/verify',{'credential':{}}) == 400
    page.get_by_role('button',name='Passkey einrichten',exact=True).click()
    expect(page.locator('.saved-key')).to_have_count(1)
    assert len(cdp.send('WebAuthn.getCredentials',auth)['credentials'])==1
    assert attempt('register/options',{}) == 403
    assert attempt('remove',{'id':1,'password':'wrong'}) == 403
    shot('registered')
    page.get_by_text('Abmelden',exact=True).click()
    expect(page.locator('.key-login')).to_be_visible()
    shot('login')
    page.set_viewport_size(dict(width=375,height=812))
    shot('login-mobile')
    page.locator('.key-login').click()
    expect(page.locator('.wordmark')).to_be_visible()
    assert attempt('login/verify',{'credential':{}}) == 400
    navigate(page, 'Einstellungen')
    expect(page.locator('.saved-key')).to_contain_text('Diese Sitzung')
    expect(page.locator('.saved-key')).to_contain_text('Zuletzt genutzt')
    shot('settings-mobile')
    page.locator('.saved-key button').click()
    page.locator('.key-action [name=password]').fill(password)
    page.get_by_role('button',name='Passkey entfernen',exact=True).click()
    expect(page.locator('.first-key')).to_be_visible()
    expect(page.locator('.key-login')).to_have_count(0)
    assert docker('exec',db,'psql','-U','postgres','-Atc','select count(*) from sessions')=='0'
    page.goto(url+'/#einstellungen')
    password_login()
    expect(page.locator('.saved-key')).to_have_count(0)
    assert not errors,errors
    print('OK · Ersteinrichtung, Passkey-Login mit Nutzerprüfung, Entfernen, Sitzungsende und Passwort-Rückweg')
