"""Run only with tests/api.sh against an empty, disposable database."""
import json
import http.cookiejar
import urllib.request
import urllib.error
import time
import threading
import uvicorn
import server
import host_mode

server.news_worker = lambda stop: None
threading.Thread(target=uvicorn.run, args=(server.app,), kwargs=dict(access_log=False), daemon=True).start()
client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def call(path, body=None, token=None, expected=200, csrf=True):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer '+token
    if csrf:
        headers['X-Monitor'] = '1'
    if path != 'login' and cookie:
        headers['Cookie'] = cookie
    req = urllib.request.Request('http://127.0.0.1:8000/api/'+path,
                                 None if body is None else json.dumps(body).encode(), headers)
    try:
        res = client.open(req)
    except urllib.error.HTTPError as error:
        res = error
    assert res.status == expected, (path, res.status, expected)
    if path=='login' and expected == 200:
        assert 'Secure' in res.headers['Set-Cookie'] and 'HttpOnly' in res.headers['Set-Cookie']
        return res.headers['Set-Cookie'].split(';')[0]
    if expected==200:
        return json.load(res)


cookie = None
for _ in range(60):
    try:
        call('data', expected=401)
        break
    except urllib.error.URLError:
        time.sleep(.2)
call('network',expected=401)
call('activity',expected=401)
call('limits',expected=401)
call('login', {'password':'wrong'}, expected=401)
call('login', {'password':server.PASSWORD}, expected=403, csrf=False)
cookie = call('login', {'password':server.PASSWORD})
assert 'paths' in call('openapi.json')
assert not call('network')['managed']
update=dict(mode='lan',port=8100,allow=[],revision='1'*24,password=server.PASSWORD)
call('network',update,expected=403,csrf=False)
call('network',dict(update,password='incorrect'),expected=403)
call('network',dict(update,mode='internet'),expected=422)
call('network',dict(update,port=80),expected=422)
call('network',update,expected=503)
print('OK · Zugriffsschutz und schreibgeschützte Netzwerkeinstellungen ohne Relay')
devices = []
for name in ['A','B']:
    pair = dict(code=call('code',{})['code'],name=name)
    devices.append(call('pair',pair))
    call('pair',pair,expected=401)
event = dict(id='same',chat='chat',parent=None,project='A',path_id='path',title=None,
             kind='chat',model='test',effort=None,task='turn',ts=1704067200,
             input=100,cached=80,write=0,output=20,reasoning=10,total=120)
limit = dict(key='a',ts=1704067200,minutes=300,used=35,credits=None,plan=None,reset=None,extra=None)
batch = dict(events=[event], limits=[limit], quality={})
call('sync',batch,expected=401)
for device in devices:
    for _ in range(2):
        call('sync',batch,device['token'])
call('sync',dict(batch,events=[dict(event,chat_text='forbidden')]),devices[0]['token'],422)
call('sync',dict(batch,events=[dict(event,total=121)]),devices[0]['token'],422)
call('revoke',{'id':devices[0]['device_id']})
call('sync',batch,devices[0]['token'],401)
call('settings',dict(projects={'path':dict(name='Gemeinsam',group='G',hidden=False)},
                     prices=[dict(model='test',input=1,cached=.5,output=2,currency='EUR',date='2024-01-01')]))
data = call('data?start=2024-01-02&end=2024-01-02')
assert len(data['events'])==len(data['limits'])==1
row = data['events'][0]
assert row['previous'] and row['eur']==.0001 and row['project']=='Gemeinsam'
# Reusing a snapshot must preserve period flags and respect pricing edits.
snapshot = server.usage_store.snapshot
assert not call('data?compact=true')['events'][0]['previous']
assert server.usage_store.snapshot is snapshot and 'previous' not in snapshot.measured[0]
call('settings', dict(rates=[dict(date='2024-01-01', eur_per_usd=.5)]))
assert call('data')['events'][0]['usd'] == .0002
call('settings', dict(prices=[dict(data['settings']['prices'][0], output=7)]))
assert call('data')['events'][0]['eur'] == .0002
call('settings',dict(prices=data['settings']['prices'], rates=[]))
assert call('data')['events'][0]['usd'] is None
# Same local folder and project name, two machines, distinct requests.
device_a,device_b=(device['device_id'] for device in devices)
call('sync',dict(batch,events=[dict(event,id='mbp',chat='b'*24,ts=event['ts']+1)]),devices[1]['token'])
call('settings', {'projects':{}})
both=call('data')
assert len(both['events'])==2 and len(both['limits'])==1
assert {row['project'] for row in both['events']}=={'A · A','A · B'}
assert len({r['path_id'] for r in both['events']})==2
assert {r['device_id'] for r in both['events']}=={device_a,device_b}
assert [d['stats']['projects'] for d in both['devices']]==[1,1]
assert sum(r['total'] for r in both['events'])==240
full=both['stats']['model_history']['all']
assert full['count']==1 and full['summary']['total']==240 and full['summary']['projects']==2
assert full['summary']['sessions']==2 and full['models'][0]['name']=='test'
assert [d['stats']['model_history']['all']['summary']['total'] for d in both['devices']]==[120,120]
outside=call('data?start=2025-01-01&end=2025-01-02')
assert not outside['events'] and outside['stats']['model_history']['all']==full
# Snapshots are cumulative, scoped to the paired device, and independent of Codex limits.
sample=dict(session='a'*24, sub=True, calls=4, first=100,last=115)
model=dict(sample, model='demo',provider='test',host='custom',task='',input=11,output=8,
           cached=12,write=0,reasoning=5)
tool=dict(sample,server='local',tool='read',disabled=False)
profile=dict(name='Example',usage=[model],tools=[tool])
payload=dict(observed=100,hermes=[profile])
token=devices[1]['token']
# Live metadata is short-lived, authenticated, filtered and separate from usage.
stamp = int(time.time())
item = dict(source='codex', session='b'*24, sub=False, path_id='d'*64,
            state='running', started=stamp-100, ts=stamp, model='demo', tool='read')
child = dict(item, session='c'*24, parent=item['session'], sub=True)
action = dict(id='e'*24, ts=stamp-10, tool='read_file')
old_action = dict(action, id='f'*24, ts=stamp-2000)
live = dict(observed=stamp*1000, rows=[dict(item, actions=[action, old_action]), child])
for actions in ([dict(action, arguments='never')], [action, action], [dict(action, ts=stamp+60)],
                [dict(action, tool='/private/path')], [action]*25):
    call('activity', dict(live, rows=[dict(item, actions=actions)]), token, 422)
call('activity', live, expected=401)
call('activity', live, devices[0]['token'], 401)
call('activity', live, token, 403, csrf=False)
for bad in (dict(item, arguments='never'), dict(item, model='not a model'), dict(item, path_id=None),
            dict(item, parent=item['session']), dict(item, ts=stamp+60)):
    call('activity', dict(live, rows=[bad]), token, 422)
call('activity', dict(live, rows=[child, child]), token, 422)
call('activity', dict(live, observed=(stamp+500)*1000), token, 422)
call('activity', live, token)
call('activity', dict(live, rows=[], observed=stamp*1000-1), token)
reports = call('activity')['reports']
assert len(reports)==1 and reports[0]['device_id']==device_b
nodes = reports[0]['rows']
assert 'actions' not in nodes[0]
assert call('activity?actions=true')['reports'][0]['rows'][0]['actions'] == [action]
path_key = server.digest(device_b + ':' + 'd'*64)
assert nodes[1]['parent']==nodes[0]['session'] and nodes[0]['path_id']==path_key
call('settings', {'projects':{path_key:dict(name='Hidden',group='',hidden=True)}})
assert not call('activity?actions=true')['reports'][0]['rows']
call('settings', {'projects':{}})
call('activity', dict(live, rows=[], observed=stamp*1000+1), token)
assert not call('activity')['reports'][0]['rows']
print('OK · Live-Status, Berechtigungen, Zeitstempel, verborgene Projekte und leere Snapshots')
call('agents/sync',payload,expected=401)
call('agents/sync',payload,devices[0]['token'],401)
call('agents/sync',payload,token,403,csrf=False)
call('agents/sync',dict(payload,hermes=[dict(profile,tools=[dict(tool,arguments='blocked')])]),token,422)
call('agents/sync',dict(payload,codex=[]),token,422)
call('agents/sync',dict(payload,observed=101),token)
call('agents/sync',dict(payload,hermes=[]),token)
mcp=dict(id='d'*24,session='b'*24,server='s',tool='get',status='failed',ts=133,disabled=True)
for _ in range(2):
    call('agents/sync',dict(observed=102,codex=[mcp,mcp]),token)
updated=call('data?start=2025-01-01&end=2025-01-02')
assert updated['stats']['model_history']['all']==full and updated['limits']==both['limits']
assert len(updated['agents'])==1 and updated['agents'][0]['hermes']==[profile]
calls=updated['agents'][0]['codex']
assert len(calls)==1 and calls[0]['failed']==1 and calls[0]['calls']==1 and calls[0]['disabled']
print('OK · Hermes, getrennte MCP-Summen, abgewiesene Inhalte, Wiederholung und verspätete Zähler')
keys={r['device_id']:r['path_id'] for r in both['events']}
alias=dict(name='Gemeinsam',group='G',hidden=False)
call('settings',{'projects':{keys[device_b]:dict(alias,hidden=True)}})
assert [r['device_id'] for r in call('data')['events']]==[device_a]
assert not call('data')['agents'][0]['codex']
assert call('data')['stats']['model_history']['all']['summary']['total']==120
call('settings',{'projects':{key:alias for key in keys.values()}})
merged=call('data')
assert {r['project'] for r in merged['events']}=={'Gemeinsam'} and len(merged['events'])==2
assert merged['stats']['model_history']['all']['summary']['projects']==1
print('OK · Modellstatistik mit Quellenfilter, Zuordnungen und unabhängigem Gesamtzeitraum')
print('OK · Geräte, getrennte gleichnamige Projekte, Ausblenden, Zusammenführen und keine Doppelzählung')
schedule = {'weekdays':[5,6],'exceptions':{'2027-01-02':True,'2027-01-04':False}}
call('settings', {'schedule':schedule})
assert call('data')['settings']['schedule']==schedule
call('settings',{'schedule':{'weekdays':[8],'exceptions':{}}},expected=422)
schedule.update(reserve=10,strategy='early')
call('settings',{'schedule':dict(schedule,reserve=31)},expected=422)
call('settings',{'schedule':dict(schedule,strategy='invalid')},expected=422)
schedule['breaks'] = {'daily':{'minutes':480}, 'w0':{'start':1320,'minutes':480}, '2027-01-02':{'minutes':0}}
call('settings', {'schedule':schedule})
assert call('data')['settings']['schedule']==schedule
for rules in [
    {'w7':{'minutes':60}}, {'2027-02-29':{'minutes':60}},
    {'daily':{'minutes':-1}}, {'daily':{'minutes':1441}}, {'daily':{'minutes':True}},
    {'daily':{'minutes':0, 'start':30}}, {'daily':{'minutes':1440, 'start':0}},
    {'daily':{'minutes':10, 'start':1440}}, {'daily':{'minutes':1.5}},
]:
    call('settings',{'schedule':dict(schedule,breaks=rules)},expected=422)
assert call('data')['settings']['schedule']==schedule
# External reset information must never count as a personal reset or influence usage.
current = int(time.time())
before = call('data')
cache = {'forecast':{'item':dict(until=current+200, ts=current, last=current-100, p24=5, p48=12)},
         'timeline':{'item':dict(until=current+200, ts=current, grants=[],
                                  resets=[dict(kind='reset',ts=current-100,url='https://codex-reset.com/timeline/')])}}
with server.db() as conn:
    server.put(conn, 'news', {'codex_reset':cache})
after = call('data')
assert after['limits']==before['limits'] and after['stats']['resets']==before['stats']['resets']
assert after['settings']['schedule']==schedule and after['stats']['today']==before['stats']['today']
assert after['codex_reset']['source']=='https://codex-reset.com/' and len(after['news'])==1
assert len([a for a in after['alerts'] if a['type']=='global_reset'])==1
call('settings', {'disabled':['global_reset']})
assert not any(a['type']=='global_reset' for a in call('data')['alerts'])
print('OK · Öffentliche Meldung, Quellenangabe, abschaltbarer Hinweis und unveränderte Kontodaten')
# Switching to a local-only installation must retain only the verified host.
available = dict(codex=True, hermes=True, claude=False)
call('agents/local', dict(available=available), expected=401)
call('agents/local', dict(available=available), token, 403)
call('integrations', dict(source='codex', enabled=False), expected=409)
call('code', {})
with server.db() as conn:
    try:
        host_mode.activate(conn, server.digest(token))
    except ValueError:
        pass
    else:
        raise AssertionError('missing purge confirmation')
    assert conn.execute('select count(*) as n from devices').fetchone()['n']==2
    counts=host_mode.activate(conn, server.digest(token), purge=True, hermes=True)
assert counts==dict(devices=1,events=1,agent_reports=0,projects=1,pairing=1)
call('code', {}, expected=409)
call('pair',pair,expected=409)
call('revoke',{'id':device_b}, expected=409)
call('sync',batch,devices[0]['token'],401)
call('agents/local', dict(available=available), devices[0]['token'], 401)
call('agents/local', dict(available=dict(available,claude=1)), token, 422)
assert call('agents/local', dict(available=available), token)['enabled']==available
only=call('data')
assert only['local']['available']==available and only['local']['observed']
assert only['local']['providers']==['test'] and 'device_id' not in only['local']
assert len(only['devices'])==len(only['events'])==1 and only['devices'][0]['id']==device_b
assert only['stats']['model_history']['all']['summary']['total']==120
assert only['limits']==before['limits'] and set(only['settings']['projects'])=={keys[device_b]}
stamp=int(time.time())
signals=[dict(item,source=kind,session='a'*24,ts=stamp,provider='openai' if kind=='codex' else None) for kind in ('codex','hermes','claude')]
call('activity', dict(observed=stamp*1000+2, rows=signals),token)
def live_sources():
    return {r['source'] for r in call('activity')['reports'][0]['rows']}
assert live_sources()=={'codex','hermes'}
call('agents/sync',dict(observed=103, codex=[dict(mcp,provider='openai')],providers=['openai']),token)
assert call('data')['local']['codex_providers']==['openai']
call('integrations',dict(codex_provider='test',enabled=False),expected=422)
call('integrations',dict(codex_provider='openai',enabled=False))
assert not call('data')['agents'][0]['codex'] and live_sources()=={'hermes'}
call('integrations',dict(codex_provider='openai',enabled=True))
assert call('data')['agents'][0]['codex'] and live_sources()=={'codex','hermes'}
call('integrations',dict(source='codex',enabled=False),expected=403,csrf=False)
for bad in (dict(source='other'),dict(provider='never'),dict(source='codex',provider='test'),{},dict(api_key='no')):
    call('integrations', dict(bad,enabled=True), expected=422)
call('integrations',dict(provider='test',enabled=False))
hidden=call('data')
assert hidden['local']['excluded']==['test'] and hidden['local']['providers']==['test']
assert not hidden['agents'][0]['hermes'][0]['usage'] and not hidden['agents'][0]['hermes'][0]['tools']
assert live_sources()=={'codex'}
call('integrations',dict(provider='test',enabled=True))
assert call('data')['agents'][0]['hermes']==[profile]
call('integrations',dict(source='codex',enabled=False))
assert live_sources()=={'hermes'} and not call('data')['agents'][0]['codex']
call('integrations',dict(source='hermes',enabled=False))
assert not call('data')['agents'] and not live_sources()
assert call('data')['stats']['model_history']==only['stats']['model_history']
with server.db() as conn:
    assert not any(host_mode.activate(conn,server.digest(token)).values())
assert not any(call('agents/local',dict(available=available),token)['enabled'].values())
print('OK · local binding, explicit purge, denied pairing, discovery, integrations and provider visibility')
# Current window, exact details, incremental updates and out-of-order imports.
start = int(time.time()) - 100
archive = [dict(limit, key='codex/300', ts=start+i, used=i, reset=start+18000) for i in range(80)]
call('sync', dict(batch, events=[], limits=archive), token)
call('sync', dict(batch, events=[], limits=archive), token)
old = call('data?compact=true')
assert old['limit_count'] == 81 and len(old['limit_recent']) == 15
next_window = dict(archive[-1], ts=start+80, used=0, reset=start+18000+80)
call('sync', dict(batch, events=[], limits=[next_window]), token)
assert call('data?compact=true')['limit_count'] == 82
backfill = dict(limit, ts=start-1, key='codex/300', used=80, reset=start)
call('sync', dict(batch, events=[], limits=[backfill]), token)
compact = call('data?compact=true')
all_data = call('data')
assert compact['limit_count'] == len(all_data['limits']) == 83
assert compact['limit_summary']['codex/300'] == dict(first=start-1, count=82)
assert compact['stats']['resets'] == all_data['stats']['resets']
assert len(compact['limits']) < 83 and compact['limits'][-1] == next_window
assert call('limits?key=codex%2F300') == [[r['ts'],r['used']] for r in [backfill,*archive,next_window]]
assert (compact['limit_recent'][::-1]+call('limits?before=68')+call('limits?before=18')
        == all_data['limits'][::-1])
call('limits?before=-1', expected=422)
for path in ['/', '/api/data?compact=true', '/api/limits?before=0', '/sw.js']:
    req = urllib.request.Request('http://127.0.0.1:8000'+path, headers={'Cookie': cookie})
    with client.open(req) as response:
        assert response.headers['Cache-Control'] == 'no-store'
for asset in server.Path('static/assets').glob('*.js'):
    with client.open('http://127.0.0.1:8000/assets/'+asset.name) as response:
        assert 'immutable' in response.headers['Cache-Control']
print('OK · compact dashboard, archive, backfill, cache policy')
call('logout',{})
call('data',expected=401)
call('integrations',dict(source='codex',enabled=True),expected=401)
print('OK · Zugriff, Kopplung, Wiederholung, zwei Geräte, Widerruf, Schema, Kosten, Zeitraum, Zuordnung')
