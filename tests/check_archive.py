"""Optional local validation of immutable archives. Only aggregate values are printed."""
from collections import Counter
import json
import os
from pathlib import Path

from collector.main import digest, lines, parse


def reference(path):
    """Independent arithmetic for the formats in the initial import."""
    first = None
    inherited = False
    baseline = {}
    last = {}
    responses = set()
    values = Counter()
    with lines(path) as stream:
        for raw in stream:
            if not any(k in raw[:180] for k in (b'"token_count"', b'"token_usage_record"', b'"session_meta"')):
                continue
            row = json.loads(raw)
            kind, payload = row['type'], row['payload']
            if kind == 'session_meta' and first is None:
                first = payload['id']
                inherited = bool(payload.get('parent_thread_id') or payload.get('forked_from_id'))
            elif kind == 'token_usage_record' and payload['thread_id'] == first:
                key = payload['response_id']
                if key not in responses:
                    responses.add(key)
                    data = payload['usage']
                    values['total'] += data['input_tokens'] + data['output_tokens']
                    values['cached'] += data['cached_input_tokens']
                    values['reasoning'] += data['reasoning_output_tokens']
            elif kind == 'event_msg' and payload.get('type') == 'token_count' and not responses:
                info = payload.get('info')
                if info:
                    current = info['total_token_usage']
                    if not last and inherited and info['last_token_usage']['total_tokens'] != current['total_tokens']:
                        baseline = current
                    last = current
    if last:
        for name, field in [('total', 'total_tokens'), ('cached', 'cached_input_tokens'),
                            ('reasoning', 'reasoning_output_tokens')]:
            values[name] += last[field] - baseline.get(field, 0)
    return values


def main():
    root = Path(os.environ.get('CODEX_HOME', '~/.codex')).expanduser()
    totals = Counter()
    mismatches = 0
    for folder in ('sessions', 'archived_sessions'):
        for path in (root / folder).rglob('*.jsonl.zst'):
            if path.is_symlink() or not path.is_file():
                continue
            try:
                control = reference(path)
                events, _, quality = parse(path, {})
                observed = Counter({k: sum(e[k] for e in events) for k in ('total', 'cached', 'reasoning')})
                if observed != control or quality['Fehler']:
                    raise ValueError()
            except (ValueError, KeyError, TypeError, OSError, AttributeError):
                mismatches += 1
                print('Format oder Summe prüfen ·', digest(path.name)[:10])
                continue
            totals.update(control)
            totals['files'] += 1
    print(dict(totals))
    if mismatches or not totals['files']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
