import { useState, type ReactNode } from 'react'
import { ArrowUpRight, ChevronRight, Search } from 'lucide-react'
import {
  type AgentCount,
  type AgentTool,
  type AgentUse,
  type AgentProfile,
  type AgentReport,
  type Data,
  fmt,
  moment,
  now,
  day,
  date,
} from './data'
import { Choices } from './Choices'
import './agents.css'
import './filter-choices.css'

type Profile = AgentProfile & { id: string; label: string }
type Call = AgentTool & { source: string; actor: string }
const calls = (rows: AgentCount[]) => rows.reduce((n, r) => n + r.calls, 0)
const recent = (rows: AgentCount[]) => rows.reduce((n, r) => Math.max(n, r.last ?? 0), 0)
const tokens = (rows: AgentUse[]) => rows.reduce((n, r) => n + r.input + r.output + r.cached + r.write, 0)
const count = <T,>(rows: T[], by: (r: T) => string) => new Set(rows.map(by)).size
function grouped<T extends AgentCount>(rows: T[], by: (row: T) => string) {
  const m = new Map<string, T[]>()
  for (const row of rows) {
    const key = by(row)
    const arr = m.get(key)
    if (arr) arr.push(row)
    else m.set(key, [row])
  }
  return [...m]
    .map(([name, items]) => ({ name, items, total: calls(items) }))
    .sort((a, b) => b.total - a.total || a.name.localeCompare(b.name))
}
const display = (s: string) => (s === 'unknown' ? 'Unbekannt' : s)
const provider = (s: string) =>
  ({ nvidia: 'NVIDIA', openai: 'OpenAI', anthropic: 'Anthropic', openrouter: 'OpenRouter' })[s] ?? display(s)
const host = (s: string) =>
  s === 'custom' ? 'Eigener Endpunkt' : s === 'local' ? 'Lokal' : s || 'Endpunkt unbekannt'
const task = (s: string) =>
  ({
    prompt_suggestion: 'Eingabevorschläge',
    background_review: 'Hintergrundprüfung',
    approval: 'Freigaben',
    vision: 'Bildanalyse',
    compression: 'Komprimierung',
    title_generation: 'Titel',
  })[s] ?? display(s)
function Metric({ name, value, compact = false }: { name: string; value: number | null; compact?: boolean }) {
  return (
    <span>
      <small>{name}</small>
      <b title={fmt(value)}>{fmt(value, compact)}</b>
    </span>
  )
}
function Bar({ value, total }: { value: number; total: number }) {
  return (
    <span className="agents-bar">
      <i style={{ width: (total ? (100 * value) / total : 0) + '%' }} />
    </span>
  )
}
function Parts({ children, title }: { children: ReactNode; title: string }) {
  return (
    <div className="agent-parts">
      <h3>{title}</h3>
      {children}
    </div>
  )
}

function ProfileDetail({
  profile,
  open,
}: {
  profile: Profile
  open: (id: string, session?: string) => void
}) {
  const [selected, choose] = useState('')
  const sub = grouped(
    [...profile.usage, ...profile.tools].filter((x) => x.sub),
    (x) => x.session,
  ).sort((a, b) => a.name.localeCompare(b.name))
  const use = (r: AgentCount) => !selected || (selected === 'main' ? !r.sub : r.session === selected)
  const rows = profile.usage.filter(use)
  const tools = profile.tools.filter(use)
  const models = grouped(rows, (u) => [u.provider, u.host, u.model].join('|'))
  const tasks = grouped(rows, (u) => (u.task ? task(u.task) : u.sub ? 'Subagenten' : 'Hauptagent'))
  const total = (key: 'input' | 'cached' | 'write' | 'output' | 'reasoning') =>
    rows.reduce((v, r) => v + r[key], 0)
  return (
    <div className="agent-open">
      <div className="agent-scope">
        <b>
          {fmt(calls(rows))} API-Aufrufe · {fmt(tokens(rows))} Tokens
        </b>
        {sub.length > 0 && (
          <Choices
            label="Agent auswählen"
            className="agent-selection"
            searchable
            value={selected}
            onChange={choose}
            options={[
              ['', `Gesamt inkl. ${sub.length} Subagenten`],
              ['main', 'Nur Hauptagent'],
              ...sub.map((x): [string, string] => [x.name, 'Subagent · ' + x.name.slice(0, 6)]),
            ]}
          />
        )}
      </div>
      <div className="agent-breakdown">
        <Parts title="API und Modell">
          {models.map((m) => (
            <div className="agent-part" key={m.name}>
              <span>
                {display(m.items[0].model)}
                <small>
                  {provider(m.items[0].provider)} · {host(m.items[0].host)}
                </small>
              </span>
              <b>{fmt(m.total)}</b>
            </div>
          ))}
          {!models.length && <small>Keine Modellmessung</small>}
        </Parts>
        <Parts title="Aufrufe nach Aufgabe">
          {tasks.map((t) => (
            <div className="agent-part" key={t.name}>
              <span>{t.name}</span>
              <b>{fmt(t.total)}</b>
            </div>
          ))}
        </Parts>
        <Parts title="Tokenverteilung">
          {(
            [
              ['Eingabe ohne Cache', 'input'],
              ['Cache gelesen', 'cached'],
              ['Cache geschrieben', 'write'],
              ['Ausgabe', 'output'],
              ['davon Reasoning', 'reasoning'],
            ] as const
          ).map(([label, key]) => (
            <div className="agent-part" key={key}>
              <span>{label}</span>
              <b>{fmt(total(key))}</b>
            </div>
          ))}
        </Parts>
      </div>
      <div className="agent-scope">
        <small>Zuletzt gemessen · {moment(recent(rows))}</small>
        {tools.length > 0 && (
          <button className="link" onClick={() => open(profile.id, selected)}>
            {fmt(calls(tools))} MCP-Aufrufe ansehen <ArrowUpRight size={15} />
          </button>
        )}
      </div>
    </div>
  )
}

function Hermes({ profiles, open }: { profiles: Profile[]; open: (id: string, session?: string) => void }) {
  const [selected, select] = useState('')
  const [sort, order] = useState('calls')
  const all = profiles.flatMap((p) => p.usage)
  const apiCalls = calls(all)
  const ranking = profiles.map((p) => ({
    ...p,
    calls: calls(p.usage),
    tokens: tokens(p.usage),
    mcp: calls(p.tools),
    last: recent(p.usage),
  }))
  const value = (p: (typeof ranking)[number]) =>
    sort === 'tokens' ? p.tokens : sort === 'mcp' ? p.mcp : sort === 'last' ? p.last : p.calls
  ranking.sort((a, b) => value(b) - value(a) || a.name.localeCompare(b.name))
  return (
    <>
      <div className="agent-metrics">
        <Metric name="Hermes-Profile" value={profiles.length} />
        <Metric name="API-Aufrufe" value={apiCalls} />
        <Metric name="Tokens inkl. Cache" value={tokens(all)} compact />
        <Metric name="MCP-Aufrufe" value={calls(profiles.flatMap((p) => p.tools))} />
      </div>
      <section className="agent-table">
        <div className="agent-scope">
          <h2>API-Nutzung pro Profil</h2>
          <Choices
            label="Profile sortieren"
            value={sort}
            onChange={order}
            options={[
              ['calls', 'Meiste API-Aufrufe'],
              ['tokens', 'Meiste Tokens'],
              ['mcp', 'Meiste MCP-Aufrufe'],
              ['last', 'Zuletzt genutzt'],
            ]}
          />
        </div>
        <div className="agent-row agent-head">
          <span>Profil</span>
          <span>Anbieter und Modell</span>
          <span>API-Aufrufe</span>
          <span>Tokens</span>
          <span>MCP</span>
          <span />
        </div>
        {ranking.map((p) => {
          const models = grouped(p.usage, (r) => r.model),
            providers = grouped(p.usage, (r) => r.provider)
          const top = models[0]?.name
          return (
            <div className="agent-item" key={p.id}>
              <button
                type="button"
                className="agent-row agent-action"
                aria-expanded={selected === p.id}
                onClick={() => select(selected === p.id ? '' : p.id)}
              >
                <span>
                  <b>{p.label}</b>
                  <Bar value={p.calls} total={apiCalls} />
                </span>
                <span>
                  {providers.map((q) => provider(q.name)).join(', ') || '–'}
                  <small title={top}>
                    {top ? display(top).replace(/^nvidia\//, '') : '–'}
                    {models.length > 1 ? ' +' + (models.length - 1) : ''}
                  </small>
                </span>
                <b>{fmt(p.calls)}</b>
                <span title={fmt(p.tokens)}>{fmt(p.tokens, true)}</span>
                <span>{fmt(p.mcp)}</span>
                <ChevronRight size={16} />
              </button>
              {selected === p.id && <ProfileDetail profile={p} open={open} />}
            </div>
          )
        })}
        {!ranking.length && <p className="agent-empty">Noch keine Hermes-Profile synchronisiert.</p>}
      </section>
      <p className="agent-note">
        Ein Profil öffnen für Endpunkt, Modelle, Aufgaben und Subagenten. Die Zähler umfassen auch
        Hintergrundaufgaben. Hermes meldet hier keine verlässlichen Rechnungsbeträge. Die Codex-Limits bleiben
        getrennt.
      </p>
    </>
  )
}

function Mcp({
  rows,
  profiles,
  source,
  change,
  session,
  setSession,
}: {
  rows: Call[]
  profiles: Profile[]
  source: string
  change: (v: string) => void
  session: string
  setSession: (v: string) => void
}) {
  const [search, find] = useState('')
  const [selected, select] = useState('')
  const [role, setRole] = useState('')
  const [collapsed, collapse] = useState('')
  const query = search.trim().toLowerCase()
  const filtered = rows.filter(
    (r) =>
      (!source || r.source === source || (source === 'hermes' && r.source !== 'codex')) &&
      (!role || r.sub === (role === 'sub')) &&
      (!session || (session === 'main' ? !r.sub : r.session === session)) &&
      [r.server, r.tool, r.actor].join(' ').toLowerCase().includes(query),
  )
  const known = filtered.reduce((n, r) => n + (r.completed ?? 0) + (r.failed ?? 0), 0)
  const failed = (items: Call[]) => items.reduce((n, r) => n + (r.failed ?? 0), 0)
  const servers = grouped(filtered, (r) => r.server)
  const total = calls(filtered)
  return (
    <>
      <div className="agent-metrics">
        <Metric name="MCP-Dienste" value={servers.length} />
        <Metric
          name="Benannte Werkzeuge"
          value={count(
            filtered.filter((r) => r.tool !== 'unknown'),
            (r) => r.server + '/' + r.tool,
          )}
        />
        <Metric name="MCP-Aufrufe" value={total} />
        <Metric name="Bestätigte Fehler" value={known ? failed(filtered) : null} />
      </div>
      <section className="agent-table">
        <div className="mcp-filters">
          <Choices
            label="MCP-Quelle"
            className="mcp-sources"
            searchable
            value={source}
            onChange={(v) => {
              change(v)
              setSession('')
              select('')
            }}
            options={[
              ['', 'Alle Quellen'],
              ['codex', 'Codex'],
              ['hermes', 'Hermes · alle Profile'],
              ...profiles.map((p): [string, string] => [p.id, p.label]),
            ]}
          />
          {session ? (
            <button className="link" onClick={() => setSession('')}>
              {session === 'main' ? 'Hauptagent' : 'Subagent · ' + session.slice(0, 6)} ×
            </button>
          ) : (
            <Choices
              label="Agententyp"
              value={role}
              onChange={setRole}
              options={[
                ['', 'Alle Agenten'],
                ['main', 'Ohne Subagenten'],
                ['sub', 'Nur Subagenten'],
              ]}
            />
          )}
          <label className="mcp-search">
            <Search size={16} />
            <input
              aria-label="MCP durchsuchen"
              type="search"
              placeholder="Dienst, Werkzeug oder Profil"
              value={search}
              onChange={(e) => {
                collapse('')
                find(e.target.value)
              }}
            />
          </label>
        </div>
        {(source || role || session || search) && (
          <button
            className="link reset-mcp"
            onClick={() => {
              change('')
              setSession('')
              setRole('')
              find('')
              select('')
              collapse('')
            }}
          >
            Alle Filter zurücksetzen
          </button>
        )}
        <div className="agent-row mcp-row agent-head">
          <span>Dienst</span>
          <span>Verwendet von</span>
          <span>Werkzeuge</span>
          <span>Aufrufe</span>
          <span>Fehler</span>
          <span />
        </div>
        {servers.map((g) => {
          const actors = grouped(g.items, (r) => r.actor)
          const opened = query ? collapsed !== g.name : selected === g.name
          const active = g.items.some((r) => !r.disabled)
          return (
            <div className="agent-item" key={g.name}>
              <button
                className="agent-row mcp-row agent-action"
                aria-expanded={opened}
                onClick={() => (query ? collapse(opened ? g.name : '') : select(opened ? '' : g.name))}
              >
                <span>
                  <b>{display(g.name)}</b>
                  {!active && <small>Deaktiviert</small>}
                  <Bar value={g.total} total={total} />
                </span>
                <span>
                  {actors[0].name}
                  {actors.length > 1 ? ' +' + (actors.length - 1) : ''}
                  <small>{moment(recent(g.items))}</small>
                </span>
                <span>
                  {count(
                    g.items.filter((r) => r.tool !== 'unknown'),
                    (r) => r.tool,
                  )}
                </span>
                <b>{fmt(g.total)}</b>
                <span className={failed(g.items) ? 'mcp-error' : ''}>
                  {g.items.some((r) => r.completed || r.failed) ? fmt(failed(g.items)) : '–'}
                </span>
                <ChevronRight size={16} />
              </button>
              {opened && (
                <div className="agent-open tool-list">
                  {grouped(g.items, (r) => r.tool).map((t) => (
                    <div className="tool-item" key={t.name}>
                      <div>
                        <b>{display(t.name)}</b>
                        {t.items.some((r) => r.disabled) && (
                          <small>
                            {t.items.every((r) => r.disabled) ? 'Deaktiviert' : 'Teilweise deaktiviert'}
                          </small>
                        )}
                        <small>Zuletzt · {moment(recent(t.items))}</small>
                      </div>
                      <div>
                        {grouped(
                          t.items,
                          (r) =>
                            r.actor +
                            (r.sub
                              ? ' · Subagent'
                              : r.kind === 'guardian'
                                ? ' · Prüfung'
                                : r.kind === 'system'
                                  ? ' · System'
                                  : ''),
                        ).map((a) => (
                          <small key={a.name}>
                            {a.name} · {fmt(a.total)}
                          </small>
                        ))}
                      </div>
                      <span>
                        <b>{fmt(t.total)}</b>
                        {failed(t.items) > 0 && (
                          <small className="mcp-error">{fmt(failed(t.items))} Fehler</small>
                        )}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )
        })}
        {!servers.length && <p className="agent-empty">Keine erfassten MCP-Aufrufe für diese Auswahl.</p>}
      </section>
      <p className="agent-note">
        Status für {fmt(known)} von {fmt(total)} Aufrufen bekannt.{' '}
        {filtered.some((r) => r.tool === 'unknown') &&
          'Aufrufe ohne sicheren Werkzeugnamen zählen nur zur Aufrufsumme. '}{' '}
        Hermes meldet Werkzeugaufrufe ohne verlässlichen Erfolgsstatus. Gezählt werden direkt protokollierte
        Aufrufe. Ein Dienst kann weitere, hier unsichtbare Anfragen auslösen.
      </p>
    </>
  )
}

const hideDisabled = () => localStorage.getItem('hideDisabledTools') !== 'no'
export function activityTotals(reports: AgentReport[]) {
  const profiles = reports.flatMap((r) => r.hermes)
  const hide = hideDisabled()
  const tools = [...reports.flatMap((r) => r.codex), ...profiles.flatMap((p) => p.tools)].filter(
    (t) => !hide || !t.disabled,
  )
  return {
    api: reports.some((r) => r.synced.hermes) ? calls(profiles.flatMap((p) => p.usage)) : null,
    mcp: reports.some((r) => r.synced.codex || r.synced.hermes) ? calls(tools) : null,
    profiles: profiles.length,
    servers: count(tools, (t) => t.server),
    hide,
  }
}
export function Agents({
  reports,
  devices,
  mcp,
  filter,
  open,
}: {
  reports: AgentReport[]
  devices: Data['devices']
  mcp: boolean
  filter?: { id: string; session: string }
  open: (id: string, session?: string) => void
}) {
  const [hide, setHide] = useState(hideDisabled)
  const [source, change] = useState(filter?.id ?? '')
  const [session, setSession] = useState(filter?.session ?? '')
  const show = (r: AgentTool) => !hide || !r.disabled
  const profiles = reports.flatMap((r) =>
    r.hermes.map((p) => ({
      ...p,
      id: r.device_id + '/' + p.name,
      label:
        p.name +
        (reports.filter((o) => o.hermes.some((v) => v.name === p.name)).length > 1
          ? ' · ' + devices.find((d) => d.id === r.device_id)?.name
          : ''),
      tools: p.tools.filter(show),
    })),
  )
  const rows: Call[] = [
    ...reports.flatMap((r) =>
      r.codex
        .filter(show)
        .map((t) => ({ ...t, source: 'codex', actor: t.project ? 'Codex · ' + t.project : 'Codex' })),
    ),
    ...profiles.flatMap((p) => p.tools.map((t) => ({ ...t, source: p.id, actor: p.label }))),
  ]
  const measured: AgentCount[] = mcp ? rows : profiles.flatMap((p) => p.usage)
  const first = measured.reduce((n, r) => (!r.first ? n : Math.min(n, r.first)), Infinity)
  const end = recent(measured)
  const disabled = reports
    .flatMap((r) => [
      ...(mcp && (!source || source === 'codex') ? r.codex : []),
      ...r.hermes
        .filter((p) => !mcp || !source || source === 'hermes' || source === r.device_id + '/' + p.name)
        .flatMap((p) => p.tools),
    ])
    .filter((r) => r.disabled && (!session || (session === 'main' ? !r.sub : r.session === session)))
  const sync = reports.flatMap((r) => Object.values(r.synced))
  const last = sync.length ? Math.min(...sync) : 0
  return (
    <div className="agents-page">
      <div className="agent-toolbar">
        <div className="agent-range">
          <span>
            Gesamter Zeitraum
            {Number.isFinite(first) && end > 0 ? ' · ' + date(day(first)) + ' – ' + date(day(end)) : ''}
          </span>
          <span className={last && now() - last > 600 ? 'mcp-error' : ''}>
            {last
              ? (now() - last > 600 ? 'Stand veraltet · ' : 'Synchronisiert · ') + moment(last)
              : 'Noch keine Messungen'}
          </span>
        </div>
        {(mcp || disabled.length > 0) && (
          <label className="check">
            <input
              type="checkbox"
              checked={hide}
              onChange={(e) => {
                setHide(e.target.checked)
                localStorage.setItem('hideDisabledTools', e.target.checked ? 'yes' : 'no')
              }}
            />
            Deaktivierte Werkzeuge ausblenden
            {disabled.length > 0 ? ' (' + fmt(calls(disabled)) + ' Aufrufe)' : ''}
          </label>
        )}
      </div>
      {mcp ? (
        <Mcp
          rows={rows}
          profiles={profiles}
          source={source}
          change={change}
          session={session}
          setSession={setSession}
        />
      ) : (
        <Hermes profiles={profiles} open={open} />
      )}
    </div>
  )
}
