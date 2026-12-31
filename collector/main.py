#!/usr/bin/env python3
"""Codex Monitor · lokaler Collector, Python 3.9+."""
import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import datetime
import getpass
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import plistlib
import re
import shutil
import sqlite3
import ssl
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

FIELDS = dict(input='input_tokens', cached='cached_input_tokens', write='cache_write_input_tokens',
              output='output_tokens', reasoning='reasoning_output_tokens', total='total_tokens')
SECRET = re.compile(r'(?i)sk-|gh[pousr]_|bearer |token=|password=|secret=|-----BEGIN|[A-Za-z0-9_]{36,}')


def digest(*values):
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def label(value):
    if isinstance(value, str) and re.fullmatch(r'[\w .+()&-]{1,80}', value) and not SECRET.search(value):
        return value.strip() or None
    return None


def number(value):
    if isinstance(value, str) and re.fullmatch(r'\d{1,15}(\.\d+)?', value):
        value = float(value)
    if type(value) in (float, int) and 0 <= value < 2**53 and math.isfinite(value):
        return value


def integer(value):
    if type(value) is int and 0 <= value < 2**53:
        return value


def project(cwd):
    path = Path(cwd)
    # Worktree pointers are local, their repository path never leaves this process.
    git = path / '.git'
    if path.is_absolute() and not git.is_symlink() and git.is_file():
        try:
            with git.open() as stream:
                pointer = stream.readline(4096).strip()
            if pointer.startswith('gitdir: '):
                target = Path(pointer[8:])
                if target.parent.name == 'worktrees' and target.parent.parent.name == '.git':
                    path = target.parent.parent.parent
        except (OSError, UnicodeError):
            pass
    if re.search(r'[/\\]Codex[/\\]\d{4}-\d\d-\d\d[/\\]', cwd) or path == Path.home():
        return 'Ohne Projekt'
    return label(re.split(r'[/\\]', str(path))[-1]) or 'Unbekannt'


def metadata(meta, titles):
    sid = meta['id']
    if not isinstance(sid, str) or not sid:
        raise ValueError()
    src = meta.get('source')
    agent = src.get('subagent') if isinstance(src, dict) else None
    details = agent if isinstance(agent, dict) else {}
    parent = meta.get('parent_thread_id') or (details.get('thread_spawn') or {}).get('parent_thread_id') or meta.get('forked_from_id')
    role = meta.get('thread_source')
    if role == 'guardian_review' or details.get('other') == 'guardian':
        kind = 'guardian'
    elif role == 'subagent' or agent is not None:
        kind = 'agent'
    elif role == 'user' or (not role and src in ('vscode', 'cli', 'exec', 'appServer', None)):
        kind = 'chat'
    else:
        kind = 'system'
    cwd = meta.get('cwd') or ''
    return dict(chat=digest(sid), parent=digest(parent) if parent else None, kind=kind,
                project=project(cwd), path_id=digest(cwd), title=titles.get(sid) if kind == 'chat' else None)


def windows(snapshot, ts, key='codex'):
    name = label(snapshot.get('limit_id') or snapshot.get('limitId') or key)
    if not name:
        return
    plan = label(snapshot.get('plan_type') or snapshot.get('planType'))
    balance = number((snapshot.get('credits') or {}).get('balance'))
    resets = snapshot.get('rate_limit_reset_credits') or snapshot.get('rateLimitResetCredits') or {}
    extra = integer(resets.get('availableCount', resets.get('available_count')))
    if balance is not None and balance > 1e10:
        balance = None
    for side in ('primary', 'secondary'):
        item = snapshot.get(side) or {}
        used = number(item.get('used_percent', item.get('usedPercent')))
        minutes = integer(item.get('window_minutes', item.get('windowDurationMins')))
        reset = integer(item.get('resets_at', item.get('resetsAt')))
        if reset is not None and reset >= 4102444800:
            reset = None
        if minutes and used is not None and used <= 100:
            yield dict(ts=ts, key=f'{name}/{minutes}', used=used, minutes=minutes,
                       reset=reset, credits=balance, plan=plan, extra=extra)


def usage(data):
    parsed = {k: integer(data.get(v)) for k, v in FIELDS.items()}
    if any(data.get(v) is not None and parsed[k] is None for k, v in FIELDS.items()):
        raise ValueError()
    if parsed['input'] is not None and (parsed['cached'] or 0) > parsed['input']:
        raise ValueError()
    if parsed['output'] is not None and (parsed['reasoning'] or 0) > parsed['output']:
        raise ValueError()
    if parsed['input'] is not None and parsed['output'] is not None:
        implied = parsed['input'] + parsed['output']
        if parsed['total'] is None:
            parsed['total'] = implied
        if implied != parsed['total'] or implied >= 2**53:
            raise ValueError()
    return parsed


@contextmanager
def lines(path):
    if path.suffix != '.zst':
        with path.open('rb') as file:
            yield file
        return
    try:
        from compression import zstd
    except ImportError:
        binary = shutil.which('zstd') or next((p for p in ('/opt/homebrew/bin/zstd', '/usr/local/bin/zstd') if Path(p).is_file()), None)
        if not binary:
            raise FileNotFoundError('zstd')
        with subprocess.Popen([binary, '-qdc', '--', str(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
            try:
                yield proc.stdout
            finally:
                proc.stdout.close()
            if proc.wait():
                raise OSError()
    else:
        try:
            with zstd.open(path, 'rb') as file:
                yield file
        except zstd.ZstdError as exc:
            raise OSError() from exc


def parse(path, titles, include_empty=False):
    observed = None
    counts = Counter(Dateien=1)
    events, limits = {}, {}
    current = previous = task = effort = model = None
    pending = None
    born = None
    with lines(path) as file:
        for index, raw in enumerate(file, 1):
            # Skip potentially very large response items without decoding their contents.
            if re.search(rb'"type"\s*:\s*"(response_item|world_state)"', raw[:120]):
                continue
            try:
                row = json.loads(raw)
                t, p = row['type'], row['payload']
                if t == 'session_meta' and current is None:
                    current = metadata(p, titles)
                    first = datetime.fromisoformat(row['timestamp'].replace('Z', '+00:00'))
                    if first.tzinfo and 0 <= first.timestamp() < 4102444800:
                        observed = int(first.timestamp())
                    if current['parent'] and p.get('timestamp'):
                        born = datetime.fromisoformat(p['timestamp'].replace('Z', '+00:00')).timestamp()
                    continue
                if t == 'turn_context':
                    task, effort, model = p.get('turn_id'), label(p.get('effort')), label(p.get('model'))
                    continue
                if t == 'event_msg' and p.get('type') == 'task_started':
                    task = p.get('turn_id')
                    continue
                if t != 'token_usage_record' and not (t == 'event_msg' and p.get('type') == 'token_count'):
                    continue
                stamp = datetime.fromisoformat(row['timestamp'].replace('Z', '+00:00'))
                if not stamp.tzinfo:
                    raise ValueError()
                ts = int(stamp.timestamp())
                if not 0 <= ts < 4102444800:
                    raise ValueError()
                for limit in windows(p.get('rate_limits') or {}, ts):
                    limits[(limit['key'], ts)] = limit
                if not current:
                    raise ValueError()
                turn, chosen = task, model
                if t == 'token_usage_record':
                    if p.get('thread_id') and digest(p['thread_id']) != current['chat']:
                        counts['Geerbt'] += 1
                        continue
                    data = usage(p['usage'])
                    total = usage(p.get('thread_token_usage') or {})
                    pending = (data['total'], total['total'])
                    turn, chosen = p.get('turn_id') or task, label(p.get('model')) or model
                    eid = digest('response', p['response_id']) if p.get('response_id') else digest(current['chat'], total['total'] or row['timestamp'], data)
                else:
                    info = p.get('info') or {}
                    total = usage(info.get('total_token_usage') or {})
                    now = total['total']
                    old = previous['total'] if previous else 0
                    if now is None:
                        counts['Ohne Summe'] += 1
                        continue
                    # Newer logs emit both formats. Counters can diverge after
                    # compaction, so pair the next notification with the record.
                    raw_last = info.get('last_token_usage') or {}
                    paired = pending is not None and (pending[1] == now or not raw_last or pending[0] == raw_last.get('total_tokens'))
                    pending = None
                    if now <= old:
                        counts['Wiederholungen' if now == old else 'Rücksprünge'] += 1
                        continue
                    prior, previous = previous, total
                    if paired:
                        continue
                    if (born and stamp.timestamp() < born) or (not prior and current['parent'] and raw_last.get('total_tokens') != now):
                        counts['Geerbt'] += 1
                        continue
                    last = usage(raw_last)
                    if last['total'] == now - old:
                        data = last
                    elif prior:
                        data = {k: v - prior[k] if v is not None and prior[k] is not None and v >= prior[k] else None for k, v in total.items()}
                        data = usage({FIELDS[k]: v for k, v in data.items()})
                        counts['Differenzen'] += 1
                    else:
                        data = total
                        counts['Erststände'] += 1
                    eid = digest(current['chat'], now, data)
                if data['total'] is None:
                    counts['Ohne Summe'] += 1
                    continue
                if not data['total']:
                    continue
                events[eid] = dict(current, **data, ts=ts, id=eid, model=chosen or 'Unbekannt',
                                   task=digest(turn) if turn else None, effort=effort)
            except (TypeError, ValueError, KeyError, AttributeError, OverflowError, RecursionError):
                counts['Fehler'] += 1
                if counts['Fehler'] <= 3:
                    print(f'Datensatz übersprungen · {digest(path.name)[:10]} · Zeile {index}', file=sys.stderr)
    if include_empty and current and not events and observed is not None:
        # A session header is useful to the chat list, never a zero usage sample.
        key = digest('session', current['chat'])
        events[key] = dict(current, **dict.fromkeys(FIELDS), ts=observed, id=key,
                           model=model or 'Unbekannt', effort=effort, task=None)
        counts['Ohne Verbrauchsmessung'] += 1
    return list(events.values()), list(limits.values()), counts


def live_windows(result, now):
    buckets = result.get('rateLimitsByLimitId') or {'codex': result['rateLimits']}
    records = []
    for key, item in buckets.items():
        entry = dict(item)
        entry.setdefault('rateLimitResetCredits', result.get('rateLimitResetCredits'))
        records.extend(windows(entry, now, key))
    return records


def live_limits():
    """Only initialize and read rate limits. No turns, no account mutations."""
    with subprocess.Popen(['codex', 'app-server'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True) as proc:
        timer = threading.Timer(25, proc.kill)
        timer.start()
        try:
            def send(payload):
                proc.stdin.write(json.dumps(payload) + '\n')
                proc.stdin.flush()

            def response(i):
                for line in proc.stdout:
                    reply = json.loads(line)
                    if reply.get('id') == i and 'method' not in reply:
                        return reply['result']
                raise OSError('app-server')

            send(dict(id=1, method='initialize', params=dict(clientInfo=dict(name='codex_monitor', version='0.1.0'))))
            response(1)
            send(dict(method='initialized'))
            send(dict(id=2, method='account/rateLimits/read'))
            result = response(2)
            return live_windows(result, int(time.time()))
        finally:
            timer.cancel()
            proc.kill()


def load_titles(path):
    titles = {}
    if path.exists():
        with path.open('rb') as index:
            for line in index:
                try:
                    row = json.loads(line)
                    title = row['thread_name'].strip()
                    if title and title.isprintable() and len(title) <= 120 and not SECRET.search(title):
                        titles[row['id']] = title
                except (KeyError, ValueError, AttributeError, TypeError):
                    continue
    return titles


def enqueue(db, kind, records):
    db.executemany('INSERT OR IGNORE INTO queue VALUES(?,?,?)', (
        (row.get('id') or digest(row), kind, json.dumps(row)) for row in records
    ))


def scan(db, root, share_titles=False, live=False):
    db.executescript('''
    CREATE TABLE IF NOT EXISTS files(id TEXT PRIMARY KEY,stamp TEXT,counts TEXT);
    CREATE TABLE IF NOT EXISTS queue(id TEXT PRIMARY KEY,kind TEXT,payload TEXT);
    CREATE INDEX IF NOT EXISTS pending ON queue(kind) WHERE payload IS NOT NULL;
    ''')
    counters = Counter()
    titles = load_titles(root / 'session_index.jsonl') if share_titles else {}
    if not share_titles:
        with db:
            db.execute("UPDATE queue SET payload=json_set(payload,'$.title',NULL) WHERE kind='events' AND payload IS NOT NULL AND json_extract(payload,'$.title') IS NOT NULL")
    for folder in ('sessions', 'archived_sessions'):
        directory = root / folder
        if directory.is_symlink() or not directory.is_dir():
            if folder == 'sessions':
                counters['Quelle fehlt'] += 1
            continue
        for path in sorted(directory.rglob('*.jsonl*')):
            if not path.name.endswith(('.jsonl', '.jsonl.zst')) or path.is_symlink() or not path.is_file():
                continue
            try:
                stat = path.stat()
                key = digest(str(path))
                stamp = digest(2, stat.st_size, stat.st_mtime_ns, stat.st_ino)
                old = db.execute('SELECT stamp,counts FROM files WHERE id=?', (key,)).fetchone()
                if old and old[0] == stamp:
                    counters.update(json.loads(old[1]))
                    continue
                events, limits, counts = parse(path, titles, include_empty=True)
                with db:
                    enqueue(db, 'events', events)
                    enqueue(db, 'limits', limits)
                    db.execute('INSERT OR REPLACE INTO files VALUES(?,?,?)', (key, stamp, json.dumps(counts)))
                counters.update(counts)
            except OSError as exc:
                counters['zstd fehlt' if str(exc) == 'zstd' else 'Lesefehler'] += 1
    if live:
        try:
            records = live_limits()
            if not records:
                raise ValueError()
            with db:
                enqueue(db, 'limits', records)
            counters['Live'] = records[0]['ts']
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            counters['Live-Fehler'] += 1
    return counters


def post(cfg, endpoint, payload):
    url = urlsplit(cfg['url'])
    if url.scheme != 'https' or not url.hostname or url.username or url.path.rstrip('/') or url.query or url.fragment:
        raise ValueError('Nur HTTPS-Basisadresse erlaubt')
    ctx = ssl.create_default_context(cafile=cfg.get('ca'))
    conn = http.client.HTTPSConnection(url.hostname, url.port, timeout=40, context=ctx)
    try:
        headers = {'Content-Type': 'application/json', 'X-Monitor': '1'}
        if cfg.get('token'):
            headers['Authorization'] = 'Bearer ' + cfg['token']
        conn.request('POST', '/api/' + endpoint, json.dumps(payload).encode(), headers)
        res = conn.getresponse()
        if res.status != 200:
            raise OSError(f'HTTP {res.status}')
        return json.loads(res.read(65536))
    finally:
        conn.close()


def flush(db, cfg, counts):
    total = Counter()
    while True:
        batch = {'quality': counts}
        ids = []
        for kind in ('events', 'limits'):
            rows = db.execute('SELECT id,payload FROM queue WHERE kind=? AND payload IS NOT NULL ORDER BY rowid LIMIT 1000', (kind,)).fetchall()
            batch[kind] = [json.loads(body) for _, body in rows]
            ids.extend((key,) for key, _ in rows)
            total[kind] += len(rows)
        if post(cfg, 'sync', batch).get('ok') is not True:
            raise OSError('Keine Bestätigung')
        with db:
            db.executemany('UPDATE queue SET payload=NULL WHERE id=?', ids)
        if max(len(batch['limits']), len(batch['events'])) < 1000:
            return dict(total)


def agent_spec(state, script, titles=False, live=False):
    command = [sys.executable, '-I', '-B', str(script), '--state', str(state), 'sync']
    if titles:
        command.append('--titles')
    if live:
        command.append('--live')
    environment = {'PATH': os.environ['PATH']}
    if 'CODEX_HOME' in os.environ:
        environment['CODEX_HOME'] = os.environ['CODEX_HOME']
    return dict(Label='local.codex-monitor.collector', ProgramArguments=command,
                StartInterval=300 if live else 90, RunAtLoad=True, ProcessType='Background',
                EnvironmentVariables=environment, StandardErrorPath=str(state / 'collector.log'))


def launchagent(state, args):
    if sys.platform != 'darwin':
        raise ValueError('Nur macOS')
    spec = agent_spec(state, Path(__file__).resolve(), args.titles, args.live)
    folder = Path.home() / 'Library/LaunchAgents'
    folder.mkdir(exist_ok=True, parents=True)
    file = folder / (spec['Label'] + '.plist')
    with file.open('xb') as out:
        plistlib.dump(spec, out)
    print(f'launchctl bootstrap gui/{os.getuid()} "{file}"')


_HERMES_HOSTS = frozenset({
    'integrate.api.nvidia.com', 'api.openai.com', 'api.anthropic.com', 'openrouter.ai',
    'generativelanguage.googleapis.com', 'api.groq.com', 'api.deepseek.com', 'api.mistral.ai',
    'api.x.ai', 'api.together.xyz', 'api.fireworks.ai', 'api.cerebras.ai', 'api.moonshot.ai',
    'api.z.ai', 'api.minimax.io', 'api.perplexity.ai', 'api.nousresearch.com',
})


def codex_mcp_snapshot(root: Path, db: sqlite3.Connection) -> list[dict]:
    """Read direct MCP invocations only. The caller owns the local cache, never Codex."""
    if root.is_symlink() or not root.is_dir():
        return []

    def record(thread, call, server, tool, ts, status=None):
        if not (isinstance(thread, str) and thread and isinstance(call, str) and call
                and type(ts) is int and 0 <= ts < 4102444800):
            return None
        return dict(id=digest('mcp', call)[:24], session=digest(thread)[:24],
                    server=_hermes_label(server), tool=_hermes_label(tool), ts=ts,
                    status=status if status in ('completed', 'failed') else 'unknown')

    def rollout(path):
        found = []
        thread = born = cutoff = None
        with lines(path) as stream:
            for raw in stream:
                # Ignore tool outputs, transcripts, indirect dispatch code and attribution lists.
                if b'session_meta' not in raw[:160] and not (
                        b'response_item' in raw[:160] and b'function_call"' in raw[:260]
                        and b'mcp__' in raw):
                    continue
                try:
                    row = json.loads(raw)
                    p = row['payload']
                    if row['type'] == 'session_meta' and thread is None:
                        thread = p.get('id')
                        cutoff = integer(p.get('subagent_history_start_ordinal'))
                        if p.get('timestamp'):
                            born = datetime.fromisoformat(p['timestamp'].replace('Z', '+00:00'))
                        continue
                    if row['type'] != 'response_item' or p.get('type') != 'function_call':
                        continue
                    if cutoff and row.get('ordinal', cutoff) < cutoff:
                        continue
                    stamp = datetime.fromisoformat(row['timestamp'].replace('Z', '+00:00'))
                    if not stamp.tzinfo or (born and stamp < born):
                        continue
                    namespace, name = p.get('namespace') or '', p.get('name') or ''
                    if namespace.startswith('mcp__'):
                        server, tool = namespace[5:], name
                    elif not namespace and name.startswith('mcp__'):
                        server, _, tool = name[5:].partition('__')
                    else:
                        continue
                    # "completed" on a function_call describes the model's call emission only.
                    item = record(thread, p.get('call_id'), server, tool, int(stamp.timestamp()))
                    if item:
                        found.append(item)
                except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
                    continue
        return found

    calls = {}
    db.execute('CREATE TABLE IF NOT EXISTS codex_mcp_files '
               '(id TEXT PRIMARY KEY, stamp TEXT NOT NULL, records TEXT NOT NULL)')
    for folder in ('sessions', 'archived_sessions'):
        base = root / folder
        if base.is_symlink() or not base.is_dir():
            continue
        for path in sorted(base.rglob('*.jsonl*')):
            if path.is_symlink() or not path.name.endswith(('.jsonl', '.jsonl.zst')) or not path.is_file():
                continue
            try:
                stat = path.stat()
                key = digest(str(path))
                stamp = digest(1, stat.st_size, stat.st_mtime_ns, stat.st_ino)
                old = db.execute('SELECT records FROM codex_mcp_files WHERE id=? AND stamp=?',
                                 (key, stamp)).fetchone()
                if old:
                    rows = json.loads(old[0])
                else:
                    rows = rollout(path)
                    with db:
                        db.execute('INSERT OR REPLACE INTO codex_mcp_files VALUES(?,?,?)',
                                   (key, stamp, json.dumps(rows)))
                for item in rows:
                    calls.setdefault(item['id'], item)
            except OSError:
                continue

    # Do not use immutable=1: uncheckpointed WAL entries are part of the current snapshot.
    history = root / 'thread_history_1.sqlite'
    if history.is_file() and not any(Path(str(history) + ext).is_symlink()
                                     for ext in ('', '-wal', '-shm', '-journal')):
        try:
            source = sqlite3.connect(history.absolute().as_uri() + '?mode=ro', uri=True, timeout=2)
            try:
                source.execute('PRAGMA query_only=ON')
                source.execute('PRAGMA trusted_schema=OFF')
                for thread, call, server, tool, status, ms in source.execute("""
                    SELECT thread_id, item_id, json_extract(item_json, '$.server'),
                           json_extract(item_json, '$.tool'), json_extract(item_json, '$.status'),
                           coalesce(started_at_ms, created_at_ms)
                    FROM thread_items WHERE item_type='mcpToolCall' AND json_valid(item_json)
                """):
                    if integer(ms) is None:
                        continue
                    item = record(thread, call, server, tool, ms // 1000, status)
                    if item:
                        calls[item['id']] = item
            finally:
                source.close()
        except sqlite3.OperationalError as exc:
            # Old formats can fall back to rollouts. Preserve the last snapshot on I/O failure.
            if not str(exc).startswith(('no such table:', 'no such column:', 'no such function:')):
                raise

    policies = {}
    config = root / 'config.toml'
    if not config.is_symlink() and config.is_file():
        try:
            import tomllib
            with config.open('rb') as stream:
                servers = tomllib.load(stream).get('mcp_servers')
            if isinstance(servers, dict):
                for name, cfg in servers.items():
                    if isinstance(cfg, dict):
                        policies[name] = (cfg.get('enabled'), cfg.get('disabled_tools'), cfg.get('enabled_tools'))
        except (ImportError, OSError, ValueError):
            pass
    for item in calls.values():
        server, tool = item['server'], item['tool']
        enabled, blocked, allowed = policies.get(server, (None, None, None))
        item['disabled'] = server != 'unknown' and (
            enabled is False or (tool != 'unknown' and (
                (isinstance(blocked, list) and tool in blocked) or
                (isinstance(allowed, list) and all(isinstance(t, str) for t in allowed) and tool not in allowed)
            )))
    return sorted(calls.values(), key=lambda item: (item['ts'], item['id']))


def _hermes_host(value):
    from ipaddress import ip_address
    if not value:
        return ''
    try:
        url = urlsplit(value)
        host = url.hostname
        if not host or url.scheme not in ('http', 'https'):
            return 'custom'
        if host in _HERMES_HOSTS:
            return host
        if host in ('localhost', 'host.docker.internal') or host.endswith(('.localhost', '.local')):
            return 'local'
        if ip_address(host).is_private:
            return 'local'
    except (ValueError, TypeError, AttributeError, UnicodeError):
        pass
    return 'custom'


def _hermes_label(value, *, model=False, fallback='unknown'):
    pattern = r'[A-Za-z0-9._+:/@-]{1,160}' if model else r'[A-Za-z0-9_.+-]{1,100}'
    if (isinstance(value, str) and re.fullmatch(pattern, value) and not SECRET.search(value)
            and '://' not in value and not value.startswith('/') and not re.search(r':[^/]*@', value)):
        return value
    return fallback


def _hermes_time(value):
    timestamp = number(value)
    if timestamp is not None and timestamp < 4102444800:
        return int(timestamp)


def _hermes_usage(db, profile):
    fields = ('calls', 'input', 'output', 'cached', 'write', 'reasoning')
    columns = {r[1] for r in db.execute('PRAGMA table_info(session_model_usage)')}
    task = 'u.task' if 'task' in columns else "''"
    records = []
    for row in db.execute(f"""
        SELECT u.session_id, s.source='subagent', u.billing_provider, u.model,
               u.billing_base_url, {task}, u.first_seen, u.last_seen,
               u.api_call_count, u.input_tokens, u.output_tokens,
               u.cache_read_tokens, u.cache_write_tokens, u.reasoning_tokens
          FROM session_model_usage u LEFT JOIN sessions s ON s.id=u.session_id
    """):
        sid, sub, provider, model, base, task_name, first, last, *values = row
        counts = {key: integer(value) if value is not None else 0 for key, value in zip(fields, values)}
        if not sid or None in counts.values():
            raise ValueError('Ungültige Hermes-Verbrauchsdaten')
        if any(counts.values()):
            records.append(dict(session=digest(profile, sid)[:24], sub=bool(sub),
                                provider=_hermes_label(provider), model=_hermes_label(model, model=True),
                                host=_hermes_host(base), task=_hermes_label(task_name) if task_name else '',
                                first=_hermes_time(first), last=_hermes_time(last), **counts))
    return records


def _hermes_tools(db, profile, config=None):
    columns = {r[1] for r in db.execute('PRAGMA table_info(messages)')}
    uid = 'm.tool_call_uid' if 'tool_call_uid' in columns else 'NULL'
    call_id = 'm.tool_call_id' if 'tool_call_id' in columns else 'NULL'
    groups = {}
    seen = set()
    for sid, sub, name, stamp, unique, original in db.execute(f"""
        SELECT m.session_id, s.source='subagent', m.tool_name, m.timestamp, {uid}, {call_id}
          FROM messages m LEFT JOIN sessions s ON s.id=m.session_id
         WHERE m.role='tool' AND m.tool_name GLOB 'mcp__?*__?*'
         ORDER BY m.timestamp IS NULL, m.timestamp
    """):
        if not sid:
            raise ValueError('Hermes-Werkzeug ohne Sitzung')
        server, _, tool = name[5:].partition('__')
        if not server or not tool:
            continue
        # Compressed history can retain both copies or omit the UID on older rows.
        ids = [(sid, i, v) for i, v in enumerate((unique, original)) if v]
        duplicate = any(k in seen for k in ids)
        seen.update(ids)
        if duplicate:
            continue
        session = digest(profile, sid)[:24]
        server, tool = _hermes_label(server), _hermes_label(tool)
        key = (session, bool(sub), server, tool)
        if key not in groups:
            groups[key] = dict(session=session, sub=bool(sub), server=server, tool=tool,
                               calls=0, first=None, last=None)
        group = groups[key]
        group['calls'] += 1
        ts = _hermes_time(stamp)
        if ts is not None:
            if group['first'] is None:
                group['first'] = ts
            group['last'] = ts
    rules = _hermes_tool_rules(config) if groups and config else {}
    for group in groups.values():
        group['disabled'] = _hermes_disabled(rules, group['server'], group['tool'])
    return list(groups.values())


def _hermes_tool_rules(path):
    """Keep only explicit enable flags and name filters, never connection settings."""
    try:
        import yaml
    except ImportError:
        return {}
    try:
        if path.is_symlink() or not path.is_file():
            return {}
        with path.open('rb') as stream:
            config = yaml.safe_load(stream)
    except (OSError, ValueError, RecursionError, OverflowError, yaml.YAMLError):
        # YAML diagnostics can contain source lines. Do not log them.
        return {}
    servers = config.get('mcp_servers') if isinstance(config, dict) else None
    if not isinstance(servers, dict):
        return {}
    rules = {}
    for name, entry in servers.items():
        if not isinstance(name, str):
            continue
        server = name.replace(' ', '_')
        if server in rules or not isinstance(entry, dict):
            # Two configured names can normalize to the same recorded server.
            rules[server] = None
            continue
        filters = entry.get('tools')
        rules[server] = (entry.get('enabled') is False,
                         filters.get('include') if isinstance(filters, dict) else None,
                         filters.get('exclude') if isinstance(filters, dict) else None)
    return rules


def _hermes_disabled(rules, server, tool):
    from fnmatch import fnmatchcase
    rule = rules.get(server)
    if not rule or 'unknown' in (server, tool):
        return False
    disabled, include, exclude = rule
    if disabled:
        return True
    patterns = include if include is not None else exclude
    if isinstance(patterns, str):
        patterns = [patterns]
    if not isinstance(patterns, list) or not all(isinstance(p, str) and p for p in patterns):
        return False
    match = any(fnmatchcase(tool, pattern) for pattern in patterns)
    return not match if include is not None else match


def hermes_snapshot(root: Path) -> list[dict]:
    """Read one consistent view per profile. Propagate errors before returning any data."""
    from contextlib import closing
    root = root.absolute()
    if any(p.is_symlink() for p in (*reversed(root.parents), root)):
        return []
    profiles = root / 'profiles'
    sources = [('default', root)]
    if not profiles.is_symlink() and profiles.is_dir():
        for folder in sorted(profiles.iterdir()):
            if folder.is_symlink() or not folder.is_dir():
                continue
            alias = 'profile-' + digest(folder.name)[:12]
            name = _hermes_label(folder.name, fallback=alias)
            sources.append((alias if name == 'default' else name, folder))
    results = []
    for profile, folder in sources:
        path = folder / 'state.db'
        if path.is_symlink() or not path.is_file():
            continue
        if any((folder / ('state.db' + suffix)).is_symlink() for suffix in ('-wal', '-shm', '-journal')):
            raise OSError('Unsichere Verknüpfung bei Hermes-Datenbank')
        # immutable=1 would miss uncheckpointed WAL entries.
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=3)) as db:
            db.execute('PRAGMA query_only=ON')
            db.execute('PRAGMA trusted_schema=OFF')
            db.execute('BEGIN')
            results.append(dict(name=profile, usage=_hermes_usage(db, profile),
                                tools=_hermes_tools(db, profile, folder / 'config.yaml')))
    return results


def sync_agents(db, cfg, root, hermes):
    """Source failures remain independent. A later successful snapshot replaces the old counters."""
    for source, folder, reader in (
            ('codex', root, lambda: codex_mcp_snapshot(root, db)),
            ('hermes', hermes, lambda: hermes_snapshot(hermes))):
        if folder.is_symlink() or not folder.is_dir():
            continue
        try:
            snapshot = {'observed': time.time_ns() // 1_000_000, source: reader()}
            if post(cfg, 'agents/sync', snapshot).get('ok') is not True:
                raise OSError()
        except (OSError, sqlite3.Error, http.client.HTTPException, ValueError, TypeError) as exc:
            # Never include paths, raw configuration or SQLite values in the log.
            print(f'Agenten · {source} · letzter Stand bleibt erhalten ({type(exc).__name__})', file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description='Codex Monitor · Collector')
    parser.add_argument('--state', type=Path, default=Path.home() / '.codex-monitor')
    commands = parser.add_subparsers(dest='command', required=True)
    pair = commands.add_parser('pair')
    pair.add_argument('--url', required=True)
    pair.add_argument('--name', required=True)
    pair.add_argument('--ca', type=Path)
    for task in ('sync', 'watch', 'launchagent'):
        command = commands.add_parser(task)
        if task != 'launchagent':
            command.add_argument('--agents', action='store_true', help='Hermes und MCP-Metadaten einschließen')
        command.add_argument('--titles', action='store_true', help='Chattitel aus dem Index freigeben')
        command.add_argument('--live', action='store_true', help='Codex-App-Server nach Limits fragen')
    args = parser.parse_args()
    state = args.state.expanduser().resolve()
    state.mkdir(parents=True, mode=0o700, exist_ok=True)
    config = state / 'device.json'
    if args.command == 'launchagent':
        launchagent(state, args)
        return
    if args.command == 'pair':
        if config.exists():
            raise ValueError('Gerät bereits gekoppelt. Für neue Kopplung anderes --state wählen.')
        cfg = {'url': args.url, 'ca': str(args.ca.resolve()) if args.ca else None}
        code = getpass.getpass('Einrichtungscode: ') if sys.stdin.isatty() else sys.stdin.readline().strip()
        cfg['token'] = post(cfg, 'pair', dict(code=code, name=args.name))['token']
        with config.open('x') as out:
            json.dump(cfg, out)
        print('Gerät gekoppelt.')
        return
    root = Path(os.environ.get('CODEX_HOME', '~/.codex')).expanduser()
    cfg = json.loads(config.read_text())
    db = sqlite3.connect(state / 'queue.sqlite', timeout=30)
    while True:
        try:
            quality = scan(db, root, args.titles, args.live)
            print(dict(quality), flush(db, cfg, quality), flush=True)
            if args.agents or (state / 'agents.enabled').is_file():
                sync_agents(db, cfg, root, Path(os.environ.get('HERMES_HOME','~/.hermes')).expanduser())
        except (OSError, http.client.HTTPException, sqlite3.Error, ValueError) as exc:
            if args.command == 'sync':
                raise
            print(f'Sync fehlgeschlagen ({type(exc).__name__}). Neuer Versuch folgt.', file=sys.stderr)
        if args.command == 'sync':
            break
        time.sleep(300 if args.live else 90)
    db.close()


if __name__ == '__main__':
    os.umask(0o077)
    try:
        main()
    except (OSError, http.client.HTTPException, sqlite3.Error, ValueError) as error:
        sys.exit(f'Collector · {error}')
