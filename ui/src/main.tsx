import { useActivity, LivePage } from './Activity'
import { LanguageSwitch } from './LanguageSwitch'
import { modelName, tr, locale, alertMessage } from './i18n'
import { PasskeyLogin } from './Passkeys'
import { useState, useEffect, useRef, useMemo, type ReactNode, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import {
  Activity,
  Workflow,
  LayoutDashboard,
  FolderClosed,
  MessagesSquare,
  ChartNoAxesCombined,
  Cpu,
  Bot,
  Unplug,
  Wallet,
  TimerReset,
  Newspaper,
  MonitorSmartphone,
  Settings,
  Bell,
  RefreshCw,
  CalendarDays,
  X,
  ArrowRight,
  ChevronRight,
  ChevronLeft,
  ShieldCheck,
  ArrowLeft,
  CheckCheck,
} from 'lucide-react'
import {
  api,
  type Data,
  type AgentSource,
  type Settings as Config,
  range,
  ranges,
  date,
  day,
  moment,
  preciseTime,
  now,
  order,
  toggle,
  shift,
} from './data'
import { Card, Empty, Limits, Bars, ActivityGrid } from './charts'
import { Assign, Browse, Detail, UsagePage } from './browse'
import { News, freshCount } from './News'
import { Devices, Preferences, Costs } from './admin'
import { Models } from './Models'
import { Agents } from './Agents'
import { Overview } from './Overview'
import { Attribution } from './GlobalResets'
import { AgentChooser, agentNames, SourceChooser, scopedUsage } from './Sources'
import { ThemeGallery, useAppearance } from './Themes'
import { Menu, Moon, Sun, Palette } from 'lucide-react'
import './style.css'
import './minimal.css'
import './flow.css'
import './studio.css'
import './layout.css'
import './interactive.css'
import './choices.css'
import './themes.css'
import './theme-editor.css'
import './live.css'
import { ThemeEditor } from './ThemeEditor'

const pages = [
  tr('Übersicht'),
  tr('Projekte'),
  tr('Chats'),
  tr('Verbrauch'),
  tr('Kosten'),
  tr('Limits und Resets'),
  tr('News'),
  tr('Geräte'),
  tr('Einstellungen'),
  tr('Modelle'),
  'Hermes',
  tr('MCP-Nutzung'),
  'Live',
  tr('Topologien'),
]
const icons = [
  LayoutDashboard,
  FolderClosed,
  MessagesSquare,
  ChartNoAxesCombined,
  Wallet,
  TimerReset,
  Newspaper,
  MonitorSmartphone,
  Settings,
  Cpu,
  Bot,
  Unplug,
  Activity,
  Workflow,
]
const routes = [
  'uebersicht',
  'projekte',
  'chats',
  'verbrauch',
  'kosten',
  'limits',
  'news',
  'geraete',
  'einstellungen',
  'modelle',
  'agenten',
  'agenten/mcp',
  'live',
  'topologien',
]
const pageFromURL = () => {
  const path = location.hash.slice(1)
  return Math.max(0, routes.indexOf(routes.includes(path) ? path : path.split('/')[0]))
}
const LIVE = 12
const TOPOLOGIES = 13
const primary = [0, LIVE, TOPOLOGIES, 5, 10, 11]
const secondary = [1, 2, 3, 9, 4, 6, 7, 8]
const groups = [
  { name: tr('Überblick'), items: [0, LIVE, TOPOLOGIES, 5, 1, 2] },
  { name: tr('Analyse'), items: [3, 9, 4] },
  { name: tr('Integrationen'), items: [10, 11] },
  { name: 'System', items: [6, 7, 8] },
]
const shortNames: Record<number, string> = {
  0: tr('Heute'),
  5: tr('Limits'),
  11: 'MCP',
  [TOPOLOGIES]: 'Graph',
  8: tr('Optionen'),
}

function Brand() {
  return (
    <div className="brand">
      <img src="/icon-192.png" width="36" height="36" alt="" />
      Codex Monitor
    </div>
  )
}
function Login({
  login,
  error,
  busy,
  signedIn,
}: {
  login: (password: string) => void
  error: string
  busy: boolean
  signedIn: () => Promise<void>
}) {
  const [waiting, setWaiting] = useState(false)
  const send = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    login(String(new FormData(event.currentTarget).get('password')))
  }
  return (
    <main className="entry">
      <section>
        <Brand />
        <h1>{tr('Anmelden')}</h1>
        <p>{tr('Öffne dein lokales Dashboard.')}</p>
        <PasskeyLogin signedIn={signedIn} busy={busy} waiting={waiting} setWaiting={setWaiting} />
        <form onSubmit={send}>
          <label>
            {tr('Passwort')}
            <input
              type="password"
              autoComplete="current-password"
              name="password"
              required
              disabled={waiting}
            />
          </label>
          {error && <p role="alert">{error}</p>}
          <button type="submit" className="primary wide" disabled={busy || waiting}>
            {busy ? (
              tr('Übersicht wird geladen …')
            ) : (
              <>
                {tr('Anmelden')} <ArrowRight />
              </>
            )}
          </button>
        </form>
        <LanguageSwitch />
        <small>
          <ShieldCheck size={16} />
          {tr('Lokale Verbindung · HTTPS')}
        </small>
      </section>
    </main>
  )
}
function Modal({
  title,
  back,
  close,
  children,
}: {
  title: string
  back: boolean
  close: () => void
  children: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const dialog = ref.current!
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onCancel={(e) => {
        e.preventDefault()
        close()
      }}
      onClick={(e) => e.target === ref.current && close()}
    >
      <div className="sheet">
        <div className="row hd">
          <h2>{title}</h2>
          <button className="icon" aria-label={back ? tr('Zurück') : tr('Schließen')} onClick={close}>
            {back ? <ArrowLeft /> : <X />}
          </button>
        </div>
        {children}
      </div>
    </dialog>
  )
}
function PeriodForm({
  initial,
  today,
  apply,
}: {
  initial: string[]
  today: string
  apply: (dates: string[]) => void
}) {
  const [from, start] = useState(initial[0])
  const [to, end] = useState(initial[1])
  const [month, setMonth] = useState(initial[1].slice(0, 7) + '-01')
  const [anchor, setAnchor] = useState('')
  const [over, hover] = useState('')
  const startOfGrid = shift(month, -((new Date(month).getUTCDay() + 6) % 7))
  const next = shift(month, 32).slice(0, 7) + '-01'
  const previous = shift(month, -1).slice(0, 7) + '-01'
  const monthLabel = new Intl.DateTimeFormat(locale, {
    month: 'long',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(month))
  const [low, high] = anchor && over ? [anchor, over].sort() : [from, to]
  function mark(d: string) {
    if (!anchor) {
      start(d)
      end(d)
      setAnchor(d)
    } else {
      const [a, b] = [anchor, d].sort()
      start(a)
      end(b)
      setAnchor('')
    }
    hover('')
  }
  const invalid = !!from && !!to && from > to
  return (
    <form
      className="stack date-range"
      onSubmit={(event) => {
        event.preventDefault()
        if (!invalid) apply([from, to])
      }}
    >
      <div className="date-presets">
        {[0, 1, 10, 5, 6, 7, 2, 3, 4].map((id) => {
          const dates = range(id, [], today)
          return (
            <button
              type="button"
              key={id}
              aria-pressed={from === dates[0] && to === dates[1]}
              onClick={() => {
                start(dates[0])
                end(dates[1])
                setMonth(dates[1].slice(0, 7) + '-01')
                setAnchor('')
              }}
            >
              {ranges[id]}
            </button>
          )
        })}
      </div>
      <div className="month-nav">
        <button
          type="button"
          disabled={previous < '1970-01-01'}
          aria-label={tr('Vorheriger Monat')}
          onClick={() => setMonth(previous)}
        >
          <ChevronLeft size={16} />
        </button>
        <b aria-live="polite">{monthLabel}</b>
        <button
          type="button"
          disabled={next > today}
          aria-label={tr('Nächster Monat')}
          onClick={() => setMonth(next)}
        >
          <ChevronRight size={16} />
        </button>
      </div>
      <div className="range-grid" role="group" aria-label={tr('Kalendertage')} onMouseLeave={() => hover('')}>
        {[tr('Mo'), tr('Di'), tr('Mi'), tr('Do'), tr('Fr'), tr('Sa'), tr('So')].map((d) => (
          <small key={d}>{d}</small>
        ))}
        {Array.from(
          { length: Math.ceil((Date.parse(next) - Date.parse(startOfGrid)) / 604800000) * 7 },
          (_, i) => {
            const d = shift(startOfGrid, i)
            return (
              <button
                key={d}
                type="button"
                disabled={d > today || d < '1970-01-01'}
                aria-label={date(d)}
                aria-current={d === today ? 'date' : undefined}
                data-outside={d < month || d >= next}
                data-edge={d === low || d === high}
                aria-pressed={d >= low && d <= high}
                onMouseEnter={() => hover(d <= today ? d : '')}
                onClick={() => mark(d)}
              >
                {Number(d.slice(-2))}
              </button>
            )
          },
        )}
      </div>
      <small aria-live="polite">
        {anchor
          ? tr('Endtag wählen oder einzelnen Tag übernehmen.')
          : tr('Ersten und letzten Tag im Kalender wählen.')}
      </small>
      <div className="range-inputs">
        <label>
          {tr('Von')}
          <input
            type="date"
            name="from"
            min="1970-01-01"
            max={today}
            value={from}
            onChange={(e) => {
              start(e.target.value)
              setAnchor('')
              if (e.target.validity.valid) setMonth(e.target.value.slice(0, 7) + '-01')
            }}
            required
          />
        </label>
        <label>
          {tr('Bis')}
          <input
            type="date"
            name="to"
            min="1970-01-01"
            max={today}
            value={to}
            onChange={(e) => {
              end(e.target.value)
              setAnchor('')
              if (e.target.validity.valid) setMonth(e.target.value.slice(0, 7) + '-01')
            }}
            required
          />
        </label>
      </div>
      {invalid && <small role="alert">{tr('Das Enddatum muss am oder nach dem Startdatum liegen.')}</small>}
      <button className="primary" disabled={invalid}>
        {tr('Übernehmen')}
      </button>
    </form>
  )
}

function App() {
  const [page, setPage] = useState(pageFromURL)
  const [panels, setPanels] = useState<[string, string][]>(
    location.hash === '#hinweise' ? [['alerts', '']] : [],
  )
  const appearance = useAppearance((id = '') => setPanels([['theme-editor', id]]))
  const [account, setData] = useState<Data | null>(null),
    [checking, check] = useState(true)
  const [error, warn] = useState(''),
    [busy, loading] = useState(false)
  // The invoice comparison opens on a calendar month without changing the overview.
  const usagePeriod = useState(0)
  const costPeriod = useState(5)
  const [i, choose] = page === 4 ? costPeriod : usagePeriod
  const usageDates = useState([shift(day(), -6), day()])
  const costDates = useState([shift(day(), -6), day()])
  const [custom, setCustom] = page === 4 ? costDates : usageDates
  const [today, setToday] = useState(day())
  const [from, to] = range(i, custom, today)
  const [updated, setUpdated] = useState(0)
  const [loadedPeriod, setLoadedPeriod] = useState('')
  const periodKey = from + '/' + to
  const serial = useRef(0)
  const request = useRef<AbortController | null>(null)
  const [mode, id] = panels.at(-1) || []
  const open = (mode: string, id = '') => setPanels((v) => [...v, [mode, id]])
  const close = () => setPanels((v) => v.slice(0, -1))
  const [source, selectSource] = useState('')
  const activityPage = page === LIVE || page === TOPOLOGIES
  const [pickedAgent, pickAgent] = useState<AgentSource | ''>('')
  const local = account?.local
  const agent = pickedAgent && local?.enabled[pickedAgent] ? pickedAgent : ''
  const feed = useActivity(!!account, activityPage, source, agent, local)
  useEffect(() => {
    if (local && source) selectSource('')
    if (local && page === 7) location.replace('#einstellungen/agenten')
    if (pickedAgent && !agent) pickAgent('')
  }, [page, local, pickedAgent, agent, source])
  const device = account?.devices.find((d) => d.id === source)
  const data = useMemo(() => account && scopedUsage(account, device), [account, device])
  const [preferredDetail, setPreferredDetail] = useState<string>()
  const [agentFilter, setAgentFilter] = useState<{ id: string; session: string }>()
  const go = (n: number, detail?: string, filter?: typeof agentFilter) => {
    if (n === 4 && detail === 'selected') {
      costPeriod[1](i)
      costDates[1](custom)
    }
    if (n === 11 && local) {
      if (filter?.id) pickAgent(filter.id === 'codex' ? 'codex' : 'hermes')
      else if (agent === 'claude') pickAgent('')
    }
    setAgentFilter(filter)
    setPreferredDetail(detail)
    setPage(n)
    setPanels([])
    window.scrollTo(0, 0)
    if (location.hash !== '#' + routes[n]) location.hash = routes[n]
  }
  useEffect(() => {
    const back = () => {
      if (page === pageFromURL()) return
      setAgentFilter(undefined)
      setPreferredDetail(undefined)
      setPage(pageFromURL())
      setPanels([])
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', back)
    return () => window.removeEventListener('hashchange', back)
  }, [page])
  function failure(e: unknown, login = false) {
    const message = e instanceof Error ? e.message : tr('Unbekannter Fehler')
    if (message === '401') {
      setData(null)
      setPanels([])
      warn(login ? tr('Das Passwort ist falsch.') : '')
    } else
      warn(
        message === 'Failed to fetch' || message === 'Load failed'
          ? tr('Server nicht erreichbar. Bitte Verbindung prüfen.')
          : message,
      )
  }
  async function refresh(silent = false) {
    const ticket = ++serial.current
    request.current?.abort()
    const controller = new AbortController()
    request.current = controller
    if (!silent) {
      loading(true)
      warn('')
    }
    try {
      const result: Data = await api(
        'data?compact=true' + (from ? '&start=' + from + '&end=' + to : ''),
        undefined,
        controller.signal,
      )
      if (ticket === serial.current) {
        setData(result)
        setUpdated(now())
        setLoadedPeriod(periodKey)
        warn('')
      }
    } catch (e) {
      if (ticket === serial.current) failure(e)
    } finally {
      if (ticket === serial.current) {
        check(false)
        loading(false)
      }
    }
  }
  async function run(path: string, args: object = {}) {
    loading(true)
    try {
      const result = await api(path, args)
      if (path === 'logout') {
        serial.current++
        request.current?.abort()
        setData(null)
        selectSource('')
        pickAgent('')
        go(0)
        warn('')
      } else if (path === 'settings' && 'schedule' in args) {
        serial.current++
        request.current?.abort()
        setData((old) => old && { ...old, settings: { ...old.settings, ...(args as Partial<Config>) } })
        warn('')
      } else if (path !== 'code') await refresh(true)
      return result
    } catch (e) {
      failure(e, path === 'login')
    } finally {
      loading(false)
    }
  }
  const save = async (patch: Partial<Config>) => !!(await run('settings', patch))
  useEffect(() => {
    refresh()
  }, [from, to])
  useEffect(() => {
    if (!data) return
    const timer = setInterval(() => {
      if (!document.hidden) {
        setToday(day())
        if (!busy) refresh(true)
      }
    }, 60000)
    return () => clearInterval(timer)
  }, [data, from, to, busy])
  const [rows, prev] = useMemo(() => {
    const events = data?.events || []
    return [events.filter((r) => !r.previous).sort(order), events.filter((r) => r.previous).sort(order)]
  }, [data])
  const chatRows = useMemo(
    () => (page === 2 || mode === 'chat' ? rows.concat(data?.unmeasured || []).sort(order) : rows),
    [rows, data, page, mode],
  )
  if (checking)
    return (
      <main className="entry">
        <div className="opening" role="status">
          <Brand />
          <small>{tr('Übersicht wird geladen …')}</small>
        </div>
      </main>
    )
  if (!account || !data)
    return (
      <Login
        signedIn={() => refresh()}
        error={error}
        busy={busy}
        login={(password) => run('login', { password })}
      />
    )
  const periodPending = loadedPeriod !== periodKey
  const pendingText = error ? tr('Zeitraum nicht geladen') : tr('Zeitraum wird geladen …')
  const unread = data.alerts.filter((a) => !data.settings.read.includes(a.id))
  const unreadNews = freshCount(data)
  const reporting = (device ? [device] : account.devices).filter((d) => !d.revoked)
  const last = Math.max(0, ...reporting.map((d) => d.last || 0))
  const online = reporting.length > 0 && reporting.every((d) => d.last && now() - d.last < 300)
  const sourceName =
    device?.name ?? (account.devices.length === 1 ? account.devices[0].name : tr('Alle Geräte'))
  const edit = () => open('assign')
  const manageAgents = () => {
    setPanels([])
    location.hash = 'einstellungen/agenten'
  }
  const nav = (n: number) => {
    if (local && n === 7) return null
    const Icon = icons[n]
    return (
      <button
        key={n}
        data-page={routes[n]}
        aria-label={pages[n]}
        title={pages[n]}
        aria-current={page === n ? 'page' : undefined}
        onClick={() => go(n)}
      >
        <Icon />
        <span className="nav-full">{n === 5 ? tr('Limits & Resets') : pages[n]}</span>
        <span className="nav-small">{shortNames[n] ?? pages[n]}</span>
        {n === LIVE && feed.count > 0 && (
          <b className="live-count" title={feed.count + ' ' + tr('aktiv')}>
            {feed.count}
          </b>
        )}
        {n === 6 && !!unreadNews && (
          <span className="badge" title={tr('Ungelesene Fokusmeldungen der letzten sieben Tage')}>
            {unreadNews}
          </span>
        )}
      </button>
    )
  }
  const dark = appearance.tone === 'dark'
  const models = (
    <div className={local ? undefined : 'grid2'}>
      <Bars name={tr('Modelle')} rows={rows} by={(r) => modelName(r.model || tr('Unbekannt'))} />
      {!local && <Bars name={tr('Geräte')} rows={rows} by={(r) => r.device} />}
    </div>
  )
  const activity = (
    <div className="grid2">
      <ActivityGrid rows={rows} />
    </div>
  )
  const period = [from, to]
  const picker = (
    <div className="period-buttons" role="group" aria-label={tr('Zeitraum')} data-value={i}>
      {(page === 0 ? [2, 3, 4, 8, 9] : [0, 1, 10, 5, 2, 3, 4, 6, 7, 8, 9]).map((id) => (
        <button
          type="button"
          key={id}
          aria-label={ranges[id]}
          title={ranges[id]}
          data-value={id}
          aria-pressed={i === id || (id === 9 && page === 0 && (i === 6 || i === 7))}
          onClick={() => (id === 9 ? open('range') : choose(id))}
        >
          {id === 9 && <CalendarDays size={15} />}
          {id === 9 ? (
            page !== 0 ? (
              tr('Kalender')
            ) : i === 6 || i === 7 ? (
              ranges[i]
            ) : null
          ) : page === 0 && id >= 2 && id <= 4 ? (
            [tr('7 T'), tr('30 T'), tr('90 T')][id - 2]
          ) : (
            <>
              <span className="period-long">{ranges[id]}</span>
              <span className="period-short">
                {(
                  { 5: tr('Monat'), 6: tr('Vormonat'), 7: tr('Jahr'), 10: tr('Woche') } as Record<
                    number,
                    string
                  >
                )[id] ?? ranges[id]}
              </span>
            </>
          )}
        </button>
      ))}
    </div>
  )
  return (
    <>
      <main className={page === 0 ? 'simple' : 'detailpage'}>
        <div className="content">
          <div className="rail">
            <button className="wordmark" aria-label="Codex Monitor" onClick={() => go(0)}>
              <img src="/icon-192.png" className="brand-device" width="34" height="34" alt="" />
              <span>Codex Monitor</span>
            </button>
            <nav aria-label={tr('Hauptnavigation')}>
              {groups.map(({ name, items }) => (
                <div key={name}>
                  <small>{name}</small>
                  {items.map(nav)}
                </div>
              ))}
            </nav>
          </div>
          <div className="mast">
            <div className={'spread subhead' + (page === 0 ? ' home-heading' : '')}>
              <h1>{pages[page]}</h1>
            </div>
            <div className="tools">
              {!activityPage && (
                <small
                  className="updated"
                  role="status"
                  title={tr('Letzter Abruf der Dashboard-Daten in Berliner Zeit')}
                >
                  {busy ? tr('Aktualisiere …') : tr('Abruf ') + preciseTime(updated)}
                </small>
              )}
              {local ? (
                <button
                  className="sync-state"
                  data-filtered={!!agent}
                  aria-label={tr('Agentenfilter · ') + (agent ? agentNames[agent] : tr('Alle Agenten'))}
                  aria-haspopup="dialog"
                  onClick={() => open('sources')}
                  title={tr('Nur lokal') + tr(' · Letzter Kontakt ') + moment(last)}
                >
                  <i className={'dot ' + (online ? 'good' : 'idle')} />
                  <span className="source-full">{agent ? agentNames[agent] : tr('Alle Agenten')}</span>
                  <span className="source-compact">{agent ? agentNames[agent] : tr('Agenten')}</span>
                  <Bot size={15} />
                </button>
              ) : (
                <button
                  className="sync-state"
                  aria-label={tr('Gerätefilter · ') + sourceName}
                  onClick={() => open('sources')}
                  title={sourceName + tr(' · Letzter Kontakt ') + moment(last)}
                  data-filtered={!!device}
                >
                  <i className={'dot ' + (online ? 'good' : 'idle')} />
                  <span className="source-full">{sourceName}</span>
                  <span className="source-compact">
                    {sourceName === tr('Alle Geräte')
                      ? tr('Alle')
                      : sourceName === 'MacBook Pro'
                        ? 'MacBook'
                        : sourceName}
                  </span>
                  <MonitorSmartphone size={15} />
                </button>
              )}
              <button
                className="icon refresh"
                title={tr('Aktualisieren · Letzter Abruf ') + moment(updated)}
                aria-label={tr('Aktualisieren')}
                disabled={busy}
                onClick={() => refresh()}
              >
                <RefreshCw className={busy ? 'spin' : ''} />
              </button>
              <button
                className="icon palette-button"
                aria-label="Themes"
                title={tr('Themes · ') + appearance.name}
                aria-haspopup="dialog"
                onClick={() => open('themes')}
              >
                <Palette />
              </button>
              <button
                className="icon theme-button"
                aria-label={dark ? tr('Helle Ansicht') : tr('Dunkle Ansicht')}
                title={tr('Darstellung wechseln')}
                onClick={() => appearance.changeMode(dark ? 'light' : 'dark')}
              >
                {dark ? <Sun /> : <Moon />}
              </button>
              <button
                className="icon notice"
                aria-label={tr('Benachrichtigungen')}
                onClick={() => open('alerts')}
              >
                <Bell />
                {!!unread.length && <i className="dot" />}
              </button>
            </div>
          </div>
          <nav className="dock" aria-label={tr('Schnellzugriff')}>
            {primary.map(nav)}
            <button
              aria-label={tr('Menü')}
              aria-expanded={mode === 'more'}
              aria-current={secondary.includes(page) ? 'page' : undefined}
              onClick={() => open('more')}
            >
              <Menu />
              <span>{tr('Mehr')}</span>
            </button>
          </nav>
          {!!error && !mode && <p role="alert">{error}</p>}
          {page >= 1 && page <= 4 && picker}
          {page >= 1 && page <= 4 && i === 9 && (
            <button className="link" onClick={() => open('range')}>
              {from.split('-').reverse().join('.')} – {to.split('-').reverse().join('.')} {tr('ändern')}
            </button>
          )}
          <div className="stack appear" key={activityPage ? LIVE : page}>
            {page === 0 && (
              <>
                {!local && !data.devices.some((d) => !d.revoked) && (
                  <Card name={tr('Erstes Gerät verbinden')}>
                    <p>
                      {tr(
                        'Ein Collector übermittelt die Verbrauchsmetadaten dieses Geräts an deinen Server.',
                      )}
                    </p>
                    <button className="primary mt-3" onClick={() => go(7)}>
                      {tr('Gerät koppeln')} <ChevronRight />
                    </button>
                  </Card>
                )}
                <Overview
                  source={source}
                  save={save}
                  busy={busy}
                  data={data}
                  rows={rows}
                  prev={prev}
                  go={go}
                  open={open}
                  picker={picker}
                  choose={choose}
                  selected={i}
                  pending={periodPending ? pendingText : undefined}
                  period={period}
                />
              </>
            )}
            {page >= 1 && page <= 4 && periodPending && (
              <section className="loading-range" role="status">
                {pendingText}
              </section>
            )}
            {!periodPending && (page === 1 || page === 2) && (
              <Browse
                rows={page === 2 ? chatRows : rows}
                data={data}
                chatMode={page === 2}
                open={open}
                edit={edit}
              />
            )}
            {!periodPending && page === 3 && (
              <>
                <UsagePage rows={rows} prev={prev} period={period} />
                {models}
                {activity}
              </>
            )}
            {page === 4 && !periodPending && (
              <Costs rows={rows} data={data} save={save} period={period} selected={i} choose={choose} />
            )}
            {page === 5 && (
              <Limits
                key={preferredDetail ?? 'limits'}
                data={data}
                preferred={preferredDetail}
                full
                go={() => {}}
              />
            )}
            {page === 6 && (
              <News data={data} save={save} busy={busy} limits={() => go(5)} model={(name) => go(9, name)} />
            )}
            {!local && page === 7 && (
              <Devices
                data={account}
                run={run}
                viewProjects={(id) => {
                  selectSource(id)
                  choose(8)
                  go(1)
                }}
              />
            )}
            {page === 9 && (
              <Models key={source} history={data.stats.model_history} initial={preferredDetail} />
            )}
            {(page === 10 && local && !local.enabled.hermes) ||
            (page === 11 && local && !local.enabled.hermes && !local.enabled.codex) ? (
              <Card name={page === 10 ? 'Hermes' : tr('MCP-Nutzung')}>
                <p>{tr('Deaktiviert')}</p>
                <button className="link" onClick={manageAgents}>
                  {tr('Agenten verwalten')}
                </button>
              </Card>
            ) : (
              (page === 10 || page === 11) && (
                <Agents
                  key={[source, page, agentFilter?.session, local?.enabled.codex, local?.enabled.hermes].join(
                    '/',
                  )}
                  local={local}
                  onSource={(id) => {
                    if (local) {
                      pickAgent(id === 'codex' ? 'codex' : id ? 'hermes' : '')
                      setAgentFilter({ id, session: '' })
                    }
                  }}
                  mcp={page === 11}
                  filter={
                    agentFilter ??
                    (local && agent && agent !== 'claude' ? { id: agent, session: '' } : undefined)
                  }
                  open={(id, session = '') => go(11, undefined, { id, session })}
                  reports={data.agents ?? []}
                  devices={data.devices}
                />
              )
            )}
            {activityPage && (
              <LivePage
                key={source + agent}
                agent={agent}
                chooseAgent={pickAgent}
                manageAgents={manageAgents}
                graph={page === TOPOLOGIES}
                openLive={() => go(LIVE)}
                feed={feed}
                data={data}
              />
            )}
            {page === 8 && <Preferences data={data} run={run} save={save} appearance={appearance} />}
          </div>
        </div>
      </main>
      {mode === 'theme-editor' && <ThemeEditor appearance={appearance} editId={id} close={close} />}
      {mode && mode !== 'theme-editor' && (
        <Modal
          key={mode + id}
          title={
            (
              {
                chat: tr('Chatdetails'),
                project: tr('Projektdetails'),
                more: tr('Navigation'),
                themes: 'Themes',
                sources: local ? tr('Agentenfilter') : tr('Gerätefilter'),
                assign: tr('Projekte zuordnen'),
                alerts: tr('Benachrichtigungen'),
                range: tr('Eigener Zeitraum'),
              } as Record<string, string>
            )[mode]
          }
          close={close}
          back={panels.length > 1}
        >
          {error && <p role="alert">{error}</p>}
          {mode === 'themes' && <ThemeGallery appearance={appearance} close={close} />}
          {mode === 'sources' && local && (
            <AgentChooser
              local={local}
              selected={agent}
              manage={manageAgents}
              select={(id) => {
                pickAgent(id)
                setAgentFilter(undefined)
                if (!activityPage && !(page === 11 && id !== 'claude')) go(LIVE)
                else close()
              }}
            />
          )}
          {mode === 'sources' && !local && (
            <SourceChooser
              data={account}
              selected={device}
              select={(id) => {
                selectSource(id)
                setAgentFilter(undefined)
                if (page > 4 && page < 9 && page !== 6) go(0)
                else close()
              }}
              manage={() => go(7)}
            />
          )}
          {mode === 'more' && <nav>{secondary.map(nav)}</nav>}
          {mode === 'alerts' && (
            <>
              {!!unread.length && (
                <button
                  className="link"
                  onClick={() => save({ read: [...data.settings.read, ...unread.map((a) => a.id)] })}
                >
                  <CheckCheck size={17} />
                  {tr('Alle als gelesen markieren')}
                </button>
              )}
              {!data.alerts.length && <Empty>{tr('Keine aktuellen Hinweise')}</Empty>}
              {data.alerts.some((a) => a.type === 'global_reset') && (
                <small>
                  {tr('Globale Reset-Meldungen von')} <Attribution />
                </small>
              )}
              {data.alerts.map((a) => (
                <button
                  className="listline w-full noticeitem"
                  key={a.id}
                  onClick={() => save({ read: toggle(data.settings.read, a.id) })}
                >
                  <span>
                    {!data.settings.read.includes(a.id) && <i className="dot" />}
                    {alertMessage(a.text, a.type)}
                  </span>
                  <small>{moment(a.ts)}</small>
                </button>
              ))}
            </>
          )}
          {mode === 'range' && (
            <PeriodForm
              initial={custom}
              today={today}
              apply={(dates) => {
                setCustom(dates)
                choose(9)
                close()
              }}
            />
          )}
          {mode === 'assign' && <Assign data={data} save={save} />}
          {(mode === 'chat' || mode === 'project') && (
            <Detail
              rows={mode === 'chat' ? chatRows : rows}
              prev={prev}
              id={id!}
              local={!!local}
              chatMode={mode === 'chat'}
              open={open}
              edit={edit}
            />
          )}
        </Modal>
      )}
    </>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
if ('serviceWorker' in navigator && window.isSecureContext)
  navigator.serviceWorker.register('/sw.js').catch(() => {})
