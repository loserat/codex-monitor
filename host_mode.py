"""Administrative transaction for binding a monitor to its local collector."""
import argparse
from hashlib import sha256
import json
import re
import sys


def activate(conn, token_digest, *, purge=False, hermes=False, claude=False):
    """Keep the authenticated device. Never change an existing host binding."""
    if not isinstance(token_digest, str) or not re.fullmatch('[a-f0-9]{64}', token_digest):
        raise ValueError('Ungültiger Gerätezugang.')
    if any(type(flag) is not bool for flag in (purge, hermes, claude)):
        raise ValueError('Ungültige Optionen für den lokalen Betrieb.')

    counts = dict(devices=0, events=0, agent_reports=0, projects=0, pairing=0)
    with conn.transaction():
        # Serialize pairing, revocation, imports and settings writes, including the
        # first activation when no local_monitor row exists yet. Reads may proceed.
        conn.execute('LOCK TABLE pairing, devices, events, agent_reports, kv IN EXCLUSIVE MODE')
        matches = conn.execute(
            'SELECT id FROM devices WHERE digest=%s AND revoked IS FALSE', (token_digest,)
        ).fetchall()
        if len(matches) != 1:
            raise ValueError('Kein eindeutiger aktiver lokaler Gerätezugang gefunden.')
        host = matches[0]['id']
        binding = conn.execute("SELECT value FROM kv WHERE key='local_monitor'").fetchone()
        if binding and (not isinstance(binding['value'], dict) or binding['value'].get('device_id') != host):
            raise ValueError('Der Monitor ist bereits an einen anderen Rechner gebunden.')

        # Revoked devices also own historical measurements.
        others = conn.execute('SELECT 1 FROM devices WHERE id <> %s LIMIT 1', (host,)).fetchone()
        if others and not purge:
            raise ValueError('Weitere Geräte vorhanden. Ohne --purge wird nichts geändert.')
        if others:
            settings = conn.execute("SELECT value->'projects' AS projects FROM kv WHERE key='settings'").fetchone()
            if not settings or not isinstance(settings['projects'], dict):
                raise ValueError('Projektzuordnungen konnten nicht sicher geprüft werden.')
            # Use the same key as server.py. Legacy keys without a device scope
            # can still apply to the host and must remain intact.
            paths = conn.execute(
                "SELECT DISTINCT device, payload->>'path_id' AS path FROM events WHERE device <> %s",
                (host,),
            )
            keys = {sha256((r['device'] + ':' + r['path']).encode()).hexdigest()
                    for r in paths if r['path'] is not None}
            removed = keys.intersection(settings['projects'])
            if removed:
                conn.execute(
                    """UPDATE kv SET value=jsonb_set(value, '{projects}', (value->'projects') - %s::text[])
                       WHERE key='settings'""",
                    (sorted(removed),),
                )
                counts['projects'] = len(removed)
            counts['events'] = conn.execute('DELETE FROM events WHERE device <> %s', (host,)).rowcount
            counts['agent_reports'] = conn.execute(
                'DELETE FROM agent_reports WHERE device <> %s', (host,)
            ).rowcount
            counts['devices'] = conn.execute('DELETE FROM devices WHERE id <> %s', (host,)).rowcount

        counts['pairing'] = conn.execute('DELETE FROM pairing').rowcount
        if not binding:
            config = dict(device_id=host, enabled=dict(codex=True, hermes=hermes, claude=claude),
                          available=dict(codex=False, hermes=False, claude=False))
            conn.execute("INSERT INTO kv(key,value) VALUES ('local_monitor', %s::jsonb)",
                         (json.dumps(config),))
    return counts


def main():
    import psycopg
    from psycopg.rows import dict_row

    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--purge', action='store_true')
    parser.add_argument('--hermes', action='store_true')
    parser.add_argument('--claude', action='store_true')
    args = parser.parse_args()
    try:
        token_digest = sys.stdin.readline(66).rstrip('\n')
        with psycopg.connect(row_factory=dict_row, connect_timeout=5) as conn:
            counts = activate(conn, token_digest, **vars(args))
    except ValueError as exc:
        sys.exit(str(exc))
    except psycopg.Error:
        sys.exit('Datenbankfehler. Lokalen Betriebsmodus prüfen.')
    # Emit a receipt only after the transaction and connection have committed.
    print(json.dumps(counts))


if __name__ == '__main__':
    main()
