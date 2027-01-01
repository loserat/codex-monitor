import { LanguageSwitch } from './LanguageSwitch'
import { modelName, tr, locale, known } from './i18n'
import { ThemeGallery, type Appearance } from './Themes'
import { Choices, Suggest } from './Choices'
import { setMotion } from './motion'
import { PasskeySettings } from './Passkeys'
import { CostSummary } from './CostSummary'
import { Network } from './Network'
import { Integrations } from './Integrations'
import './preferences.css'
import { useEffect, useState, type FormEvent } from 'react'
import {
  Bell,
  Bot,
  Check,
  Copy,
  Database,
  Download,
  KeyRound,
  LogOut,
  Monitor,
  Wifi,
  FolderClosed,
  Plus,
  Trash2,
} from 'lucide-react'
import {
  type Data,
  type Settings,
  type Usage,
  day,
  date,
  fmt,
  money,
  moment,
  now,
  sum,
  toggle,
  notices,
} from './data'
import { Card, Empty, Trend, Bars, Countdown } from './charts'
import { Facts, type Save } from './browse'
import { DeviceIcon } from './Sources'

const categories: Record<string, string> = {
  monthly: tr('Monatsabo'),
  yearly: tr('Jahresabo'),
  api: tr('API-Rechnung'),
  credits: tr('Zusatzcredits'),
  other: tr('Sonstige Kosten'),
}
const lists = { prices: tr('Modellpreise'), rates: tr('Wechselkurse'), bookings: tr('Rechnungen & Abos') }
type List = keyof typeof lists
type Entry = Settings[List][number]
const priceFields = {
  input: tr('Eingabe'),
  cached: 'Cache',
  write: tr('Cache Write (optional)'),
  output: tr('Ausgabe'),
}
function describe(entry: Entry) {
  if ('model' in entry)
    return (
      <>
        <b>{entry.model}</b>
        <p>
          {Object.entries(priceFields)
            .map(
              ([k, label]) =>
                label.split(' (')[0] +
                ' ' +
                money(entry[k as keyof typeof priceFields] ?? null, entry.currency),
            )
            .join(' · ')}
        </p>
      </>
    )
  if ('label' in entry)
    return (
      <>
        <b>{entry.label}</b>
        <p>
          {categories[entry.kind]} · {money(entry.amount, entry.currency)}
        </p>
      </>
    )
  return <b>1 USD = {entry.eur_per_usd.toLocaleString(locale, { maximumFractionDigits: 8 })} EUR</b>
}
function Ledger({ data, save }: { data: Data; save: Save }) {
  const [list, switchList] = useState<List>('prices')
  const [editing, edit] = useState<number | null>(null)
  const [error, warn] = useState('')
  const entries = data.settings[list],
    item = editing != null ? entries[editing] : null
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    const values = Object.fromEntries(
      [...form.entries()]
        .filter(([, v]) => v !== '')
        .map(([k, v]) => [
          k,
          k in priceFields || k === 'amount' || k === 'eur_per_usd' ? Number(v) : String(v).trim(),
        ]),
    )
    const rest = entries.filter((_, i) => i !== editing)
    if (
      list !== 'bookings' &&
      rest.some((r) => r.date === values.date && (!('model' in r) || r.model === values.model))
    ) {
      warn(tr('Ein Eintrag mit diesem Gültigkeitsdatum existiert bereits. Bitte bearbeite ihn direkt.'))
      return
    }
    if (await save({ [list]: [...rest, values] })) {
      edit(null)
      warn('')
    }
  }
  const price = item && 'model' in item ? item : null
  const booking = item && 'kind' in item ? item : null
  return (
    <Card
      name={tr('Eigene Einträge')}
      action={
        <Choices
          label={tr('Kostenbereich')}
          value={list}
          options={Object.entries(lists)}
          onChange={(value) => {
            if (value === list) return
            switchList(value as List)
            edit(null)
            warn('')
          }}
        />
      }
    >
      {list === 'prices' ? (
        <p>
          {tr(
            'Eigene Preise je Million Tokens ersetzen ab dem gewählten Datum den Standardtarif für den exakten Modellnamen. Sie gelten für alle Kontextlängen.',
          )}
        </p>
      ) : list === 'rates' ? (
        <p>{tr('Der letzte zum Messtag gültige Kurs rechnet Vergleichswerte in die zweite Währung um.')}</p>
      ) : (
        <p>
          {tr(
            'Jede tatsächlich gezahlte Rechnung einmal erfassen. Abos werden nicht automatisch fortgeschrieben. Alle Einträge bleiben unabhängig vom Zeitraum sichtbar.',
          )}
        </p>
      )}
      {editing === null ? (
        <button className="primary mt-3" onClick={() => edit(-1)}>
          <Plus />
          {tr('Eintrag hinzufügen')}
        </button>
      ) : (
        <form className="editor ledger-editor" key={editing} onSubmit={submit}>
          <label>
            {list === 'bookings' ? tr('Rechnungsdatum') : tr('Gültig ab')}
            <input type="date" name="date" defaultValue={item?.date || day()} required />
          </label>
          {list !== 'rates' && (
            <div className="ledger-choice">
              <span>{tr('Währung')}</span>
              <Choices
                label={tr('Währung')}
                name="currency"
                defaultValue={item && 'currency' in item ? item.currency : 'USD'}
                options={[
                  ['EUR', 'EUR'],
                  ['USD', 'USD'],
                ]}
              />
            </div>
          )}
          {list === 'prices' ? (
            <>
              <div className="ledger-wide">
                <Suggest
                  label={tr('Modell')}
                  name="model"
                  defaultValue={price?.model}
                  required
                  options={[...new Set(data.events.flatMap((r) => (r.model ? [r.model] : [])))]}
                />
              </div>
              {Object.entries(priceFields).map(([k, label]) => (
                <label key={k}>
                  {label}
                  <input
                    type="number"
                    step="any"
                    min="0"
                    name={k}
                    required={k !== 'write'}
                    defaultValue={price?.[k as keyof typeof priceFields]}
                  />
                </label>
              ))}
            </>
          ) : list === 'rates' ? (
            <label>
              {tr('EUR pro USD')}
              <input
                name="eur_per_usd"
                type="number"
                step="any"
                min="0.00000001"
                required
                defaultValue={item && 'eur_per_usd' in item ? item.eur_per_usd : undefined}
              />
            </label>
          ) : (
            <>
              <div className="ledger-choice ledger-wide">
                <span>{tr('Kategorie')}</span>
                <Choices
                  label={tr('Kategorie')}
                  name="kind"
                  defaultValue={booking?.kind ?? 'monthly'}
                  options={Object.entries(categories)}
                />
              </div>
              <label>
                {tr('Bezeichnung')}
                <input name="label" required defaultValue={booking?.label} />
              </label>
              <label>
                {tr('Betrag')}
                <input
                  name="amount"
                  type="number"
                  min="0"
                  step="any"
                  required
                  defaultValue={booking?.amount}
                />
              </label>
            </>
          )}
          {error && <p role="alert">{error}</p>}
          <div className="tools">
            <button className="primary">{tr('Speichern')}</button>
            <button
              type="button"
              onClick={() => {
                edit(null)
                warn('')
              }}
            >
              {tr('Abbrechen')}
            </button>
          </div>
        </form>
      )}
      {!entries.length && editing === null && <Empty>{tr('Noch keine Einträge')}</Empty>}
      {entries
        .map((r, i) => ({ r, i }))
        .sort((a, b) => b.r.date.localeCompare(a.r.date))
        .map(({ r, i }) => (
          <div className="row listline" key={i}>
            <div className="grow">
              <small>{date(r.date)}</small>
              <div>{describe(r)}</div>
            </div>
            <button disabled={editing != null} onClick={() => edit(i)}>
              {tr('Ändern')}
            </button>
            <button
              disabled={editing != null}
              aria-label={tr('Eintrag löschen')}
              className="icon danger"
              onClick={() =>
                confirm(tr('Eintrag dauerhaft löschen?')) &&
                save({ [list]: entries.filter((_, j) => j !== i) })
              }
            >
              <Trash2 />
            </button>
          </div>
        ))}
    </Card>
  )
}
export function Costs({
  rows,
  data,
  save,
  period,
  selected,
  choose,
}: {
  selected: number
  choose: (i: number) => void
  rows: Usage[]
  data: Data
  save: Save
  period: string[]
}) {
  const [currency, set] = useState<'eur' | 'usd'>('eur')
  const measured = rows.filter((r) => r[currency] != null)
  const invoices = data.settings.bookings.filter(
    (b) => (!period[0] || b.date >= period[0]) && b.date <= period[1],
  )
  const actual = Object.entries(categories).flatMap(([k, v]) =>
    ['EUR', 'USD'].flatMap((c) => {
      const entries = invoices.filter((b) => b.kind === k && b.currency === c)
      return entries.length
        ? [
            [
              v + ' · ' + c,
              money(
                entries.reduce((x, b) => x + b.amount, 0),
                c,
              ),
            ] as [string, string],
          ]
        : []
    }),
  )
  return (
    <>
      <CostSummary
        data={data}
        rows={rows}
        selected={selected}
        choose={choose}
        currency={currency}
        setCurrency={set}
      />
      {actual.length > 0 && (
        <Card name={tr('Gebuchte Beträge · gesamtes Konto')}>
          <Facts items={actual} />
        </Card>
      )}
      {!!measured.length && (
        <>
          <Trend key={currency} initial={currency} rows={rows} period={period} />
          <div className="grid2">
            <Bars
              rows={measured}
              name={tr('API-Schätzung nach Modell')}
              by={(r) => modelName(r.model || tr('Unbekannt'))}
              field={currency}
            />
            <Bars
              rows={measured}
              name={tr('API-Schätzung nach Projekt')}
              by={(r) => r.project}
              field={currency}
            />
          </div>
        </>
      )}
      <Ledger data={data} save={save} />
    </>
  )
}
function CollectorCommand({ data }: { data: Data }) {
  const [os, choose] = useState('unix')
  const [state, status] = useState('')
  const url = data.collector_origin
  const pin = data.ca_sha256?.replaceAll(':', '')
  if (!url || !/^https:\/\/[0-9.]+:[0-9]{1,5}$/.test(url) || !pin || !/^[a-fA-F0-9]{64}$/.test(pin))
    return <p>{tr('Serveradresse oder Fingerabdruck fehlt. Bitte die Konfiguration prüfen.')}</p>
  const windows = os === 'windows'
  const command =
    (windows ? 'curl.exe' : 'curl') +
    ' -fsSL https://raw.githubusercontent.com/loserat/codex-monitor/main/install.py | ' +
    (windows ? 'py -3' : 'python3') +
    ' -I - --collector ' +
    url +
    ' --fingerprint ' +
    pin +
    ' --auto'
  const local = url.startsWith('https://127.')
  return (
    <>
      <b>{tr('Installationsbefehl')}</b>
      <p>
        {local
          ? tr('Nur auf diesem Rechner erreichbar. Für weitere Geräte ist eine LAN-Adresse nötig.')
          : tr('Auf dem neuen Rechner mit Python ab 3.11 ausführen. Docker ist dort nicht nötig.')}
      </p>
      <Choices
        label={tr('Zielsystem')}
        options={[
          ['unix', 'Mac / Linux'],
          ['windows', 'Windows'],
        ]}
        value={os}
        onChange={(v) => {
          choose(v)
          status('')
        }}
      />
      <button
        className="collector-copy"
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(command)
            status('ok')
          } catch {
            status('manual')
          }
        }}
      >
        {state === 'ok' ? <Check /> : <Copy />}
        {state === 'ok' ? tr('Befehl kopiert') : tr('Befehl kopieren')}
      </button>
      <details open={state === 'manual' || undefined}>
        <summary>{tr('Befehl anzeigen')}</summary>
        <code>{command}</code>
      </details>
    </>
  )
}

export function Devices({
  data,
  run,
  viewProjects,
}: {
  data: Data
  run: Run
  viewProjects: (id: string) => void
}) {
  const [code, set] = useState<{ code: string; expires: number } | null>(null)
  const [copied, copy] = useState(false)
  const [copyError, failed] = useState(false)
  const [before, remember] = useState<string[]>([])
  const added = code && data.devices.find((d) => !before.includes(d.id))
  return (
    <>
      {data.devices.length > 0 && (
        <div className="grid2 devices">
          {data.devices.map((d) => (
            <Card name={d.name} key={d.id} action={<DeviceIcon device={d} />}>
              <div className="device-time">
                <i className={'dot ' + (!d.revoked && d.last && now() - d.last < 300 ? 'good' : 'idle')} />
                {d.revoked
                  ? tr('Gesperrt')
                  : d.last
                    ? tr('Letzter Sync · ') + moment(d.last)
                    : tr('Warte auf ersten Import')}
              </div>
              <div className="device-numbers">
                <span>
                  <b>{d.stats.projects}</b>
                  {d.stats.projects === 1 ? tr('Projekt') : tr('Projekte')}
                </span>
                <span>
                  <b>{d.stats.chats}</b>
                  {d.stats.chats === 1 ? tr('Chat') : tr('Chats')}
                </span>
                <span>
                  <b>{fmt(d.stats.today, true)}</b>
                  {tr('Tokens heute')}
                </span>
              </div>
              <div className="device-actions">
                <button className="link" onClick={() => viewProjects(d.id)}>
                  <FolderClosed size={15} /> {tr('Projekte ansehen')}
                </button>
                <details>
                  <summary>{tr('Sync-Details')}</summary>
                  <Facts
                    items={Object.entries(d.quality || {}).map(([k, v]) => [
                      known(k),
                      k === 'Live' ? moment(v) : fmt(v),
                    ])}
                  />
                  {!d.revoked && (
                    <button
                      className="danger mt-4"
                      onClick={() =>
                        confirm(tr('Gerätezugang für ') + d.name + tr(' widerrufen?')) &&
                        run('revoke', { id: d.id })
                      }
                    >
                      {tr('Zugang widerrufen')}
                    </button>
                  )}
                </details>
              </div>
            </Card>
          ))}
        </div>
      )}
      <Card name={tr('Rechner verbinden')} cls="connect-device">
        <p>
          {tr(
            'Verwende dasselbe Codex-Konto auf allen Geräten. Der Befehl lädt den Collector von GitHub und richtet den automatischen Abgleich für dein Benutzerkonto ein.',
          )}
        </p>
        <ol>
          <li>
            <div>
              <CollectorCommand data={data} />
            </div>
          </li>
          <li>
            <div>
              <b>{tr('Verbindung prüfen')}</b>
              <p>
                {tr(
                  'Im Terminal oder in PowerShell ausführen. Der Collector prüft das Zertifikat anhand dieses Fingerabdrucks.',
                )}
              </p>
              <strong>{data.collector_origin || location.origin}</strong>
              <small>CA · SHA-256</small>
              <code>{data.ca_sha256 || tr('Fingerabdruck nicht verfügbar')}</code>
            </div>
          </li>
          <li>
            <div>
              <b>{tr('Einmalig koppeln')}</b>
              <p>
                {tr(
                  'Erzeuge den Code und gib ihn im Terminal ein. Er gilt zehn Minuten für eine Kopplung. Den letzten Kontakt siehst du oben.',
                )}
              </p>
              {added ? (
                <strong role="status">
                  {added.name} {tr('verbunden')}
                </strong>
              ) : (
                <div className="tools">
                  <button
                    className="primary"
                    onClick={async () => {
                      const v = await run('code')
                      if (v) {
                        set(v)
                        remember(data.devices.map((d) => d.id))
                        copy(false)
                        failed(false)
                      }
                    }}
                  >
                    <KeyRound />
                    {code ? tr('Neuer Code') : tr('Einrichtungscode erzeugen')}
                  </button>
                  {code && code.expires > now() && (
                    <>
                      <button
                        aria-label={tr('Code kopieren')}
                        onClick={async () => {
                          try {
                            await navigator.clipboard.writeText(code.code)
                            copy(true)
                            failed(false)
                          } catch {
                            failed(true)
                          }
                        }}
                      >
                        <b>{code.code}</b>
                        {copied ? <Check /> : <Copy />}
                      </button>
                      <span>
                        {tr('Gültig für')} <Countdown reset={code.expires} />
                      </span>
                      {copyError && <small>{tr('Bitte den Code von Hand eingeben.')}</small>}
                    </>
                  )}
                </div>
              )}
            </div>
          </li>
        </ol>
        <details>
          <summary>{tr('Alternatives macOS-Paket und Datenschutz')}</summary>
          <p>
            {tr(
              'Auf dem Mac kannst du alternativ das ZIP entpacken und „MacBook einrichten.command“ öffnen. Der Collector überträgt Verbrauchswerte und Projektmetadaten. Chattexte und Quellcode bleiben auf dem jeweiligen Gerät.',
            )}
          </p>
          <a href="/collector.zip" className="link" download>
            <Download size={16} />
            {tr('Einrichtung für macOS')}
          </a>
          {' · '}
          <a className="link" href="/ca.crt" download>
            {tr('CA-Zertifikat laden')}
          </a>
        </details>
      </Card>
    </>
  )
}
export type Run = (path: string, args?: object) => Promise<any>

const preferencePages = [
  { id: 'netzwerk', title: tr('Netzwerk'), icon: Wifi },
  { id: 'agenten', title: tr('Agenten'), icon: Bot },
  { id: 'anmeldung', title: tr('Anmeldung'), icon: KeyRound },
  { id: 'darstellung', title: tr('Darstellung'), icon: Monitor },
  { id: 'hinweise', title: tr('Hinweise'), icon: Bell },
  { id: 'datensicherung', title: tr('Datensicherung'), icon: Database },
]

// The passkey setup link opens the named host at the original settings URL.
const defaultPreference = location.hostname.endsWith('.local') ? 'anmeldung' : 'netzwerk'

function preferenceFromURL() {
  const match = preferencePages.find(({ id }) => location.hash === '#einstellungen/' + id)
  return match?.id ?? defaultPreference
}

export function Preferences({
  data,
  save,
  run,
  appearance,
}: {
  data: Data
  save: Save
  run: Run
  appearance: Appearance
}) {
  const [requested, setActive] = useState(preferenceFromURL)
  const pages = preferencePages.filter(({ id }) => id !== 'agenten' || data.local)
  const active = requested === 'agenten' && !data.local ? defaultPreference : requested
  const [backupStatus, setBackupStatus] = useState('')
  const [savingBackup, setSavingBackup] = useState(false)
  const [savingNotices, setSavingNotices] = useState(false)
  const s = data.settings

  useEffect(() => {
    const onHashChange = () => setActive(preferenceFromURL())
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  async function backup() {
    setSavingBackup(true)
    setBackupStatus(tr('Sicherung läuft …'))
    try {
      const confirmed = await run('backup')
      setBackupStatus(
        confirmed ? tr('Sicherung auf dem Server bestätigt.') : tr('Sicherung nicht bestätigt.'),
      )
    } finally {
      setSavingBackup(false)
    }
  }

  async function changeNotice(key: string) {
    setSavingNotices(true)
    try {
      await save({ disabled: toggle(s.disabled, key) })
    } finally {
      setSavingNotices(false)
    }
  }

  return (
    <div className="preferences">
      <nav
        className="preferences-nav"
        data-integrations={data.local ? 'true' : undefined}
        aria-label={tr('Einstellungsbereiche')}
      >
        {pages.map(({ id, title, icon: Icon }) => (
          <a key={id} href={'#einstellungen/' + id} aria-current={active === id ? 'page' : undefined}>
            <Icon size={17} aria-hidden="true" />
            {title}
          </a>
        ))}
        <button type="button" onClick={() => run('logout')}>
          <LogOut size={17} aria-hidden="true" />
          {tr('Abmelden')}
        </button>
      </nav>
      <div className="preferences-panel">
        {active === 'netzwerk' && <Network fingerprint={data.ca_sha256} />}
        {active === 'agenten' && data.local && <Integrations local={data.local} run={run} />}
        {active === 'anmeldung' && <PasskeySettings />}
        {active === 'darstellung' && (
          <Card name={tr('Darstellung')}>
            <LanguageSwitch />
            <ThemeGallery appearance={appearance} />
            <div className="preferences-line">
              <span>
                {tr('Animationen')}
                <small>
                  {tr(
                    'Kurze Übergänge in Diagrammen und Menüs. Die Einstellung für reduzierte Bewegung im System hat Vorrang.',
                  )}
                </small>
              </span>
              <Choices
                label={tr('Animationen')}
                defaultValue={document.documentElement.dataset.motion ?? 'system'}
                options={[
                  ['system', 'System'],
                  ['off', tr('Aus')],
                ]}
                onChange={(value) => setMotion(value !== 'off')}
              />
            </div>
            <div className="preferences-line">
              <span>{tr('Zeitzone')}</span>
              <span>Europe/Berlin</span>
            </div>
            <div className="preferences-line">
              <span>{tr('Version')}</span>
              <span>0.1.0</span>
            </div>
          </Card>
        )}
        {active === 'hinweise' && (
          <Card name={tr('Interne Benachrichtigungen')}>
            {[tr('Verbrauchsschwellen'), tr('Ereignisse')].map((legend, index) => (
              <fieldset key={legend} className="preferences-notices" disabled={savingNotices}>
                <legend>{legend}</legend>
                <div>
                  {Object.entries(notices)
                    .filter(([key]) => /^\d+$/.test(key) === (index === 0))
                    .map(([key, text]) => (
                      <label key={key} className="check">
                        <input
                          type="checkbox"
                          checked={!s.disabled.includes(key)}
                          onChange={() => changeNotice(key)}
                        />
                        {text}
                      </label>
                    ))}
                </div>
              </fieldset>
            ))}
          </Card>
        )}
        {active === 'datensicherung' && (
          <Card name={tr('Datensicherung')}>
            <div className="preferences-line">
              <span>
                {tr('Datenbank')}
                <small>
                  {tr('Letzte Sicherung ·')} {moment(data.stats.saved)}
                </small>
                <small>{tr('Der Collector überträgt standardmäßig keine Chattitel.')}</small>
                {backupStatus && <small role="status">{backupStatus}</small>}
              </span>
              <button onClick={backup} disabled={savingBackup}>
                <Database />
                {tr('Jetzt sichern')}
              </button>
            </div>
            <div className="preferences-line">
              <span>
                {tr('Einstellungen')}
                <small>{tr('Die JSON-Datei enthält auch eigene Namen, Modellpreise und Buchungen.')}</small>
              </span>
              <a
                className="btn"
                href={'data:application/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(s, null, 2))}
                download="codex-monitor.json"
              >
                <Download />
                {tr('Einstellungen exportieren')}
              </a>
            </div>
          </Card>
        )}
      </div>
    </div>
  )
}
