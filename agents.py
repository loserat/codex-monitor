"""Combine independent agent counters without changing account quota or Codex token data."""
from collections import defaultdict


def reports(snapshots, events):
    # The existing project filter is applied before resolving Codex chat references.
    sessions = {e['chat'][:24]:e for e in events}
    data = defaultdict(lambda: dict(hermes=[], codex=[], synced={}))
    seen = set()
    for snapshot in snapshots:
        source, device = snapshot['source'], snapshot['device']
        result = data[device]
        result['synced'][source] = snapshot['received']
        if source == 'hermes':
            result['hermes'] = snapshot['payload']
            continue
        grouped = {}
        for call in snapshot['payload']:
            session = call['session']
            event = sessions.get(session)
            if not event or call['id'] in seen:
                continue
            seen.add(call['id'])
            key = (session, call['server'], call['tool'])
            if key not in grouped:
                grouped[key] = dict(session=session, sub=event['kind']=='agent', kind=event['kind'],
                    project=event['project'], server=call['server'], tool=call['tool'],
                    disabled=call['disabled'], calls=0, completed=0, failed=0,
                    first=call['ts'], last=call['ts'])
            item = grouped[key]
            item['calls'] += 1
            if call['status'] in ('completed','failed'):
                item[call['status']] += 1
            item['first'] = min(item['first'], call['ts'])
            item['last'] = max(item['last'], call['ts'])
        result['codex'] = list(grouped.values())
    return [dict(device_id=device, **report) for device,report in data.items()]


def providers(profiles):
    return {entry['provider'] for p in profiles for entry in p['usage']}


def excluded_sessions(profiles, excluded):
    # A tool has no provider field. Attribute only via the last API report in its session.
    latest = {}
    for profile in profiles:
        for entry in profile['usage']:
            key = entry['session']
            if key not in latest or (entry['last'] or 0) > (latest[key]['last'] or 0):
                latest[key] = entry
    return {key for key, entry in latest.items() if entry['provider'] in excluded}


def local_reports(snapshots, local):
    """Apply display choices without altering the underlying cumulative snapshots."""
    enabled = local['enabled']
    snapshots = [s for s in snapshots if s['device'] == local['device_id']]
    profiles = next((s['payload'] for s in snapshots if s['source'] == 'hermes'), [])
    known = providers(profiles)
    excluded = set(local.get('excluded', ())) & known
    config = dict(enabled=enabled, available=local['available'], observed=local.get('observed'),
                  providers=sorted(known), excluded=sorted(excluded),
                  codex_providers=local.get('codex_providers', []),
                  codex_excluded=local.get('codex_excluded', []))
    snapshots = [s for s in snapshots if enabled[s['source']]]
    if config['codex_excluded']:
        for snapshot in snapshots:
            if snapshot['source'] == 'codex':
                snapshot['payload'] = [c for c in snapshot['payload'] if c.get('provider') not in config['codex_excluded']]
    if excluded and enabled['hermes']:
        blocked = excluded_sessions(profiles, excluded)
        for profile in profiles:
            profile['usage'] = [u for u in profile['usage'] if u['provider'] not in excluded]
            profile['tools'] = [t for t in profile['tools'] if t['session'] not in blocked]
    return config, snapshots
