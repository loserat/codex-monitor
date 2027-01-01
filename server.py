import os
import time
import secrets
import logging
import ssl
import threading
from collections import Counter, defaultdict, deque
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from hashlib import sha256
from ipaddress import ip_network, ip_address
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from fastapi import FastAPI, Request, Response, HTTPException, Depends
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
import analytics
import agents
import passkeys
import network_api
import reset_feed
import schema

ZONE = ZoneInfo("Europe/Berlin")
LAN = ip_network(os.environ["LAN"])
PASSWORD = os.environ["DASHBOARD_PASSWORD"]
if len(PASSWORD) < 16 or not LAN.is_private:
    raise RuntimeError("Privates Netz und mindestens 16 Zeichen erforderlich")


def now():
    return int(time.time())


def digest(value):
    return sha256(value.encode()).hexdigest()


def db():
    return psycopg.connect(row_factory=dict_row, connect_timeout=5)


def read(conn, key):
    return conn.execute('select value from kv where key=%s', (key,)).fetchone()['value']


def put(conn, key, value):
    conn.execute('update kv set value=%s where key=%s', (Jsonb(value), key))


def news_worker(stop):
    while not stop.is_set():
        try:
            with db() as conn:
                old = read(conn, 'news')
            cache = old.setdefault('codex_reset', {})
            changed = reset_feed.update(cache)
            if now() - old.get('attempt', 0) >= 3600:
                try:
                    items = analytics.fetch_news()
                    latest = {n['id']: n for n in old.get('items', []) + list(items)}
                    old.update(items=sorted(latest.values(), key=lambda n: -n['ts'])[:400],
                               ts=now(), failed=items.failed)
                except Exception:
                    old['failed'] = ['Alle Nachrichtenquellen']
                old['attempt'] = now()
                changed = True
            if changed:
                with db() as conn:
                    put(conn, 'news', old)
        except Exception:
            logging.exception("News-Aktualisierung fehlgeschlagen")
        stop.wait(30)


@asynccontextmanager
async def lifespan(app):
    with db() as conn:
        conn.execute("create table if not exists migrations(version text primary key)")
        for file in sorted(Path('migrations').glob('*.sql')):
            if conn.execute("insert into migrations values (%s) on conflict do nothing", (file.name,)).rowcount:
                conn.execute(file.read_text())
    stop = threading.Event()
    threading.Thread(target=news_worker, args=(stop,), daemon=True).start()
    yield
    stop.set()


app = FastAPI(title="Codex Monitor", version="0.1.0", lifespan=lifespan,
              docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(GZipMiddleware, minimum_size=2048, compresslevel=4)
attempts = defaultdict(deque)


@app.middleware("http")
async def protect(req: Request, call_next):
    ip = ip_address(req.client.host)
    if ip not in LAN and not ip.is_loopback and str(ip) != os.getenv("GATEWAY"):
        logging.warning("Abgewiesene Adresse %s", ip)
        return Response(status_code=403)
    if req.method == 'POST':
        if req.headers.get('x-monitor') != '1':
            return Response(status_code=403)
        if int(req.headers.get('content-length', '9999999')) > 4000000:
            return Response(status_code=413)
        if req.url.path == '/api/network' and int(req.headers.get('content-length','0')) > 4096:
            return Response(status_code=413)
        if req.url.path.startswith('/api/passkeys/') and int(req.headers.get('content-length', '0')) > 131072:
            return Response(status_code=413)
        if req.url.path in ('/api/login', '/api/pair', '/api/network') or req.url.path.startswith('/api/passkeys/'):
            hits = attempts[ip, req.url.path]
            while hits and hits[0] < now() - 60:
                hits.popleft()
            if len(hits) >= 12:
                return Response(status_code=429)
            hits.append(now())
    res = await call_next(req)
    res.headers.update({'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
                        'Referrer-Policy': 'no-referrer', 'X-Frame-Options': 'DENY',
                        'Content-Security-Policy': "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"})
    return res


@app.get('/health')
def health(req: Request):
    with db() as conn:
        conn.execute('select 1')
    return {'ok': True, 'peer': req.client.host}


def auth(req: Request):
    key = digest(req.cookies.get('__Host-monitor', ''))
    with db() as conn:
        if not conn.execute('select 1 from sessions where digest=%s and expires>%s', (key, now())).fetchone():
            raise HTTPException(401)
    return key


private = [Depends(auth)]


@app.get('/api/openapi.json', dependencies=private)
def docs():
    return app.openapi()


def password_ok(password):
    return secrets.compare_digest(digest(password), digest(PASSWORD))


def issue_session(conn, response, passkey_id=None):
    token = secrets.token_urlsafe(32)
    current = now()
    conn.execute('delete from sessions where expires<=%s', (current,))
    conn.execute('insert into sessions(digest,expires,passkey_id,password_until) values (%s,%s,%s,%s)',
                 (digest(token), current+86400, passkey_id, current+300 if passkey_id is None else None))
    response.set_cookie('__Host-monitor', token, httponly=True, secure=True, samesite='strict', max_age=86400)
    return {'ok': True}


passkeys.install(app, db, auth, issue_session, password_ok, read)
network_api.install(app, auth, password_ok, passkeys.HOST)


@app.post('/api/login')
def login(body: schema.Login, response: Response):
    if not password_ok(body.password):
        raise HTTPException(401)
    with db() as conn:
        return issue_session(conn, response)


@app.post('/api/logout')
def logout(response: Response, key=Depends(auth)):
    with db() as conn:
        conn.execute('delete from sessions where digest=%s', (key,))
    response.delete_cookie('__Host-monitor', secure=True)
    return {'ok': True}


def local_monitor(conn, *, lock=False):
    query = "select value from kv where key='local_monitor'"
    row = conn.execute(query + (' for update' if lock else '')).fetchone()
    return row['value'] if row else None


def require_pairing_mode(conn, table='pairing'):
    # Serialize pairing and revocation with the administrative host conversion.
    conn.execute('lock table devices in share row exclusive mode' if table == 'devices'
                 else 'lock table pairing in share row exclusive mode')
    if local_monitor(conn):
        raise HTTPException(409, 'Nur lokale Quellen sind aktiviert.')


def hermes_profiles(conn, local):
    row = conn.execute("select payload from agent_reports where device=%s and source='hermes'",
                       (local['device_id'],)).fetchone()
    return row['payload'] if row else []


@app.post('/api/agents/local')
def discovery(req: Request, body: schema.Discovery):
    header = req.headers.get('authorization', '')
    if not header.startswith('Bearer '):
        raise HTTPException(401)
    with db() as conn:
        device = conn.execute('select id from devices where digest=%s and not revoked for share',
                              (digest(header[7:]),)).fetchone()
        if not device:
            raise HTTPException(401)
        local = local_monitor(conn, lock=True)
        if not local or device['id'] != local['device_id']:
            raise HTTPException(403)
        available = body.available.model_dump()
        stamp = now()
        if local['available'] != available or stamp - local.get('observed', 0) >= 30:
            local.update(available=available, observed=stamp)
            put(conn, 'local_monitor', local)
        return {'enabled': local['enabled']}


@app.post('/api/integrations', dependencies=private)
def configure_integration(body: schema.Integration):
    with db() as conn:
        local = local_monitor(conn, lock=True)
        if not local:
            raise HTTPException(409)
        if body.source:
            local['enabled'][body.source] = body.enabled
        else:
            if body.codex_provider:
                provider, key = body.codex_provider, 'codex_excluded'
                known = local.get('codex_providers', [])
            else:
                provider, key = body.provider, 'excluded'
                known = agents.providers(hermes_profiles(conn, local))
            if provider not in known:
                raise HTTPException(422)
            excluded = set(local.get(key, []))
            if body.enabled:
                excluded.discard(provider)
            else:
                excluded.add(provider)
            local[key] = sorted(excluded)
        put(conn, 'local_monitor', local)
    return {'ok': True}


@app.post('/api/code', dependencies=private)
def code():
    value = str(secrets.randbelow(90000000)+10000000)
    expires = now()+600
    with db() as conn:
        require_pairing_mode(conn)
        conn.execute('delete from pairing')
        conn.execute('insert into pairing values (%s,%s)', (digest(value), expires))
    return {'code': value, 'expires': expires}


@app.post('/api/pair')
def pair(body: schema.Pair):
    token, uid = secrets.token_urlsafe(32), secrets.token_hex(12)
    with db() as conn:
        require_pairing_mode(conn)
        if not conn.execute('delete from pairing where digest=%s and expires>%s', (digest(body.code), now())).rowcount:
            raise HTTPException(401)
        conn.execute('insert into devices(id,name,digest) values (%s,%s,%s)', (uid, body.name, digest(token)))
    return {'token': token, 'device_id': uid}


@app.post('/api/revoke', dependencies=private)
def revoke(body: schema.Device):
    with db() as conn:
        require_pairing_mode(conn, 'devices')
        conn.execute("update devices set revoked=true where id=%s", (body.id,))
    return {'ok': True}


@app.post('/api/sync')
def sync(req: Request, body: schema.Batch):
    header = req.headers.get('authorization', '')
    if not header.startswith('Bearer '):
        raise HTTPException(401)
    with db() as conn:
        device = conn.execute('update devices set last=%s,quality=%s where digest=%s and not revoked returning id',
                              (now(), Jsonb(body.quality), digest(header[7:]))).fetchone()
        if not device:
            raise HTTPException(401)
        with conn.cursor() as cur:
            cur.executemany('insert into events values (%s,%s,%s,%s) on conflict do nothing',
                            [(e.id, device['id'], e.ts, Jsonb(e.model_dump())) for e in body.events])
            cur.executemany('insert into limits values (%s,%s,%s) on conflict do nothing',
                            [(digest(f"{w.key}:{w.ts}"), w.ts, Jsonb(w.model_dump())) for w in body.limits])
    return {'ok': True}


# The packaged server runs a single worker. Keep just the last snapshot per
# device in RAM. A restart clears the feed and never replays running sessions.
activity_lock = threading.Lock()
activity = {}


@app.post('/api/activity')
def record_activity(req: Request, body: schema.ActivityReport):
    header = req.headers.get('authorization', '')
    if not header.startswith('Bearer '):
        raise HTTPException(401)
    with db() as conn:
        device = conn.execute('select id from devices where digest=%s and not revoked for share',
                              (digest(header[7:]),)).fetchone()
        if not device:
            raise HTTPException(401)
        stamp = now()
        if abs(stamp - body.observed // 1000) > 30:
            raise HTTPException(422, 'Bitte Gerätezeit prüfen.')
        with activity_lock:
            previous = activity.get(device['id'])
            if not previous or previous.observed < body.observed:
                activity[device['id']] = body
    return {'ok': True}


@app.get('/api/activity', dependencies=private)
def current_activity(actions: bool = False):
    with db() as conn:
        allowed = {r['id'] for r in conn.execute('select id from devices where not revoked')}
        overrides = read(conn, 'settings')['projects']
        local = local_monitor(conn)
        blocked = set()
        if local:
            allowed &= {local['device_id']}
            if local.get('excluded') and local['enabled']['hermes']:
                blocked = agents.excluded_sessions(hermes_profiles(conn, local), set(local['excluded']))
    stamp = now()
    with activity_lock:
        snapshots = list(activity.items())
    reports = []
    for device, report in snapshots:
        observed = report.observed // 1000
        if device not in allowed or stamp - observed > 1800:
            continue
        rows = []
        for item in report.rows:
            if stamp - item.ts > 1800:
                continue
            if local and not local['enabled'][item.source]:
                continue
            if local and item.source == 'codex' and item.provider in local.get('codex_excluded', []):
                continue
            if item.source == 'hermes' and item.session in blocked:
                continue
            row = item.model_dump(exclude={'actions'})
            if actions:
                row['actions'] = [a.model_dump() for a in item.actions if stamp - a.ts <= 1800]
            if item.path_id:
                key = digest(device + ':' + item.path_id)
                if overrides.get(key, overrides.get(item.path_id, {})).get('hidden'):
                    continue
                row['path_id'] = key
            rows.append(row)
        reports.append(dict(device_id=device, observed=observed, rows=rows))
    return dict(now=stamp, reports=reports)


@app.post('/api/agents/sync')
def sync_agents(req: Request, body: schema.AgentReport):
    header = req.headers.get('authorization', '')
    if not header.startswith('Bearer '):
        raise HTTPException(401)
    stamp = now()
    if body.observed > (stamp+300)*1000:
        raise HTTPException(422, 'Bitte Gerätezeit prüfen.')
    source = 'codex' if body.codex is not None else 'hermes'
    with db() as conn:
        device = conn.execute('select id from devices where digest=%s and not revoked for share',
                              (digest(header[7:]),)).fetchone()
        if not device:
            raise HTTPException(401)
        local = local_monitor(conn, lock=True)
        if local and not local['enabled'][source]:
            return {'ok': True}
        updated = conn.execute("""insert into agent_reports(device,source,observed,received,payload)
                        values (%s,%s,%s,%s,%s)
                        on conflict(device,source) do update set
                          observed=excluded.observed, received=excluded.received,
                          payload=case when agent_reports.payload=excluded.payload then agent_reports.payload
                                       else excluded.payload end
                        where agent_reports.observed < excluded.observed""",
                     (device['id'], source, body.observed, stamp, Jsonb(body.model_dump()[source])))
        if local and updated.rowcount and body.providers is not None:
            local['codex_providers'] = sorted(set(body.providers))
            put(conn, 'local_monitor', local)
    return {'ok': True}


@app.post('/api/settings', dependencies=private)
def settings(body: schema.Settings):
    patch = body.model_dump(mode='json', exclude_none=True)
    with db() as conn:
        conn.execute("update kv set value=value || %s where key='settings'", (Jsonb(patch),))
    return {'ok': True}


@app.post('/api/backup', dependencies=private)
def backup():
    with db() as conn:
        requested = max(now(), read(conn, 'saved')+1)
        put(conn, 'backup', requested)
    for _ in range(24):
        time.sleep(1)
        with db() as conn:
            if read(conn, 'saved') >= requested:
                return {'ok': True}
    raise HTTPException(504, 'Keine Bestätigung vom Sicherungsdienst')


def project_sources(rows, devices, overrides):
    """Apply device-local assignments without changing the collector event identity."""
    names = Counter(d['name'] for d in devices)
    for d in devices:
        if names[d['name']] > 1:
            d['name'] += ' · ' + d['id'][:6]
    labels = {d['id']: d['name'] for d in devices}
    events, projects = [], {}
    owners = defaultdict(set)
    explicit = set()
    for row in rows:
        event, device = row['payload'], row['device']
        original = event['path_id']
        key = digest(device + ':' + original)
        if key not in projects:
            # Settings from versions before per-device assignments still apply.
            override = overrides.get(key, overrides.get(original, {}))
            if override.get('name'):
                explicit.add(key)
            projects[key] = dict(path_id=key, device_id=device, device=labels[device],
                                 original=event['project'], name=override.get('name') or event['project'],
                                 group=override.get('group', ''), hidden=override.get('hidden', False),
                                 assignment=override)
        project = projects[key]
        if not project['hidden']:
            owners[project['name']].add(device)
            event.update(path_id=key, device_id=device, device=labels[device])
            events.append(event)
    for key, project in projects.items():
        name = project['name']
        if key not in explicit and len(owners[name]) > 1:
            name += ' · ' + project['device']
        project['display'] = name
    for event in events:
        event['project'] = projects[event['path_id']]['display']
    return events, list(projects.values())


def ca_fingerprint():
    path = Path('/tls/ca.crt')
    if not path.is_file():
        return None
    der = ssl.PEM_cert_to_DER_cert(path.read_text())
    return sha256(der).digest().hex(':').upper()


@app.get('/api/data', dependencies=private,
         description='Globale Reset-Daten unter codex_reset von [codex-reset.com](https://codex-reset.com/).')
def data(start: date | None = None, end: date | None = None):
    end = end or datetime.now(ZONE).date()
    if start and (start > end or start.year < 1970) or end.year > 2100:
        raise HTTPException(422)
    before = start - timedelta(days=(end-start).days+1) if start else None
    with db() as conn:
        settings = read(conn, 'settings')
        news = read(conn, 'news')
        saved = read(conn, 'saved')
        local = local_monitor(conn)
        host = local['device_id'] if local else None
        devices = conn.execute('select id,name,last,quality,revoked from devices where (%s::text is null or id=%s) order by name',
                               (host, host)).fetchall()
        limits = [r['payload'] for r in conn.execute('select payload from limits order by ts')]
        snapshots = conn.execute('''select a.* from agent_reports a join devices d on a.device=d.id
                                    where not d.revoked order by a.device,a.source''').fetchall()
        events, projects = project_sources(
            conn.execute('select payload,device from events where (%s::text is null or device=%s) order by ts',
                         (host, host)), devices, settings['projects'])
    if local:
        local, snapshots = agents.local_reports(snapshots, local)
    agent_data = agents.reports(snapshots, events)
    measured = {e['chat'] for e in events if e['total'] is not None}
    unmeasured = []
    for e in events:
        if e['total'] is None and e['chat'] not in measured:
            day = analytics.local_day(e['ts'])
            if day <= end and (not start or day >= start):
                e.update(previous=False, eur=None, usd=None)
                unmeasured.append(e)
    events = [e for e in events if e['total'] is not None]
    current = now()
    items = analytics.news_view(news.get('items', []), current)
    settings['read'] = analytics.news_read_ids(items, settings['read'])
    by_device = defaultdict(list)
    for event in events:
        by_device[event['device_id']].append(event)
    result = analytics.analyze(events, limits, settings, devices, items, current)
    history = analytics.model_history(events, current)
    for device in devices:
        records = by_device[device['id']]
        models = history if len(devices) == 1 else analytics.model_history(records, current)
        device['stats'], _ = analytics.usage_totals(records, current)
        device['stats'].update(model_history=models, projects=len({r['project'] for r in records}),
                               chats=len({r['chat'] for r in records if r['kind']=='chat'}),
                               last_activity=records[-1]['ts'] if records else None)
    feed = reset_feed.snapshot(news.get('codex_reset', {}), current)
    items = sorted(items + reset_feed.notices(feed, current), key=lambda item: -item['ts'])
    global_alert = reset_feed.alert(feed, current)
    if global_alert and 'global_reset' not in settings['disabled']:
        result['alerts'].append(global_alert)
        result['alerts'].sort(key=lambda item: -item['ts'])
    result['stats'].update(model_history=history, news_ts=news.get('ts'),
                           news_failed=news.get('failed', []), saved=saved)
    if news.get('failed') and 'source' not in settings['disabled']:
        result['alerts'].insert(0, dict(id='feeds'+str(news['attempt']), type='source', ts=news['attempt'],
                                        text='Abruf fehlgeschlagen · '+', '.join(news['failed'])))
    selected = []
    for e in events:
        day = analytics.local_day(e['ts'])
        if day <= end and (not before or day >= before):
            e['previous'] = bool(start and day < start)
            selected.append(e)
    collector_ip = os.getenv('COLLECTOR_IP')
    collector_origin = f'https://{collector_ip}:{network_api.current_port()}' if collector_ip else None
    return JSONResponse(dict(result, local=local, api_reference=analytics.REFERENCE, agents=agent_data, devices=devices, projects=projects, settings=settings, ca_sha256=ca_fingerprint(),
                             collector_origin=collector_origin,
                             events=selected, unmeasured=unmeasured, limits=limits, news=items, codex_reset=feed))


@app.get('/ca.crt')
def ca():
    return FileResponse('/tls/ca.crt', media_type='application/x-x509-ca-cert', filename='ca.crt')


@app.get('/collector.zip')
def collector():
    return FileResponse('collector.zip', filename='collector.zip')


app.mount('/', StaticFiles(directory='static', html=True))
