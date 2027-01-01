import { tr } from './i18n'
import { useEffect, useState, type FormEvent } from 'react'
import { ArrowUpRight, Fingerprint, KeyRound, Trash2 } from 'lucide-react'
import { browserSupportsWebAuthn, startAuthentication, startRegistration } from '@simplewebauthn/browser'
import { api, moment, now } from './data'
import { Card } from './charts'

type Entry = { id: number; created: number; last_used: number | null }
type Info = { origin: string | null; registered: boolean }
type Account = Info & { keys: Entry[]; current: number | null; fresh_until: number | null }
function errorText(error: unknown) {
  if (!(error instanceof Error)) return tr('Bitte erneut versuchen.')
  if (error.name === 'NotAllowedError' || error.name === 'AbortError')
    return tr('Vorgang abgebrochen oder Zeit abgelaufen.')
  if (error.name === 'InvalidStateError')
    return tr('Dieser Passwortmanager enthält bereits einen Passkey für den Monitor.')
  if (error.name === 'SecurityError' || error.name === 'NotSupportedError')
    return tr('Prüfe die lokale Adresse und das HTTPS-Zertifikat im Browser.')
  if (error.message === '401') return tr('Sitzung abgelaufen. Melde dich erneut an.')
  if (error.message === 'Failed to fetch' || error.message === 'Load failed')
    return tr('Der Monitor ist gerade nicht erreichbar.')
  return error.name === 'Error'
    ? error.message
    : tr('Passkey nicht verfügbar. Verwende dein Dashboard-Passwort.')
}
const supported = () => window.isSecureContext && browserSupportsWebAuthn()
function NamedAddress({ info, setup }: { info: Info; setup?: boolean }) {
  if (!info.origin) return null
  return (
    <a
      className="btn passkey-address"
      href={info.origin + (setup || !info.registered ? '/#einstellungen' : '/')}
    >
      <KeyRound size={17} />
      {setup
        ? tr('Passkey-Einstellungen öffnen')
        : info.registered
          ? tr('Zur Passkey-Anmeldung')
          : tr('Passkey einrichten')}{' '}
      <ArrowUpRight size={15} />
    </a>
  )
}

export function PasskeyLogin({
  signedIn,
  busy,
  waiting,
  setWaiting,
}: {
  signedIn: () => Promise<void>
  busy: boolean
  waiting: boolean
  setWaiting: (v: boolean) => void
}) {
  const [info, update] = useState<Info>()
  const [error, warn] = useState('')
  useEffect(() => {
    let active = true
    api('passkeys/info')
      .then((value) => {
        if (active) update(value)
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])
  if (!info?.origin) return null
  if (info.origin !== location.origin) return <NamedAddress info={info} />
  if (!supported())
    return <p>{tr('Passkeys sind in diesem Browser nicht verfügbar. Prüfe die HTTPS-Verbindung.')}</p>
  if (!info.registered)
    return (
      <p className="first-key">
        {tr('Nach der Anmeldung kannst du unter „Einstellungen“ einen Passkey einrichten.')}
      </p>
    )
  async function login() {
    warn('')
    setWaiting(true)
    try {
      const optionsJSON = await api('passkeys/login/options', {})
      const credential = await startAuthentication({ optionsJSON })
      await api('passkeys/login/verify', { credential })
      await signedIn()
    } catch (error) {
      warn(errorText(error))
    } finally {
      setWaiting(false)
    }
  }
  return (
    <>
      <button className="primary wide key-login" type="button" disabled={busy || waiting} onClick={login}>
        <Fingerprint />
        {waiting ? tr('Auf Bestätigung warten …') : tr('Mit Passkey anmelden')}
      </button>
      {error && <p role="alert">{error}</p>}
      <div className="key-divider">{tr('oder')}</div>
    </>
  )
}

export function PasskeySettings() {
  const [account, setAccount] = useState<Account>()
  const [remove, setRemove] = useState<Entry>()
  const [busy, wait] = useState(false)
  const [message, notify] = useState('')
  const [error, warn] = useState('')
  const [fresh, verify] = useState(false)
  const [adding, add] = useState(false)
  async function refresh() {
    const a: Account = await api('passkeys')
    setAccount(a)
    verify(!!a.fresh_until && a.fresh_until > now() + 1)
  }
  useEffect(() => {
    refresh().catch((e) => warn(errorText(e)))
  }, [])
  useEffect(() => {
    if (!account?.fresh_until || !fresh) return
    const timeout = setTimeout(
      () => verify(false),
      Math.max(0, account.fresh_until * 1000 - Date.now() - 1000),
    )
    return () => clearTimeout(timeout)
  }, [account, fresh])
  function choose(entry?: Entry) {
    setRemove(entry)
    add(false)
    warn('')
    notify('')
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const password = String(new FormData(form).get('password') ?? '')
    form.reset()
    warn('')
    notify('')
    wait(true)
    try {
      if (remove) {
        const result = await api('passkeys/remove', { id: remove.id, password })
        if (result.ended) {
          location.reload()
          return
        }
        notify(tr('Passkey entfernt. Zugehörige Sitzungen wurden beendet.'))
        setRemove(undefined)
      } else {
        const optionsJSON = await api('passkeys/register/options', { password })
        const credential = await startRegistration({ optionsJSON })
        await api('passkeys/register/verify', { credential })
        add(false)
        notify(tr('Passkey eingerichtet. Bei der nächsten Anmeldung kannst du ihn direkt auswählen.'))
      }
      await refresh()
    } catch (e) {
      warn(errorText(e))
      verify(false)
    } finally {
      wait(false)
    }
  }
  if (!account && !error) return null
  return (
    <Card name="Passkeys" cls="key-settings">
      {!account ? null : !account.origin ? (
        <p>{tr('Für Passkeys fehlt der lokale Servername.')}</p>
      ) : account.origin !== location.origin ? (
        <>
          <p>
            {tr('Passkeys verwenden die lokale Adresse')} <b>{new URL(account.origin).hostname}</b>
            {tr('. Melde dich dort einmal mit deinem Dashboard-Passwort an.')}
          </p>
          <NamedAddress info={account} setup />
        </>
      ) : (
        <>
          <p>
            {tr(
              'Ein Zugang für den gesamten Monitor. Mit einem synchronisierten Passwortmanager genügt ein Passkey für alle deine Geräte.',
            )}
          </p>
          {account.keys.map((k) => (
            <div className="saved-key" key={k.id}>
              <KeyRound size={17} />
              <div>
                <b>
                  Passkey{account.keys.length > 1 ? ' ' + k.id : ''}
                  {k.id === account.current ? tr(' · Diese Sitzung') : ''}
                </b>
                <small>
                  {tr('Erstellt am')} {moment(k.created)}
                  {k.last_used ? tr(' · Zuletzt genutzt am ') + moment(k.last_used) : ''}
                </small>
              </div>
              <button
                type="button"
                className="link"
                disabled={busy}
                onClick={() => choose(k)}
                aria-label={'Passkey ' + k.id + tr(' entfernen')}
              >
                <Trash2 />
                {tr('Entfernen')}
              </button>
            </div>
          ))}
          {!remove && !supported() ? (
            <p>{tr('Dieser Browser unterstützt hier keine Passkeys. Prüfe die HTTPS-Verbindung.')}</p>
          ) : !remove && account.registered && !adding ? (
            <button
              className="link mt-3"
              onClick={() => {
                choose()
                add(true)
              }}
            >
              {tr('Weiteren Passkey hinzufügen')}
            </button>
          ) : (
            <form className="key-action" key={remove?.id ?? 'add'} onSubmit={submit}>
              {remove && (
                <p>
                  {tr('Passkey vom')} {moment(remove.created)}
                  {tr(
                    ' entfernen? Alle damit gestarteten Sitzungen enden. Der Eintrag im Passwortmanager bleibt erhalten.',
                  )}
                </p>
              )}
              {(remove || !fresh) && (
                <label>
                  {tr('Dashboard-Passwort bestätigen')}
                  <input
                    required
                    name="password"
                    autoComplete="current-password"
                    type="password"
                    disabled={busy}
                  />
                </label>
              )}
              <div className="tools">
                <button type="submit" className={remove ? 'danger' : 'primary'} disabled={busy}>
                  {remove ? <Trash2 /> : <Fingerprint />}
                  {busy
                    ? tr('Bestätigung läuft …')
                    : remove
                      ? tr('Passkey entfernen')
                      : account.registered
                        ? tr('Weiteren Passkey hinzufügen')
                        : tr('Passkey einrichten')}
                </button>
                {(remove || adding) && (
                  <button type="button" disabled={busy} onClick={() => choose()}>
                    {tr('Abbrechen')}
                  </button>
                )}
              </div>
            </form>
          )}
        </>
      )}
      {error && <p role="alert">{error}</p>}
      {message && <p role="status">{message}</p>}
    </Card>
  )
}
