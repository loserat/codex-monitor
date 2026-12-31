"""Authenticated changes for the dedicated relay. No Docker or shell access."""
import os
from pathlib import Path
import secrets
import threading
import time
from typing import Literal

from fastapi import Depends, HTTPException
from pydantic import Field

import schema
from network_policy import Network, load, write

BASE = int(os.getenv('DASHBOARD_PORT','8098'))
IP = os.getenv('COLLECTOR_IP')
LAN = os.environ['LAN']
CONTROL = Path('/network')
NET = (Network(IP, LAN, BASE, os.environ['RELAY_TARGET'])
       if os.getenv('RELAY_ENABLED') == '1' else None)
lock = threading.Lock()


class Update(schema.Record):
    mode: Literal['lan', 'list', 'local']
    port: int = Field(strict=True, ge=1024, le=65535)
    allow: list[str] = Field(max_length=32)
    revision: str = Field(pattern=r'^[0-9a-f]{24}$')
    password: schema.Text


def status():
    if not NET:
        return None
    state = load(CONTROL/'status.json')
    try:
        if (state['address'] != NET.address or state['subnet'] != str(NET.lan)
                or state['base'] != BASE or state['internal'] != NET.internal):
            return None
        state['active'] = NET.validate(state['active'])
        state['online'] = -5 <= time.time()-state['ts'] < 18
        return state
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def current_port():
    state = status()
    return state['active']['port'] if state else BASE


def install(app, auth, password_ok, hostname):
    def describe():
        state = status()
        return dict(address=IP, subnet=LAN, base=BASE, hostname=hostname or None,
                    managed=bool(NET), online=bool(state and state['online']),
                    fallback=bool(state and state.get('error') == 'fallback'),
                    active=state['active'] if state else None)

    @app.get('/api/network', dependencies=[Depends(auth)])
    def get_network():
        return describe()

    @app.post('/api/network', dependencies=[Depends(auth)])
    def configure(body: Update):
        if not password_ok(body.password):
            raise HTTPException(403, 'Bitte das aktuelle Dashboard-Passwort bestätigen.')
        if not lock.acquire(blocking=False):
            raise HTTPException(409, 'Eine Änderung läuft bereits. Bitte gleich erneut prüfen.')
        try:
            state = status()
            if not state or not state['online']:
                raise HTTPException(503, 'Die Weiterleitung antwortet nicht. Bitte Verbindung prüfen.')
            if body.revision != state['active']['revision']:
                raise HTTPException(409, 'Die Freigabe wurde inzwischen geändert. Bitte neu laden.')
            try:
                policy = NET.validate(body.model_dump(exclude={'password'}))
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from None
            token = secrets.token_hex(12)
            try:
                write(CONTROL/'request.json', dict(policy, base=body.revision,
                      revision=token, expires=time.time()+4))
            except OSError:
                raise HTTPException(503, 'Speichern der Freigabe fehlgeschlagen.') from None
            for _ in range(50):
                time.sleep(.1)
                result = status()
                if result and result.get('reply') == token:
                    if result['active']['revision'] != token:
                        raise HTTPException(409, 'Freigabe unverändert. Prüfe, ob der Port frei ist.')
                    return describe()
            raise HTTPException(504, 'Keine Bestätigung. Bitte den aktiven Stand neu laden.')
        finally:
            lock.release()
