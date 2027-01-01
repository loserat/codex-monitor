import { useEffect, useState } from 'react'
import {
  Activity,
  Cable,
  Terminal,
  Pause,
  Play,
  X,
  Bot,
  ChevronDown,
  ChevronRight,
  CornerDownRight,
  Radio,
  Timer,
  Workflow,
  ChartGantt,
} from 'lucide-react'
import { type Data, fmt, preciseTime, now } from './data'
import { tr } from './i18n'
import './activity.css'
import { Topology } from './Topology'

type Signal = {
  actions?: { id: string; ts: number; tool: string }[]
  source: 'codex' | 'hermes' | 'claude'
  session: string
  parent: string | null
  sub: boolean
  state: 'running' | 'waiting' | 'finished' | 'aborted' | 'recent'
  ts: number
  started: number | null
  model: string | null
  tool: string | null
  total: number | null
  path_id: string | null
}
type Report = { device_id: string; observed: number; rows: Signal[] }
type Snapshot = { reports: Report[]; now: number }
const providers = { codex: 'Codex', hermes: 'Hermes', claude: 'Claude Code' }
const states = {
  running: tr('Läuft'),
  waiting: tr('Wartet'),
  recent: tr('Zuletzt aktiv'),
  finished: tr('Beendet'),
  aborted: tr('Abgebrochen'),
  stale: tr('Stand unklar'),
}
export type Entry = Signal & { id: string; device: string; observed: number; status: keyof typeof states }
const active = (r: Entry) => r.status === 'running'
const fresh = (at: number, stamp: number) => Math.abs(at - stamp) <= 20

// One independent, small request, never a full reload of the account history.
export function useActivity(enabled: boolean, expanded: boolean, device?: string) {
  const [snapshot, setSnapshot] = useState<Snapshot>()
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    if (!enabled) {
      setSnapshot(undefined)
      setFailed(false)
      return
    }
    let timer: number, controller: AbortController | undefined
    let disposed = false
    async function poll() {
      window.clearTimeout(timer)
      controller?.abort()
      if (disposed || document.hidden) return
      const request = new AbortController()
      controller = request
      const timeout = window.setTimeout(() => request.abort(), 7500)
      try {
        const response = await fetch(expanded ? '/api/activity?actions=true' : '/api/activity', {
          signal: request.signal,
          cache: 'no-store',
        })
        if (!response.ok) throw new Error()
        const current: Snapshot = await response.json()
        if (!Array.isArray(current.reports) || !Number.isFinite(current.now)) throw new Error()
        if (!disposed && request === controller) {
          setSnapshot(current)
          setFailed(false)
        }
      } catch {
        if (!disposed && request === controller) {
          setFailed(true)
          setSnapshot(undefined)
        }
      } finally {
        window.clearTimeout(timeout)
        if (!disposed && request === controller && !document.hidden)
          timer = window.setTimeout(poll, expanded ? 5000 : 15000)
      }
    }
    poll()
    document.addEventListener('visibilitychange', poll)
    return () => {
      disposed = true
      window.clearTimeout(timer)
      controller?.abort()
      document.removeEventListener('visibilitychange', poll)
    }
  }, [enabled, expanded])
  const at = snapshot?.now ?? now()
  const reports = (snapshot?.reports ?? []).filter((r) => !device || r.device_id === device)
  const rows: Entry[] = reports.flatMap((r) =>
    r.rows.map((item) => {
      const verified = fresh(at, r.observed) && at - item.ts <= 120 && item.ts <= at + 5
      return {
        ...item,
        id: [r.device_id, item.source, item.session].join('/'),
        device: r.device_id,
        observed: r.observed,
        status: !verified && (item.state === 'running' || item.state === 'waiting') ? 'stale' : item.state,
      }
    }),
  )
  return {
    at,
    rows,
    failed,
    loading: !failed && !snapshot,
    count: rows.filter(active).length,
    connected: reports.filter((r) => fresh(at, r.observed)).length,
    sources: reports.length,
  }
}
type Feed = ReturnType<typeof useActivity>
// A session is local to both a device and a provider. Preserve ancestors of
// active children, even when the parent has stopped. Bound malformed cycles.
function branches(rows: Entry[], onlyActive: boolean) {
  const byID = new Map(rows.map((r) => [r.id, r]))
  const children = new Map<string, Entry[]>()
  const roots: Entry[] = []
  for (const entry of rows) {
    const parent = entry.parent && [entry.device, entry.source, entry.parent].join('/')
    if (!parent || !byID.has(parent)) roots.push(entry)
    else children.set(parent, [...(children.get(parent) ?? []), entry])
  }
  const seen = new Set<string>()
  type Line = { row: Entry; depth: number }
  function visit(row: Entry, depth: number): Line[] {
    if (seen.has(row.id)) return []
    seen.add(row.id)
    const descendants = (children.get(row.id) ?? []).flatMap((r) => visit(r, depth + 1))
    if (onlyActive && !active(row) && !descendants.length) return []
    return [{ row, depth }, ...descendants]
  }
  return [...roots, ...rows]
    .map((r) => visit(r, 0))
    .filter((g) => g.length)
    .map((lines) => ({
      lines,
      live: lines.some((l) => active(l.row)),
      last: Math.max(...lines.map((l) => l.row.ts)),
    }))
    .sort((a, b) => Number(b.live) - Number(a.live) || b.last - a.last)
}

function Timeline({ row, at }: { row: Entry; at: number }) {
  const x = (t: number) => Math.max(0, Math.min(100, 100 - (at - t) / 18))
  const end = x(active(row) ? at : row.ts)
  const start = x(row.started ?? row.ts)
  return (
    <span className="agent-track" aria-hidden="true">
      {row.started != null && <i style={{ left: start + '%', width: Math.max(0, end - start) + '%' }} />}
      <b style={{ left: end + '%' }} />
    </span>
  )
}

function toolFilter(data: Data) {
  const hidden = new Set<string>()
  if (localStorage.getItem('hideDisabledTools') !== 'no') {
    for (const device of data.agents ?? []) {
      for (const call of device.codex ?? [])
        if (call.disabled) hidden.add(device.device_id + '/codex/mcp__' + call.server + '__' + call.tool)
      for (const profile of device.hermes ?? [])
        for (const call of profile.tools)
          if (call.disabled) hidden.add(device.device_id + '/hermes/mcp__' + call.server + '__' + call.tool)
    }
  }
  return (row: Entry, tool = row.tool) =>
    tool && hidden.has(row.device + '/' + row.source + '/' + tool) ? null : tool
}

function apiFor(row: Entry, data: Data) {
  const report = data.agents?.find((r) => r.device_id === row.device)
  const profile =
    row.source === 'hermes'
      ? report?.hermes.find((p) => p.usage.some((u) => u.session === row.session))
      : undefined
  const provider = profile?.usage
    .filter((u) => u.session === row.session)
    .sort((a, b) => (b.last ?? 0) - (a.last ?? 0))[0]
  return { profile, provider }
}

function Details({ row, data, at }: { row: Entry; data: Data; at: number }) {
  const { profile, provider } = apiFor(row, data)
  const end = active(row) ? at : row.ts
  const seconds = row.started == null ? null : Math.max(0, end - row.started)
  return (
    <dl className="agent-detail">
      <div>
        <dt>{tr('Sitzung')}</dt>
        <dd>{row.session.slice(0, 8)}</dd>
      </div>
      {row.started != null && (
        <div>
          <dt>{tr('Beginn')}</dt>
          <dd>{preciseTime(row.started)}</dd>
        </div>
      )}
      <div>
        <dt>{tr('Letztes Signal')}</dt>
        <dd>{preciseTime(row.ts)}</dd>
      </div>
      {seconds != null && (
        <div>
          <dt>{active(row) ? tr('Laufzeit') : tr('Beobachtet')}</dt>
          <dd>
            {Math.floor(seconds / 60)} min {seconds % 60} s
          </dd>
        </div>
      )}
      {row.model && (
        <div>
          <dt>{tr('Modell')}</dt>
          <dd>{row.model}</dd>
        </div>
      )}
      {profile && (
        <div>
          <dt>{tr('Profil')}</dt>
          <dd>{profile.name}</dd>
        </div>
      )}
      {provider && (
        <div>
          <dt>{tr('Zuletzt genutzte API')}</dt>
          <dd>
            {provider.provider} · {provider.host}
          </dd>
        </div>
      )}
      {row.tool && (
        <div>
          <dt>{tr('Letztes Werkzeug')}</dt>
          <dd>{row.tool}</dd>
        </div>
      )}
      {row.total != null && (
        <div>
          <dt>{tr('Letzte Tokenmeldung')}</dt>
          <dd>{fmt(row.total)}</dd>
        </div>
      )}
      <div>
        <dt>Collector</dt>
        <dd>{preciseTime(row.observed)}</dd>
      </div>
    </dl>
  )
}
function EventLog({
  rows,
  current,
  at,
  toggle,
  visibleTool,
  projects,
  devices,
}: {
  rows: Entry[]
  current?: Entry
  at: number
  toggle: (id: string) => void
  visibleTool: ReturnType<typeof toolFilter>
  projects: Map<string, string>
  devices: Map<string, string>
}) {
  const events = rows
    .flatMap((row) => {
      const calls = (row.actions ?? []).filter((a) => at - a.ts <= 1800 && visibleTool(row, a.tool))
      const result = calls.map((a) => ({
        row,
        id: a.id,
        ts: a.ts,
        label: a.tool,
        meta: '',
        Icon: a.tool.startsWith('mcp__') ? Cable : Terminal,
      }))
      if (!calls.some((a) => a.ts === row.ts) || !active(row)) {
        const last = !row.actions?.length && visibleTool(row)
        result.push({
          row,
          id: 'state',
          ts: row.ts,
          label: states[row.status],
          meta: last ? tr('Zuletzt gemeldetes Werkzeug') + ' · ' + last : tr('Letzter Stand'),
          Icon: Activity,
        })
      }
      if (row.started != null && at - row.started <= 1800 && row.started !== row.ts)
        result.push({ row, id: 'start', ts: row.started, label: tr('Beginn gemeldet'), meta: '', Icon: Bot })
      return result.reverse()
    })
    .sort((a, b) => b.ts - a.ts)
  const help = tr('Die letzten 30 Minuten. Je Sitzung bis zu 24 gemeldete Werkzeugaufrufe.')
  const name = (row: Entry) =>
    (row.sub ? tr('Subagent') : providers[row.source]) + ' · ' + row.session.slice(0, 6)
  return (
    <section className="event-log" aria-label={tr('Protokoll')}>
      <div className="log-head">
        <h2>{tr('Protokoll')}</h2>
        {current ? (
          <button
            className="log-clear"
            title={tr('Auswahl aufheben')}
            aria-label={tr('Auswahl aufheben')}
            onClick={() => toggle(current.id)}
          >
            {name(current)} <X size={14} />
          </button>
        ) : (
          <small title={help}>30 min</small>
        )}
      </div>
      <div key={current?.id ?? 'all'} className="event-list">
        {events.map(({ row, id, ts, label, meta, Icon }) => {
          const project = row.path_id && projects.get(row.path_id)
          const context = project && project !== 'Ohne Projekt' ? project : devices.get(row.device)
          const info = [name(row), context].filter(Boolean).join(' · ')
          const text = label.replace(/^mcp__/, '').replaceAll('__', ' / ')
          return (
            <button
              type="button"
              className="log-entry"
              data-type={id === 'state' ? 'status' : id === 'start' ? 'start' : 'call'}
              key={row.id + '/' + id}
              title={[text, meta, info, current ? tr('Auswahl aufheben') : tr('Sitzung verfolgen')]
                .filter(Boolean)
                .join(' · ')}
              onClick={() => toggle(row.id)}
            >
              <time>{preciseTime(ts)}</time>
              <Icon size={15} />
              <span>
                <b>{text}</b>
                <small>{info}</small>
              </span>
            </button>
          )
        })}
      </div>
      <footer>{help}</footer>
    </section>
  )
}

export function LivePage({ feed: latest, data }: { feed: Feed; data: Data }) {
  const [snapshot, freeze] = useState<Feed | null>(null)
  // Stop showing paused data if a device or a project disappears from the authorised feed.
  const allowed = new Set(latest.rows.map((r) => r.id))
  const paused = snapshot && !latest.failed && snapshot.rows.every((r) => allowed.has(r.id)) ? snapshot : null
  useEffect(() => {
    if (snapshot && !paused) freeze(null)
  }, [snapshot, paused])
  const feed = paused ?? latest
  const visibleTool = toolFilter(data)
  const [selected, select] = useState('')
  const [onlyActive, filter] = useState(false)
  const [graph, setGraph] = useState(() => localStorage.getItem('agentView') === 'topology')
  const [logFirst, showLog] = useState(false)
  useEffect(() => {
    const desktop = matchMedia('(min-width: 1051px)')
    const reset = () => {
      if (desktop.matches) showLog(false)
    }
    desktop.addEventListener('change', reset)
    return () => desktop.removeEventListener('change', reset)
  }, [])
  function view(topology: boolean) {
    showLog(false)
    setGraph(topology)
    localStorage.setItem('agentView', topology ? 'topology' : 'timeline')
  }
  const groups = branches(feed.rows, onlyActive)
  const focusLog = logFirst && groups.length > 0
  const current = groups.flatMap((g) => g.lines).find((line) => line.row.id === selected)?.row
  const toggle = (id: string) => select(selected === id ? '' : id)
  const projects = new Map(data.projects.map((p) => [p.path_id, p.display]))
  const devices = new Map(data.devices.map((d) => [d.id, d.name]))
  return (
    <div className="agent-feed live-page" data-paused={!!paused} data-log={focusLog}>
      <div className="agent-feed-head">
        <div className="agent-tabs">
          <button aria-pressed={!onlyActive} onClick={() => filter(false)}>
            {tr('Alle')} · {feed.rows.length}
          </button>
          <button aria-pressed={onlyActive} onClick={() => filter(true)}>
            {tr('Läuft')} · {feed.count}
          </button>
        </div>
        <div className="agent-tabs agent-views" role="group" aria-label={tr('Agentenansicht')}>
          <button aria-pressed={!graph && !focusLog} onClick={() => view(false)}>
            <ChartGantt size={15} />
            {tr('Zeitachse')}
          </button>
          <button aria-pressed={graph && !focusLog} onClick={() => view(true)}>
            <Workflow size={15} />
            {tr('Topologie')}
          </button>
          {!!groups.length && (
            <button className="show-log" aria-pressed={focusLog} onClick={() => showLog(true)}>
              <Terminal size={15} />
              {tr('Protokoll')}
            </button>
          )}
        </div>
        <div className="live-time">
          <small data-online={!!feed.connected}>
            {paused ? (
              <>
                {tr('Pausiert seit')} {preciseTime(feed.at)}
              </>
            ) : (
              <>
                <Radio size={14} />
                {feed.connected
                  ? preciseTime(feed.at)
                  : feed.loading
                    ? tr('Verbinde …')
                    : tr('Keine Live-Verbindung')}
              </>
            )}
          </small>
          {(feed.sources > 0 || paused) && (
            <button
              className="live-pause"
              aria-label={paused ? tr('Live-Ansicht fortsetzen') : tr('Live-Ansicht anhalten')}
              title={paused ? tr('Live-Ansicht fortsetzen') : tr('Live-Ansicht anhalten')}
              onClick={() => freeze(paused ? null : feed)}
            >
              {paused ? <Play size={16} /> : <Pause size={16} />}
            </button>
          )}
        </div>
      </div>
      <div className="live-columns">
        <div className="live-chart">
          {feed.failed ? (
            <p role="status">{tr('Agentenstatus nicht erreichbar. Neuer Versuch folgt.')}</p>
          ) : !groups.length ? (
            <div className="agent-empty-state">
              <Bot size={28} />
              <b>
                {feed.loading
                  ? tr('Verbinde …')
                  : !feed.sources
                    ? tr('Noch kein Agentenstatus')
                    : onlyActive
                      ? tr('Keine bestätigten laufenden Agenten')
                      : tr('Keine Aktivität in den letzten 30 Minuten')}
              </b>
              {!feed.sources && !feed.loading && (
                <small>{tr('Aktualisiere den Collector und starte ihn mit watch oder activity.')}</small>
              )}
            </div>
          ) : graph ? (
            <Topology
              lines={groups.flatMap((g) => g.lines)}
              devices={devices}
              selected={current?.id}
              toggle={toggle}
              describe={(row) => {
                const project = row.path_id && projects.get(row.path_id)
                const { provider } = row.source === 'hermes' ? apiFor(row, data) : {}
                return {
                  name: providers[row.source],
                  project: project && project !== 'Ohne Projekt' ? project : null,
                  status: states[row.status],
                  tool: visibleTool(row),
                  provider: provider && provider.provider !== 'unknown' ? provider.provider : null,
                }
              }}
            >
              {current && (
                <Details row={{ ...current, tool: visibleTool(current) }} data={data} at={feed.at} />
              )}
            </Topology>
          ) : (
            <>
              <div className="agent-axis">
                <span>
                  <Timer size={14} />
                  {tr('Letzte 30 Minuten')}
                </span>
                <span>−30</span>
                <span>−15</span>
                <span>{tr('Jetzt')}</span>
              </div>
              <div className="agent-tree">
                {groups.map(({ lines }) => (
                  <div className="agent-run" key={lines[0].row.id}>
                    {lines.map(({ row: signal, depth }) => {
                      const row = { ...signal, tool: visibleTool(signal) }
                      const project = row.path_id && projects.get(row.path_id)
                      const name =
                        project && project !== 'Ohne Projekt' ? project : row.model || row.session.slice(0, 8)
                      const detail = [
                        devices.get(row.device),
                        project && project !== 'Ohne Projekt' ? row.model : null,
                        row.tool?.replace(/^mcp__/, '').replaceAll('__', ' / '),
                      ]
                        .filter(Boolean)
                        .join(' · ')
                      const expanded = selected === row.id
                      return (
                        <div key={row.id} data-state={row.status} className="agent-entry">
                          <button type="button" aria-expanded={expanded} onClick={() => toggle(row.id)}>
                            <span
                              className="agent-ident"
                              style={{ paddingInlineStart: Math.min(3, depth) * 12 }}
                            >
                              {depth > 0 ? <CornerDownRight size={14} /> : <Bot size={16} />}
                              <span>
                                <b title={name}>
                                  {row.sub ? tr('Subagent') : providers[row.source]} · {name}
                                </b>
                                <small title={detail}>
                                  {row.sub ? providers[row.source] + ' · ' : ''}
                                  {detail}
                                </small>
                              </span>
                            </span>
                            <span className="agent-status">
                              <i />
                              {states[row.status]}
                            </span>
                            <Timeline row={row} at={feed.at} />
                            {expanded ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
                          </button>
                          {expanded && <Details row={row} data={data} at={feed.at} />}
                        </div>
                      )
                    })}
                  </div>
                ))}
              </div>
            </>
          )}
          {!graph && !!feed.sources && (
            <small className="agent-caption">
              {tr(
                'Laufend nur mit aktuellem Status. Punkte zeigen einzelne Signale, Balken den beobachteten Zeitraum.',
              )}
            </small>
          )}
        </div>
        {!!groups.length && (
          <EventLog
            rows={current ? [current] : groups.flatMap((g) => g.lines.map((l) => l.row))}
            current={current}
            at={feed.at}
            visibleTool={visibleTool}
            toggle={toggle}
            projects={projects}
            devices={devices}
          />
        )}
      </div>
    </div>
  )
}
