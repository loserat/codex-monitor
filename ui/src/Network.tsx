import { useEffect, useState, type FormEvent } from 'react'
import {
  ArrowUpRight,
  Check,
  CircleCheck,
  Copy,
  Fingerprint,
  Laptop,
  LockKeyhole,
  Monitor,
  Network as Lan,
  RefreshCw,
  ShieldCheck,
  Wifi,
} from 'lucide-react'
import { api } from './data'
import { Card } from './charts'
import './network.css'

type Mode = 'local' | 'list' | 'lan'
type Policy = { mode: Mode; allow: string[]; port: number; revision: string }
type State = {
  managed: boolean
  online: boolean
  fallback: boolean
  hostname: string | null
  address: string | null
  base: number
  subnet: string
  active: Policy | null
}
const choices = [
  { id: 'local', title: 'Nur Server', info: 'Nur auf dem Mac mini', icon: Monitor },
  { id: 'list', title: 'Ausgewählte Geräte', info: 'Nach IP-Adresse', icon: Laptop },
  { id: 'lan', title: 'Heimnetz', info: '', icon: Wifi },
] as const
const url = (host: string, port: number) => 'https://' + host + (port === 443 ? '' : ':' + port)
const tokens = (s: string) => [...new Set(s.split(/[\s,;]+/).filter(Boolean))]
const errorText = (e: unknown) => {
  if (e instanceof Error && e.message === '401') return 'Die Sitzung ist abgelaufen. Bitte erneut anmelden.'
  return e instanceof Error && !(e instanceof TypeError)
    ? e.message
    : 'Verbindung unterbrochen. Prüfe den Stand auf dem Mac mini.'
}
function Address({ link, named }: { link: string; named: boolean }) {
  const [copied, mark] = useState(false)
  const [failed, fail] = useState(false)
  const Icon = named ? Fingerprint : Lan
  useEffect(() => {
    if (copied) {
      const timer = setTimeout(() => mark(false), 2400)
      return () => clearTimeout(timer)
    }
  }, [copied])
  async function copy() {
    try {
      await navigator.clipboard.writeText(link)
      mark(true)
      fail(false)
    } catch {
      fail(true)
    }
  }
  return (
    <div className="network-address">
      <Icon size={20} />
      <div>
        <small>{named ? 'Lokaler Name · Passkey & Passwort' : 'IP-Adresse · Passwort'}</small>
        <a href={link} target="_blank" rel="noreferrer">
          {link}
          <ArrowUpRight size={14} />
        </a>
        {failed && <small role="alert">Zum Kopieren die Adresse markieren.</small>}
      </div>
      <button
        className="link"
        aria-label={(named ? 'Servername' : 'IP-Adresse') + ' kopieren'}
        onClick={copy}
        title="Adresse kopieren"
      >
        {copied ? <Check size={16} /> : <Copy size={16} />}{' '}
        <span aria-live="polite">{copied ? 'Kopiert' : 'Kopieren'}</span>
      </button>
    </div>
  )
}

function Editor({ info, update }: { info: State & { active: Policy }; update: (s: State) => void }) {
  const { active, subnet, base, address } = info
  const [mode, choose] = useState(active.mode)
  const [allow, edit] = useState(active.allow.join(', '))
  const [port, setPort] = useState(String(active.port))
  const [busy, wait] = useState(false)
  const [error, warn] = useState('')
  const clients = tokens(allow)
  const normalized = mode === 'list' ? clients : active.allow
  const changed =
    mode !== active.mode || Number(port) !== active.port || normalized.join(',') !== active.allow.join(',')
  const portChange = Number(port) !== active.port
  const invalid = mode === 'list' && (!clients.length || clients.length > 32)
  const origin = address ? url(address, base) : ''
  function cancel() {
    choose(active.mode)
    edit(active.allow.join(', '))
    setPort(String(active.port))
    warn('')
  }
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = e.currentTarget
    const secret = form.elements.namedItem('password') as HTMLInputElement
    const password = secret.value
    secret.value = ''
    warn('')
    wait(true)
    try {
      const result: State = await api('network', {
        mode,
        port: Number(port),
        allow: normalized,
        password,
        revision: active.revision,
      })
      update(result)
    } catch (e) {
      warn(errorText(e))
    } finally {
      wait(false)
    }
  }
  return (
    <Card name="Zugriff festlegen" cls="network-editor">
      <form onSubmit={save} onChange={() => warn('')}>
        <fieldset disabled={busy || !info.online}>
          <legend className="sr-only">Zulässige Verbindungen</legend>
          <div className="network-choices">
            {choices.map(({ id, title, info: detail, icon: Icon }) => (
              <label key={id} className={id === mode ? 'picked' : ''}>
                <Icon size={20} />
                <span>
                  <b>{title}</b>
                  <small>{detail || subnet}</small>
                </span>
                <input
                  type="radio"
                  name="scope"
                  value={id}
                  checked={id === mode}
                  onChange={() => choose(id)}
                />
              </label>
            ))}
          </div>
          {mode === 'list' && (
            <label className="network-list">
              Zugelassene IPv4-Adressen
              <textarea
                value={allow}
                rows={2}
                placeholder="Adressen mit Komma oder Zeilenumbruch trennen"
                maxLength={700}
                onChange={(e) => edit(e.target.value)}
              />
              <small>
                1 bis 32 Adressen aus {subnet}. Der Mac mini hat immer Zugriff. Für andere Geräte möglichst
                feste IP-Adressen verwenden.
              </small>
            </label>
          )}
          <div className="network-port">
            <label htmlFor="access-port">
              HTTPS-Port<small>Gilt für den lokalen Namen und die IP-Adresse.</small>
            </label>
            <div>
              {port !== String(base) && (
                <button type="button" className="link" onClick={() => setPort(String(base))}>
                  Standard · {base}
                </button>
              )}
              <input
                id="access-port"
                type="number"
                min={1024}
                max={65535}
                value={port}
                required
                inputMode="numeric"
                onChange={(e) => setPort(e.target.value)}
              />
            </div>
          </div>
          {changed ? (
            <div className="network-confirm">
              <div className="network-warning">
                <b>
                  {mode === 'local'
                    ? 'Zugriff nur auf dem Mac mini'
                    : mode === 'list'
                      ? 'Zugriff nur für die gewählten IP-Adressen und den Server'
                      : 'Alle Geräte im Heimnetz können die Anmeldung öffnen.'}
                </b>
                {mode !== 'lan' && (
                  <p>Ausgeschlossene Geräte verlieren die Verbindung. Das betrifft auch ihre Datensammler.</p>
                )}
                {portChange && (
                  <p>
                    {address &&
                      Number(port) >= 1024 &&
                      Number(port) <= 65535 &&
                      Number.isInteger(Number(port)) && (
                        <>
                          Neue Adresse <b>{url(address, Number(port))}</b>.{' '}
                        </>
                      )}
                    Nach dem Wechsel die neue Adresse öffnen und den Port auf weiteren Datensammlern anpassen.
                  </p>
                )}
                <p>
                  Auf dem Mac mini bleibt <b>{origin}</b> erreichbar.
                </p>
              </div>
              <div className="network-save">
                <label>
                  Dashboard-Passwort
                  <input
                    type="password"
                    autoComplete="current-password"
                    name="password"
                    required
                    maxLength={512}
                  />
                </label>
                <div className="tools">
                  <button type="button" onClick={cancel}>
                    Verwerfen
                  </button>
                  <button className="primary" type="submit" disabled={invalid || busy}>
                    {busy ? 'Wird geprüft …' : 'Änderungen übernehmen'}
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <p className="network-hint">
              <LockKeyhole size={15} /> Anmeldung und HTTPS bleiben bei jeder Auswahl erforderlich.
            </p>
          )}
        </fieldset>
        {error && <p role="alert">{error}</p>}
      </form>
    </Card>
  )
}

export function Network({ fingerprint }: { fingerprint: string | null }) {
  const [info, set] = useState<State>()
  const [error, warn] = useState('')
  const [busy, wait] = useState(true)
  const [message, tell] = useState('')
  async function check() {
    wait(true)
    warn('')
    tell('')
    const start = performance.now()
    try {
      const next: State = await api('network')
      set(next)
      tell('Server antwortet über ' + location.host + ' · ' + Math.round(performance.now() - start) + ' ms')
    } catch (e) {
      warn(errorText(e))
    } finally {
      wait(false)
    }
  }
  useEffect(() => {
    check()
  }, [])
  const port = info?.active?.port ?? info?.base ?? Number(location.port)
  const mode = choices.find((c) => c.id === info?.active?.mode)
  const ready = !!info && (!info.managed || info.online) && !error
  return (
    <div className="network">
      <Card
        name="Netzwerk"
        cls="network-card"
        action={
          <span className={'network-state' + (ready ? ' ready' : '')}>
            <i />
            {busy ? 'Prüfung …' : ready ? (mode?.title ?? 'Verbunden') : 'Bitte prüfen'}
          </span>
        }
      >
        {info?.hostname && <Address key={url(info.hostname, port)} link={url(info.hostname, port)} named />}
        {info?.address && (
          <Address key={url(info.address, port)} link={url(info.address, port)} named={false} />
        )}
        <div className="network-check">
          <span role="status">
            {!error && message && (
              <>
                <CircleCheck size={15} />
                {message}
              </>
            )}
          </span>
          <button type="button" disabled={busy} className="link" onClick={check}>
            <RefreshCw size={15} />
            Verbindung prüfen
          </button>
        </div>
        {error && <p role="alert">{error}</p>}
        {info?.fallback && (
          <p role="alert">
            Die gespeicherte Freigabe konnte nicht geladen werden. Der Zugriff ist auf den Server beschränkt.
          </p>
        )}
        {info?.managed && !info.online && (
          <p role="alert">
            Die Weiterleitung antwortet nicht. Die zuletzt gemeldete Einstellung ist derzeit nicht bestätigt.
          </p>
        )}
      </Card>
      {info?.active && (
        <Editor
          key={info.active.revision}
          info={{ ...info, active: info.active }}
          update={(s) => {
            set(s)
            warn('')
            tell('Freigabe übernommen · Port ' + s.active?.port)
          }}
        />
      )}
      {info && !info.managed && (
        <Card name="Zugriff">
          <p>
            Diese Installation verwaltet die Freigabe direkt am Server. Die Steuerung im Browser benötigt die
            lokale macOS-Weiterleitung.
          </p>
        </Card>
      )}
      {info && (
        <details className="network-details">
          <summary>
            <ShieldCheck size={17} />
            Verbindungsdetails
          </summary>
          <p>
            Diese Sitzung läuft über <b>{location.origin}</b>. Die Prüfung misst die Verbindung dieses
            Browsers zum Monitor.
          </p>
          <p>
            Lokales Netz <b>{info.subnet}</b> · Basisport <b>{info.base}</b>
          </p>
          <p>
            Der Servername ist an das HTTPS-Zertifikat und die Passkeys gebunden. Vor der Einrichtung auf
            weiteren Geräten den SHA-256-Fingerabdruck der lokalen Zertifizierungsstelle direkt am Server
            prüfen.
          </p>
          {fingerprint && (
            <p>
              <code>{fingerprint}</code>
            </p>
          )}
          <a className="link" href="/ca.crt" download>
            Öffentliches CA-Zertifikat laden
          </a>
        </details>
      )}
    </div>
  )
}
