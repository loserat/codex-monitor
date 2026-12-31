"""One WebAuthn account for the dashboard. Collectors are independent of sign-in."""
import json
import os
import re
import secrets
import threading
import time
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Request, Response
from webauthn import (
    generate_registration_options, generate_authentication_options, options_to_json,
    verify_registration_response, verify_authentication_response,
)
from webauthn.helpers import (
    parse_authentication_credential_json, parse_registration_credential_json,
    parse_client_data_json,
)
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria, PublicKeyCredentialDescriptor, ResidentKeyRequirement,
    UserVerificationRequirement,
)

import schema
import network_api


HOST = os.getenv('PASSKEY_HOST', '')
PORT = int(os.getenv('DASHBOARD_PORT', '8098'))
if HOST and (len(HOST) > 253 or not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}', HOST)):
    raise RuntimeError('Ungültiger PASSKEY_HOST')
ORIGIN = ('https://' + HOST + (f':{PORT}' if PORT != 443 else '')) if HOST else None
TTL = 180
COOKIE = '__Host-monitor-webauthn'
REQUIRED = UserVerificationRequirement.REQUIRED
INVALID = 'Passkey konnte nicht bestätigt werden. Bitte erneut versuchen.'


class Challenges:
    """Single ASGI worker. Challenges expire on restart and are never backed up."""
    def __init__(self):
        self.lock = threading.Lock()
        self.pending = {}

    def begin(self, response, action, session=None):
        token = secrets.token_urlsafe(32)
        challenge = secrets.token_bytes(32)
        with self.lock:
            now = time.monotonic()
            self.pending = {k: v for k, v in self.pending.items() if v[0] > now}
            if len(self.pending) >= 256:
                raise HTTPException(429, 'Bitte etwas warten und erneut versuchen.')
            self.pending[token] = (now + TTL, action, session, challenge)
        response.set_cookie(COOKIE, token, httponly=True, secure=True, samesite='strict', max_age=TTL)
        return challenge

    def take(self, request, response, action, session=None):
        with self.lock:
            entry = self.pending.pop(request.cookies.get(COOKIE, ''), None)
        response.delete_cookie(COOKIE, secure=True, httponly=True, samesite='strict')
        if not entry or entry[0] <= time.monotonic() or entry[1:3] != (action, session):
            raise HTTPException(400, 'Vorgang abgelaufen. Bitte erneut starten.')
        return entry[3]


def origin_for(request: Request):
    # Honor only the exact configured hostname and confirmed relay port.
    port = network_api.current_port()
    if HOST and port != PORT and request.headers.get('host','').lower() != urlsplit(ORIGIN).netloc:
        return f'https://{HOST}:{port}'
    return ORIGIN


def require_origin(request: Request):
    origin = origin_for(request)
    if (not origin or request.headers.get('origin') != origin
            or request.headers.get('host', '').lower() != urlsplit(origin).netloc):
        raise HTTPException(403, 'Bitte die Passkey-Adresse des Monitors verwenden.')


def decode(body, parser):
    try:
        credential = parser(body.credential)
        if parse_client_data_json(credential.response.client_data_json).cross_origin:
            raise ValueError('Cross-origin credential')
        return credential
    except Exception:
        raise HTTPException(400, INVALID) from None


def install(app, db, auth, issue_session, password_ok, read):
    challenges = Challenges()
    trusted = [Depends(require_origin)]

    def info(conn, request):
        registered = bool(HOST and conn.execute('select 1 from passkeys where rp=%s limit 1',
                                                (HOST,)).fetchone())
        return {'origin': origin_for(request), 'registered': registered}

    @app.get('/api/passkeys/info')
    def available(request: Request):
        with db() as conn:
            return info(conn, request)

    @app.get('/api/passkeys')
    def manage(request: Request, session=Depends(auth)):
        with db() as conn:
            summary = info(conn, request)
            current = conn.execute('select password_until,passkey_id from sessions where digest=%s',
                                   (session,)).fetchone()
            if not current:
                raise HTTPException(401)
            keys = conn.execute('select id,created,last_used from passkeys where rp=%s order by id',
                                (HOST,)).fetchall()
            return dict(summary, keys=keys, current=current['passkey_id'],
                        fresh_until=current['password_until'])

    @app.post('/api/passkeys/register/options', dependencies=trusted)
    def register_options(body: schema.PasskeyStart, response: Response, session=Depends(auth)):
        with db() as conn:
            row = conn.execute('select password_until from sessions where digest=%s', (session,)).fetchone()
            if not row or ((row['password_until'] or 0) <= time.time() and not password_ok(body.password)):
                raise HTTPException(403, 'Bitte das aktuelle Dashboard-Passwort bestätigen.')
            existing = conn.execute('select credential_id from passkeys where rp=%s', (HOST,)).fetchall()
            handle = read(conn, 'passkey_user').encode('ascii')
        challenge = challenges.begin(response, 'register', session)
        opts = generate_registration_options(
            rp_id=HOST, rp_name='Codex Monitor', user_name='Codex Monitor', user_id=handle,
            challenge=challenge, timeout=120000,
            authenticator_selection=AuthenticatorSelectionCriteria(
                resident_key=ResidentKeyRequirement.REQUIRED, user_verification=REQUIRED),
            exclude_credentials=[PublicKeyCredentialDescriptor(id=r['credential_id']) for r in existing],
        )
        return json.loads(options_to_json(opts))

    @app.post('/api/passkeys/register/verify', dependencies=trusted)
    def register(body: schema.PasskeyFinish, request: Request, response: Response, session=Depends(auth)):
        challenge = challenges.take(request, response, 'register', session)
        credential = decode(body, parse_registration_credential_json)
        try:
            verified = verify_registration_response(
                credential=credential, expected_challenge=challenge, expected_rp_id=HOST,
                expected_origin=origin_for(request), require_user_verification=True)
        except Exception:
            raise HTTPException(400, INVALID) from None
        if verified.credential_id != credential.raw_id:
            raise HTTPException(400, INVALID)
        with db() as conn:
            if not conn.execute('select 1 from sessions where digest=%s and expires>%s for update',
                                (session, int(time.time()))).fetchone():
                raise HTTPException(401)
            row = conn.execute('''insert into passkeys(rp,credential_id,public_key,sign_count,created)
                values (%s,%s,%s,%s,%s) on conflict do nothing returning id''',
                (HOST, verified.credential_id, verified.credential_public_key,
                 verified.sign_count, int(time.time()))).fetchone()
            if not row:
                raise HTTPException(409, 'Dieser Passkey ist bereits registriert.')
            conn.execute('update sessions set password_until=null where digest=%s', (session,))
        return {'ok': True}

    @app.post('/api/passkeys/login/options', dependencies=trusted)
    def login_options(response: Response):
        challenge = challenges.begin(response, 'login')
        opts = generate_authentication_options(rp_id=HOST, challenge=challenge, timeout=120000,
                                               user_verification=REQUIRED)
        return json.loads(options_to_json(opts))

    @app.post('/api/passkeys/login/verify', dependencies=trusted)
    def authenticate(body: schema.PasskeyFinish, request: Request, response: Response):
        challenge = challenges.take(request, response, 'login')
        credential = decode(body, parse_authentication_credential_json)
        with db() as conn:
            row = conn.execute('select * from passkeys where credential_id=%s and rp=%s for update',
                               (credential.raw_id, HOST)).fetchone()
            if not row or credential.response.user_handle != read(conn, 'passkey_user').encode('ascii'):
                raise HTTPException(400, INVALID)
            try:
                verified = verify_authentication_response(
                    credential=credential, expected_challenge=challenge, expected_rp_id=HOST,
                    expected_origin=origin_for(request), require_user_verification=True,
                    credential_public_key=row['public_key'], credential_current_sign_count=row['sign_count'])
            except Exception:
                raise HTTPException(400, INVALID) from None
            conn.execute('update passkeys set sign_count=%s,last_used=%s where id=%s',
                         (verified.new_sign_count, int(time.time()), row['id']))
            return issue_session(conn, response, row['id'])

    @app.post('/api/passkeys/remove', dependencies=trusted)
    def remove(body: schema.PasskeyRemove, response: Response, session=Depends(auth)):
        if not password_ok(body.password):
            raise HTTPException(403, 'Das Dashboard-Passwort ist falsch.')
        with db() as conn:
            if not conn.execute('delete from passkeys where id=%s and rp=%s', (body.id, HOST)).rowcount:
                raise HTTPException(404, 'Passkey nicht gefunden.')
            ended = not conn.execute('select 1 from sessions where digest=%s', (session,)).fetchone()
        if ended:
            response.delete_cookie('__Host-monitor', secure=True, httponly=True, samesite='strict')
        return {'ended': ended}
