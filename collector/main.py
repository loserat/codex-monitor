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
    command = [sys.executable, '-I', '-B', str(script), '--state', str(state), 'watch']
    if titles:
        command.append('--titles')
    if live:
        command.append('--live')
    environment = {'PATH': os.environ['PATH']}
    for key in ('CODEX_HOME', 'HERMES_HOME', 'CLAUDE_CONFIG_DIR'):
        if key in os.environ:
            environment[key] = os.environ[key]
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


# Live activity is an ephemeral view. Never retain JSON, message bodies, raw IDs or paths.
_ACTIVITY_TAIL = 384 * 1024
_ACTIVITY_TOOLS = frozenset({
    'exec', 'apply_patch', 'exec_command', 'write_stdin', 'shell', 'shell_command', 'web_search',
    'request_user_input', 'request_user_input_async', 'update_plan', 'view_image', 'spawn_agent',
    'wait_agent', 'wait', 'send_message', 'open', 'read_file', 'write_file', 'terminal', 'execute_code',
    'search_files', 'web_extract', 'web_search_request', 'delegate_task', 'ask_user', 'clarify',
    'Bash', 'Read', 'Write', 'Edit', 'MultiEdit', 'Glob', 'Grep', 'WebFetch', 'WebSearch',
    'NotebookEdit', 'Agent', 'Task', 'TaskCreate', 'TaskUpdate', 'TodoWrite', 'AskUserQuestion',
    'EnterPlanMode', 'ExitPlanMode', 'ToolSearch', 'Skill',
})


def _activity_tool(name, namespace=None):
    if not isinstance(name, str):
        return None
    if isinstance(namespace, str) and namespace.startswith('mcp__'):
        name = namespace.rstrip('_') + '__' + name
    if name in _ACTIVITY_TOOLS:
        return name
    if len(name) <= 160 and name.startswith('mcp__'):
        server, _, tool = name[5:].partition('__')
        if all(_hermes_label(v, fallback=None) for v in (server, tool)):
            return name
    return None


def _activity_model(value, fallback=None):
    # Keep common provider/model IDs but never paths, URLs, credentials or email addresses.
    safe = _hermes_label(value, model=True, fallback=None)
    if safe and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._+:-]*(?:/[A-Za-z0-9][A-Za-z0-9._+:-]*){0,2}', safe):
        if ':/' not in safe:
            return safe
    return fallback


def _activity_time(value):
    if isinstance(value, str) and 'T' in value:
        try:
            stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
            return _hermes_time(stamp.timestamp()) if stamp.tzinfo else None
        except (ValueError, OverflowError, OSError):
            return None
    return _hermes_time(value)


def _activity_row(source, session, parent=None, sub=False, path_id=None):
    return dict(source=source, session=session, parent=parent, sub=sub, path_id=path_id,
                state='recent', ts=0, started=None, model=None, tool=None, total=None)


def _activity_call(row, call, ts, tool):
    """Keep only allowlisted, directly recorded calls. Never invent IDs from timestamps."""
    if tool and ts and isinstance(call, str) and 0 < len(call) <= 512 and call.strip():
        key = digest('activity', row['source'], row['session'], call)[:24]
        row.setdefault('actions', []).append(dict(id=key, ts=ts, tool=tool))


def _activity_trail(row, now, earlier=None):
    # Keep the first observation of each ID, including across overlapping tail reads.
    calls = {}
    for snapshot in (earlier, row):
        if snapshot:
            for call in snapshot.get('actions', ()):
                if now - 1800 <= call['ts'] <= min(now, row['ts']):
                    prior = calls.get(call['id'])
                    if not prior or call['ts'] < prior['ts']:
                        calls[call['id']] = call
    if calls:
        row['actions'] = sorted(calls.values(), key=lambda call: call['ts'])[-24:]
    else:
        row.pop('actions', None)


def _activity_base(folder):
    return (not any(p.is_symlink() for p in (*reversed(folder.absolute().parents), folder))
            and folder.is_dir())


def _activity_stamp(path):
    if path.is_symlink():
        raise OSError()
    stat = path.stat()
    return stat.st_ino, stat.st_mtime_ns, stat.st_size


def _activity_db_stamp(path):
    if path.is_symlink() or not path.is_file():
        raise OSError()
    stamps = []
    for suffix in ('', '-wal', '-shm', '-journal'):
        item = Path(str(path) + suffix)
        if item.is_symlink():
            raise OSError()
        stamps.append(_activity_stamp(item) if item.exists() else None)
    if not stamps[0] or (stamps[1] and not stamps[2]):
        raise OSError()
    return tuple(stamps)


@contextmanager
def _activity_db(path):
    stamps = _activity_db_stamp(path)
    # With no WAL, avoid creating sidecar files. An active WAL needs normal SQLite locking.
    suffix = '?mode=ro' if stamps[1] else '?mode=ro&immutable=1'
    db = sqlite3.connect(path.absolute().as_uri() + suffix, uri=True, timeout=0.1)
    try:
        db.execute('PRAGMA query_only=ON')
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('BEGIN')
        yield db
    finally:
        db.close()


def _activity_lines(path, codex):
    """Read a bounded suffix, plus the first Codex header for identity and project filtering."""
    with path.open('rb') as stream:
        size = stream.seek(0, 2)
        start = max(0, size - _ACTIVITY_TAIL)
        if start and codex:
            stream.seek(0)
            header = stream.readline(_ACTIVITY_TAIL)
            if not header.endswith(b'\n'):
                return
            yield header
        stream.seek(max(0, start - 1))
        data = stream.read(_ACTIVITY_TAIL + 1)
        if start:
            data = data.partition(b'\n')[2]
        yield from data.splitlines()


def _activity_codex(path, db, now, tools=True):
    row = None
    turn = cutoff = born = None
    terminal = None
    turn_total = False
    for raw in _activity_lines(path, True):
        # Never inspect arguments, outputs or user/assistant text.
        if not any(t in raw[:192] for t in (b'session_meta', b'turn_context', b'event_msg',
                                            b'token_usage_record', b'response_item')):
            continue
        if b'response_item' in raw[:128] and b'tool_call' not in raw[:256] and b'function_call' not in raw[:256]:
            continue
        try:
            message = json.loads(raw)
            kind, p = message['type'], message['payload']
            if not isinstance(p, dict):
                continue
            if kind == 'session_meta':
                if row is not None:
                    continue
                sid = p.get('id')
                cwd = p.get('cwd')
                if not isinstance(sid, str) or not sid or not isinstance(cwd, str) or not cwd:
                    return None
                src = p.get('source')
                agent = src.get('subagent') if isinstance(src, dict) else None
                spawn = agent.get('thread_spawn') if isinstance(agent, dict) else None
                parent = p.get('parent_thread_id') or (spawn or {}).get('parent_thread_id') or p.get('forked_from_id')
                sub = agent is not None or p.get('thread_source') in ('subagent', 'guardian_review')
                row = _activity_row('codex', digest(sid)[:24], digest(parent)[:24] if parent else None,
                                    sub, digest(cwd))
                origin = cutoff = integer(p.get('subagent_history_start_ordinal'))
                born = _activity_time(p.get('timestamp')) if parent else None
                created = born or _activity_time(message.get('timestamp'))
                if db is not None:
                    try:
                        latest = db.execute("""
                            SELECT turn_id, status, started_at, completed_at, rollout_ordinal
                              FROM thread_turns WHERE thread_id=?
                             ORDER BY rollout_ordinal DESC LIMIT 1
                        """, (sid,)).fetchone()
                        if latest:
                            ref, status, started, ended, ordinal = latest
                            start = _activity_time(started)
                            stamp = _activity_time(ended) or start
                            state = {'inProgress': 'running', 'completed': 'finished',
                                     'interrupted': 'aborted', 'failed': 'aborted'}.get(status)
                            if (state and stamp and stamp <= now and (not born or stamp >= born)
                                    and (not cutoff or ordinal >= cutoff)):
                                turn, cutoff = ref, ordinal
                                row.update(state=state, ts=stamp, started=start)
                                if state in ('finished', 'aborted'):
                                    terminal = (ref, state, stamp, start)
                    except sqlite3.Error:
                        pass
                continue
            if not row or (p.get('thread_id') and p['thread_id'] != sid):
                continue
            ts = _activity_time(message.get('timestamp'))
            ordinal = integer(message.get('ordinal'))
            if not ts or (born and ts < born) or (origin and ordinal is not None and ordinal < origin):
                continue
            event = p.get('type')
            is_call = kind == 'response_item' and event in ('function_call', 'custom_tool_call')
            if is_call:
                # The DB cutoff is the latest turn. The independent rollout origin
                # excludes inherited calls while allowing earlier turns of this thread.
                if (parent or sub) and not (p.get('thread_id') == sid
                        or (origin is not None and ordinal is not None and ordinal >= origin)
                        or (origin is None and created and ts > created)):
                    continue
                tool = _activity_tool(p.get('name'), p.get('namespace'))
                if tools:
                    _activity_call(row, p.get('call_id'), ts, tool)
            if cutoff and ordinal is not None and ordinal < cutoff:
                continue
            if kind == 'event_msg' and event in ('task_started', 'turn_started'):
                turn, turn_total = p.get('turn_id'), False
                if terminal and terminal[0] != turn:
                    terminal = None
                row.update(state='running', started=_activity_time(p.get('started_at')) or ts,
                           model=None, tool=None, total=None, ts=ts)
                continue
            if turn and p.get('turn_id') and turn != p['turn_id']:
                continue
            if kind == 'event_msg' and event in ('task_complete', 'turn_complete', 'turn_aborted', 'task_aborted'):
                row['state'] = 'aborted' if event.endswith('aborted') else 'finished'
                row['started'] = _activity_time(p.get('started_at')) or row['started']
            elif kind == 'turn_context':
                row['model'] = _activity_model(p.get('model'))
            elif kind == 'token_usage_record':
                row['model'] = _activity_model(p.get('model'), row['model'])
                total = integer((p.get('turn_token_usage') or {}).get('total_tokens'))
                turn_total = total is not None
                row['total'] = total if turn_total else integer((p.get('usage') or {}).get('total_tokens'))
            elif kind == 'event_msg' and event == 'token_count':
                if not turn_total:
                    usage = (p.get('info') or {}).get('last_token_usage') or {}
                    row['total'] = integer(usage.get('total_tokens'))
            elif is_call:
                row['tool'] = tool if tools else None
                if tool == 'request_user_input':
                    row['state'] = 'waiting'
            elif kind == 'event_msg' and event in ('request_user_input', 'exec_approval_request',
                                                   'apply_patch_approval_request'):
                row['state'] = 'waiting'
            elif kind == 'response_item' and event in ('function_call_output', 'custom_tool_call_output'):
                if row['state'] == 'waiting':
                    row['state'] = 'running' if row['started'] else 'recent'
            else:
                continue
            row['ts'] = max(row['ts'], ts)
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            continue
    if terminal and row and row['ts'] <= terminal[2]:
        # A complete DB marker can precede the final appended JSONL line.
        row.update(state=terminal[1], ts=terminal[2], started=terminal[3])
    return row


def _activity_claude(path):
    row = None
    for raw in _activity_lines(path, False):
        try:
            event = json.loads(raw)
            ts = _activity_time(event.get('timestamp'))
            sid, kind = event.get('sessionId'), event.get('type')
            if not ts or not isinstance(sid, str) or not sid:
                continue
            if kind not in ('user', 'assistant', 'progress', 'system', 'result'):
                continue
            if row is None:
                owner = sid
                agent = event.get('agentId')
                sub = bool(agent or event.get('isSidechain') or path.parent.name == 'subagents')
                parent = digest('claude', sid)[:24]
                row = _activity_row('claude', digest('claude', sid, agent or path.stem)[:24] if sub else parent,
                                    parent if sub else None, sub)
            if sid != owner or ts < row['ts']:
                continue
            if kind == 'user':
                # User events can also be tool responses. Neither proves a running model.
                row.update(state='recent', tool=None, total=None, started=None)
            elif kind == 'assistant':
                msg = event.get('message') or {}
                row['model'] = _activity_model(msg.get('model'), row['model'])
                usage = msg.get('usage') or {}
                row['total'] = integer(usage.get('total_tokens'))
                if row['total'] is None:
                    parts = [integer(usage.get(k, 0 if k.startswith('cache_') else None)) for k in
                             ('input_tokens', 'output_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens')]
                    if None not in parts:
                        row['total'] = integer(sum(parts))
                row['tool'] = None
                blocks = msg.get('content')
                if isinstance(blocks, list):
                    for block in blocks:
                        if isinstance(block, dict) and block.get('type') == 'tool_use':
                            row['tool'] = _activity_tool(block.get('name'))
                            if (not event.get('isReplay') and event.get('agentId') == agent
                                    and (agent or not (row['sub'] or event.get('isSidechain')))):
                                _activity_call(row, block.get('id'), ts, row['tool'])
                if msg.get('stop_reason') in ('end_turn', 'stop_sequence', 'max_tokens'):
                    row['state'] = 'finished'
                elif row['tool'] == 'AskUserQuestion':
                    row['state'] = 'waiting'
                else:
                    row['state'] = 'recent'
            elif kind == 'progress':
                progress = (event.get('data') or {}).get('type')
                if progress not in ('bash_progress', 'agent_progress', 'mcp_progress'):
                    continue
                row['state'] = 'running'
                row['tool'] = {'bash_progress': 'Bash', 'agent_progress': 'Agent'}.get(progress, row['tool'])
            elif kind == 'result':
                row['state'] = 'aborted' if event.get('is_error') else 'finished'
            elif event.get('subtype') == 'turn_duration':
                row['state'] = 'finished'
                duration = integer(event.get('durationMs'))
                if duration is not None and duration <= ts * 1000:
                    row['started'] = ts - duration // 1000
            elif event.get('subtype') in ('interrupted', 'turn_aborted'):
                row['state'] = 'aborted'
            else:
                continue
            row['ts'] = ts
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            continue
    return row


def _activity_hermes(path, profile, now):
    with _activity_db(path) as db:
        fields = {r[1] for r in db.execute('PRAGMA table_info(sessions)')}
        columns = ('source', 'parent_session_id', 'model', 'started_at', 'ended_at',
                   'last_activity_at', 'end_reason')
        selected = ','.join(k if k in fields else 'NULL' for k in columns)
        latest = ','.join('coalesce(' + k + ',0)' if k in fields else '0' for k in columns[3:6])
        rows = db.execute(f"""
            SELECT id, {selected}, max({latest}) AS activity FROM sessions
            WHERE max({latest}) >= ? ORDER BY activity DESC LIMIT 64
        """, (now - 1800,))
        messages = {r[1] for r in db.execute('PRAGMA table_info(messages)')}
        uid = 'tool_call_uid' if 'tool_call_uid' in messages else 'NULL'
        call_id = 'tool_call_id' if 'tool_call_id' in messages else 'NULL'
        result = []
        for sid, source, parent, model, start, end, last, reason, stamp in rows:
            ts = _activity_time(stamp)
            if not sid or not ts or ts > now:
                continue
            row = _activity_row('hermes', digest(profile, sid)[:24],
                                digest(profile, parent)[:24] if parent else None, source == 'subagent')
            row.update(ts=ts, started=_activity_time(start), model=_activity_model(model))
            if _activity_time(end):
                row['state'] = ('aborted' if reason in ('aborted', 'interrupted', 'cancelled', 'failed', 'error')
                                else 'finished')
            if {'tool_name', 'role', 'timestamp', 'session_id'} <= messages:
                # Hermes records tool result metadata. Read identifiers and time only.
                items = db.execute(f"""SELECT tool_name, timestamp, {uid}, {call_id} FROM messages
                                        WHERE session_id=? AND role='tool' AND timestamp>=? AND timestamp<?
                                        ORDER BY timestamp DESC LIMIT 96""",
                                   (sid, max(now - 1800, number(start) or 0), ts + 1)).fetchall()
                if items:
                    row['tool'] = _activity_tool(items[0][0])
                if not (parent or row['sub']) or row['started']:
                    # A compacted copy can lack the UID but retain its original call ID.
                    aliases = {original: unique for _, _, unique, original in items if unique and original}
                    for name, when, unique, original in reversed(items):
                        ref = unique or aliases.get(original, original)
                        _activity_call(row, ref, _activity_time(when), _activity_tool(name))
            result.append(row)
        return result


def _activity_files(base, now, depth=0):
    """Scan only uncompressed active rollouts. Never descend into a linked directory."""
    if depth > 5:
        return
    try:
        with os.scandir(base) as entries:
            for entry in entries:
                try:
                    if entry.is_dir(follow_symlinks=False):
                        yield from _activity_files(Path(entry.path), now, depth + 1)
                    elif entry.name.endswith('.jsonl') and entry.is_file(follow_symlinks=False):
                        info = entry.stat(follow_symlinks=False)
                        if info.st_mtime >= now - 1800:
                            yield info.st_mtime_ns, Path(entry.path), info.st_size, info.st_ino
                except OSError:
                    continue
    except OSError:
        return


def activity_snapshot(root: Path, hermes, claude, now: int, cache: dict, codex_tools=True) -> list[dict]:
    """Collect recent signals for one poll. The caller owns a process-local metadata cache."""
    from contextlib import ExitStack
    import heapq
    previous = cache.get('activity', {})
    current = {}
    rows = {}

    def add(source, path, stamp, read):
        key = digest(source, str(path))
        prior = previous.get(key)
        try:
            records = prior[1] if prior and prior[0] == stamp else read()
        except (sqlite3.Error, OSError, TypeError, ValueError):
            return
        current[key] = (stamp, records)
        for row in records:
            if not row:
                continue
            earlier = None
            # Only carry over a trail when the same JSONL file is unchanged or grows and both
            # reads identify the same session, parent, project and opt-in.
            if prior and source != 'hermes' and prior[1] and prior[1][0]:
                old_stamp, old_row = prior[0], prior[1][0]
                same_file = stamp[2] == old_stamp[2] and stamp[4] == old_stamp[4]
                continuous = stamp[:2] == old_stamp[:2] or (stamp[0] >= old_stamp[0] and stamp[1] > old_stamp[1])
                if (same_file and continuous and row is not old_row and
                        all(row[k] == old_row[k] for k in ('session', 'parent', 'sub', 'path_id'))):
                    earlier = old_row
            _activity_trail(row, now, earlier)
            if row['ts'] and now - 1800 <= row['ts'] <= now:
                identity = (source, row['session'])
                if identity not in rows or rows[identity]['ts'] < row['ts']:
                    result = row.copy()
                    if 'actions' in result:
                        result['actions'] = [item.copy() for item in row['actions']]
                    if result['parent'] == result['session']:
                        result['parent'] = None
                    if result['started'] is not None and result['started'] > result['ts']:
                        result['started'] = None
                    rows[identity] = result

    for source, folder, name in (('codex', root, 'sessions'), ('claude', claude, 'projects')):
        if folder is None or not _activity_base(folder / name):
            continue
        with ExitStack() as stack:
            db = db_stamp = None
            if source == 'codex':
                history = folder / 'thread_history_1.sqlite'
                try:
                    db_stamp = _activity_db_stamp(history)
                    db = stack.enter_context(_activity_db(history))
                except (sqlite3.Error, OSError):
                    db_stamp = None
            for mtime, path, size, inode in heapq.nlargest(64, _activity_files(folder / name, now)):
                add(source, path, (mtime, size, inode, db_stamp, codex_tools if source == 'codex' else True),
                    lambda: [_activity_codex(path, db, now, codex_tools)
                             if source == 'codex' else _activity_claude(path)])

    if hermes is not None and _activity_base(hermes):
        profiles = hermes / 'profiles'
        folders = [('default', hermes)]
        if not profiles.is_symlink() and profiles.is_dir():
            try:
                for folder in profiles.iterdir():
                    if folder.is_symlink() or not folder.is_dir():
                        continue
                    alias = 'profile-' + digest(folder.name)[:12]
                    name = _hermes_label(folder.name, fallback=alias)
                    folders.append((alias if name == 'default' else name, folder))
            except OSError:
                pass
        for profile, folder in folders:
            path = folder / 'state.db'
            try:
                stamp = _activity_db_stamp(path)
            except OSError:
                continue
            add('hermes', path, stamp, lambda: _activity_hermes(path, profile, now))
    cache['activity'] = current
    return sorted(rows.values(), key=lambda row: (-row['ts'], row['source'], row['session']))[:64]


def _codex_providers(root):
    """Only for opted-in local sources. Never read credentials, URLs or custom provider names."""
    known = {'openai', 'azure', 'anthropic', 'openrouter', 'ollama', 'lmstudio', 'nvidia',
             'xai', 'google', 'gemini', 'mistral', 'deepseek', 'groq', 'bedrock', 'openai-compatible'}
    try:
        if not _activity_base(root):
            return {}
        with _activity_db(root / 'state_5.sqlite') as db:
            result = {}
            for sid, provider in db.execute('SELECT id, model_provider FROM threads LIMIT 25000'):
                if not isinstance(sid, str) or not isinstance(provider, str) or not provider.strip():
                    continue
                value = provider.strip().lower()
                result[digest(sid)[:24]] = value if value in known else 'custom'
            return result
    except (OSError, sqlite3.Error):
        return {}


def sync_agents(db, cfg, root, hermes, *, local=False):
    """Source failures remain independent. A later successful snapshot replaces the old counters."""
    for source, folder, reader in (
            ('codex', root, lambda: codex_mcp_snapshot(root, db)),
            ('hermes', hermes, lambda: hermes_snapshot(hermes))):
        if folder is None or folder.is_symlink() or not folder.is_dir():
            continue
        try:
            snapshot = {'observed': time.time_ns() // 1_000_000, source: reader()}
            if source == 'codex' and local:
                providers = _codex_providers(root)
                if providers:
                    snapshot['providers'] = sorted(set(providers.values()))
                    for call in snapshot['codex']:
                        if call['session'] in providers:
                            call['provider'] = providers[call['session']]
            if post(cfg, 'agents/sync', snapshot).get('ok') is not True:
                raise OSError()
        except (OSError, sqlite3.Error, http.client.HTTPException, ValueError, TypeError) as exc:
            # Never include paths, raw configuration or SQLite values in the log.
            print(f'Agenten · {source} · letzter Stand bleibt erhalten ({type(exc).__name__})', file=sys.stderr)


def _local_available(source, folder):
    """Probe only the expected storage locations. No configuration or log contents."""
    try:
        if not _activity_base(folder):
            return False
        if source == 'codex':
            return (any(_activity_base(folder / name) for name in ('sessions', 'archived_sessions'))
                    or (not (folder / 'thread_history_1.sqlite').is_symlink()
                        and (folder / 'thread_history_1.sqlite').is_file()))
        if source == 'claude':
            return _activity_base(folder / 'projects')
        if source == 'hermes':
            def has_state(home):
                db = home / 'state.db'
                return not db.is_symlink() and db.is_file()
            profiles = folder / 'profiles'
            return has_state(folder) or (_activity_base(profiles) and any(
                not home.is_symlink() and home.is_dir() and has_state(home) for home in profiles.iterdir()))
    except (OSError, ValueError):
        pass
    return False


def _local_sources(cfg, root, state):
    """None preserves legacy flags. A local collector must get fresh explicit opt-ins."""
    import stat
    marker = state / 'local.enabled'
    folders = {'codex': root, 'hermes': None, 'claude': None}
    try:
        if not stat.S_ISREG(marker.lstat().st_mode):
            return dict.fromkeys(folders)
    except FileNotFoundError:
        return None
    except OSError:
        return dict.fromkeys(folders)
    for source, key, default in (('hermes', 'HERMES_HOME', '~/.hermes'),
                                 ('claude', 'CLAUDE_CONFIG_DIR', '~/.claude')):
        try:
            folders[source] = Path(os.environ.get(key) or default).expanduser()
        except (RuntimeError, ValueError, OSError):
            continue
    available = {name: folder is not None and _local_available(name, folder)
                 for name, folder in folders.items()}
    try:
        reply = post(cfg, 'agents/local', {'available': available})
        enabled = reply.get('enabled') if isinstance(reply, dict) else None
        if isinstance(enabled, dict) and all(type(enabled.get(name)) is bool for name in folders):
            return {name: folder if available[name] and enabled[name] else None
                    for name, folder in folders.items()}
    except (OSError, http.client.HTTPException, ValueError, TypeError):
        pass
    # An offline or incompatible dashboard must never reactivate legacy flags.
    return dict.fromkeys(folders)


def send_activity(cfg, root, state, args, cache):
    # The short loop never invokes Codex or a model and never scans the usage queue.
    local = _local_sources(cfg, root, state)
    if local is None:
        agents = args.agents or (state / 'agents.enabled').is_file()
        claude_enabled = args.claude or (state / 'claude.enabled').is_file()
        hermes = Path(os.environ.get('HERMES_HOME', '~/.hermes')).expanduser() if agents else None
        claude = Path(os.environ.get('CLAUDE_CONFIG_DIR', '~/.claude')).expanduser() if claude_enabled else None
    else:
        root, hermes, claude = local['codex'], local['hermes'], local['claude']
        agents = root is not None
    stamp = time.time_ns() // 1_000_000
    rows = activity_snapshot(root, hermes, claude, stamp // 1000, cache, codex_tools=agents)
    if local is not None and root and any(row['source']=='codex' for row in rows):
        providers = _codex_providers(root)
        for row in rows:
            if row['source'] == 'codex' and row['session'] in providers:
                row['provider'] = providers[row['session']]
    if not agents:
        for row in rows:
            if row['source'] == 'codex':
                row['tool'] = None
                row.pop('actions', None)
    has_actions = any('actions' in row for row in rows)
    plain = [{k: v for k, v in row.items() if k != 'actions'} for row in rows] if has_actions else rows
    legacy = has_actions and cache.get('activity_legacy_until', 0) > stamp
    try:
        response = post(cfg, 'activity', dict(observed=stamp, rows=plain if legacy else rows))
    except OSError as exc:
        if str(exc) != 'HTTP 422' or not has_actions or legacy:
            raise
        # Older servers reject unknown fields. Retry once with the original contract.
        response = post(cfg, 'activity', dict(observed=stamp, rows=plain))
        if response.get('ok') is True:
            cache['activity_legacy_until'] = stamp + 300_000
    if response.get('ok') is not True:
        raise OSError('Keine Bestätigung')


def activity_loop(cfg, root, state, args, stop, once=False):
    cache = {}
    failed = False
    while not stop.is_set():
        try:
            send_activity(cfg, root, state, args, cache)
            failed = False
        except (OSError, sqlite3.Error, http.client.HTTPException, ValueError, TypeError) as exc:
            if not failed:
                print(f'Agentenstatus nicht verfügbar ({type(exc).__name__})', file=sys.stderr)
            failed = True
        if once or stop.wait(15 if failed else 5):
            return


def main():
    parser = argparse.ArgumentParser(description='Codex Monitor · Collector')
    parser.add_argument('--state', type=Path, default=Path.home() / '.codex-monitor')
    commands = parser.add_subparsers(dest='command', required=True)
    pair = commands.add_parser('pair')
    pair.add_argument('--url', required=True)
    pair.add_argument('--name', required=True)
    pair.add_argument('--ca', type=Path)
    for task in ('sync', 'watch', 'activity', 'launchagent'):
        command = commands.add_parser(task)
        if task != 'launchagent':
            command.add_argument('--claude', action='store_true', help='Lokalen Claude-Code-Status einschließen')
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
    stop = threading.Event()
    if args.command == 'activity':
        return activity_loop(cfg, root, state, args, stop)
    if args.command == 'watch':
        threading.Thread(target=activity_loop, args=(cfg, root, state, args, stop), daemon=True).start()
    db = sqlite3.connect(state / 'queue.sqlite', timeout=30)
    while True:
        try:
            local = _local_sources(cfg, root, state)
            # Codex accounting and optional account-limit requests do not depend on the Live switches.
            if local is None or _activity_base(root):
                quality = scan(db, root, args.titles, args.live)
                print(dict(quality), flush(db, cfg, quality), flush=True)
            if local is not None:
                if local['codex'] is not None or local['hermes'] is not None:
                    sync_agents(db, cfg, local['codex'], local['hermes'], local=True)
            elif args.agents or (state / 'agents.enabled').is_file():
                sync_agents(db, cfg, root, Path(os.environ.get('HERMES_HOME','~/.hermes')).expanduser())
        except (OSError, http.client.HTTPException, sqlite3.Error, ValueError) as exc:
            if args.command == 'sync':
                raise
            print(f'Sync fehlgeschlagen ({type(exc).__name__}). Neuer Versuch folgt.', file=sys.stderr)
        if args.command == 'sync':
            activity_loop(cfg, root, state, args, stop, once=True)
            break
        time.sleep(300 if args.live else 90)
    db.close()


if __name__ == '__main__':
    os.umask(0o077)
    try:
        main()
    except (OSError, http.client.HTTPException, sqlite3.Error, ValueError) as error:
        sys.exit(f'Collector · {error}')
