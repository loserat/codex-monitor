import { tr } from './i18n'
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
  { id: 'local', title: tr('Nur Server'), info: tr('Nur auf dem Mac mini'), icon: Monitor },
  { id: 'list', title: tr('Ausgewählte Geräte'), info: tr('Nach IP-Adresse'), icon: Laptop },
  { id: 'lan', title: tr('Heimnetz'), info: '', icon: Wifi },
] as const
const url = (host: string, port: number) => 'https://' + host + (port === 443 ? '' : ':' + port)
const tokens = (s: string) => [...new Set(s.split(/[\s,;]+/).filter(Boolean))]
const errorText = (e: unknown) => {
  if (e instanceof Error && e.message === '401')
    return tr('Die Sitzung ist abgelaufen. Bitte erneut anmelden.')
  return e instanceof Error && !(e instanceof TypeError)
    ? e.message
    : tr('Verbindung unterbrochen. Prüfe den Stand auf dem Mac mini.')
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
        <small>{named ? tr('Lokaler Name · Passkey & Passwort') : tr('IP-Adresse · Passwort')}</small>
        <a href={link} target="_blank" rel="noreferrer">
          {link}
          <ArrowUpRight size={14} />
        </a>
        {failed && <small role="alert">{tr('Zum Kopieren die Adresse markieren.')}</small>}
      </div>
      <button
        className="link"
        aria-label={(named ? tr('Servername') : tr('IP-Adresse')) + tr(' kopieren')}
        onClick={copy}
        title={tr('Adresse kopieren')}
      >
        {copied ? <Check size={16} /> : <Copy size={16} />}{' '}
        <span aria-live="polite">{copied ? tr('Kopiert') : tr('Kopieren')}</span>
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
    <Card name={tr('Zugriff festlegen')} cls="network-editor">
      <form onSubmit={save} onChange={() => warn('')}>
        <fieldset disabled={busy || !info.online}>
          <legend className="sr-only">{tr('Zulässige Verbindungen')}</legend>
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
              {tr('Zugelassene IPv4-Adressen')}
              <textarea
                value={allow}
                rows={2}
                placeholder={tr('Adressen mit Komma oder Zeilenumbruch trennen')}
                maxLength={700}
                onChange={(e) => edit(e.target.value)}
              />
              <small>
                {tr('1 bis 32 Adressen aus')} {subnet}
                {tr(
                  '. Der Mac mini hat immer Zugriff. Für andere Geräte möglichst feste IP-Adressen verwenden.',
                )}
              </small>
            </label>
          )}
          <div className="network-port">
            <label htmlFor="access-port">
              {tr('HTTPS-Port')}
              <small>{tr('Gilt für den lokalen Namen und die IP-Adresse.')}</small>
            </label>
            <div>
              {port !== String(base) && (
                <button type="button" className="link" onClick={() => setPort(String(base))}>
                  {tr('Standard ·')} {base}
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
                    ? tr('Zugriff nur auf dem Mac mini')
                    : mode === 'list'
                      ? tr('Zugriff nur für die gewählten IP-Adressen und den Server')
                      : tr('Alle Geräte im Heimnetz können die Anmeldung öffnen.')}
                </b>
                {mode !== 'lan' && (
                  <p>
                    {tr(
                      'Ausgeschlossene Geräte verlieren die Verbindung. Das betrifft auch ihre Datensammler.',
                    )}
                  </p>
                )}
                {portChange && (
                  <p>
                    {address &&
                      Number(port) >= 1024 &&
                      Number(port) <= 65535 &&
                      Number.isInteger(Number(port)) && (
                        <>
                          {tr('Neue Adresse')} <b>{url(address, Number(port))}</b>.{' '}
                        </>
                      )}
                    {tr(
                      'Nach dem Wechsel die neue Adresse öffnen und den Port auf weiteren Datensammlern anpassen.',
                    )}
                  </p>
                )}
                <p>
                  {tr('Auf dem Mac mini bleibt')} <b>{origin}</b> {tr('erreichbar.')}
                </p>
              </div>
              <div className="network-save">
                <label>
                  {tr('Dashboard-Passwort')}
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
                    {tr('Verwerfen')}
                  </button>
                  <button className="primary" type="submit" disabled={invalid || busy}>
                    {busy ? tr('Wird geprüft …') : tr('Änderungen übernehmen')}
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <p className="network-hint">
              <LockKeyhole size={15} /> {tr('Anmeldung und HTTPS bleiben bei jeder Auswahl erforderlich.')}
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
      tell(
        tr('Server antwortet über ') + location.host + ' · ' + Math.round(performance.now() - start) + ' ms',
      )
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
        name={tr('Netzwerk')}
        cls="network-card"
        action={
          <span className={'network-state' + (ready ? ' ready' : '')}>
            <i />
            {busy ? tr('Prüfung …') : ready ? (mode?.title ?? tr('Verbunden')) : tr('Bitte prüfen')}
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
            {tr('Verbindung prüfen')}
          </button>
        </div>
        {error && <p role="alert">{error}</p>}
        {info?.fallback && (
          <p role="alert">
            {tr(
              'Die gespeicherte Freigabe konnte nicht geladen werden. Der Zugriff ist auf den Server beschränkt.',
            )}
          </p>
        )}
        {info?.managed && !info.online && (
          <p role="alert">
            {tr(
              'Die Weiterleitung antwortet nicht. Die zuletzt gemeldete Einstellung ist derzeit nicht bestätigt.',
            )}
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
            tell(tr('Freigabe übernommen · Port ') + s.active?.port)
          }}
        />
      )}
      {info && !info.managed && (
        <Card name={tr('Zugriff')}>
          <p>
            {tr(
              'Diese Installation verwaltet die Freigabe direkt am Server. Die Steuerung im Browser benötigt die lokale macOS-Weiterleitung.',
            )}
          </p>
        </Card>
      )}
      {info && (
        <details className="network-details">
          <summary>
            <ShieldCheck size={17} />
            {tr('Verbindungsdetails')}
          </summary>
          <p>
            {tr('Diese Sitzung läuft über')} <b>{location.origin}</b>
            {tr('. Die Prüfung misst die Verbindung dieses Browsers zum Monitor.')}
          </p>
          <p>
            {tr('Lokales Netz')} <b>{info.subnet}</b> {tr('· Basisport')} <b>{info.base}</b>
          </p>
          <p>
            {tr(
              'Der Servername ist an das HTTPS-Zertifikat und die Passkeys gebunden. Vor der Einrichtung auf weiteren Geräten den SHA-256-Fingerabdruck der lokalen Zertifizierungsstelle direkt am Server prüfen.',
            )}
          </p>
          {fingerprint && (
            <p>
              <code>{fingerprint}</code>
            </p>
          )}
          <a className="link" href="/ca.crt" download>
            {tr('Öffentliches CA-Zertifikat laden')}
          </a>
        </details>
      )}
    </div>
  )
}
