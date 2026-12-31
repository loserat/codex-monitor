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
