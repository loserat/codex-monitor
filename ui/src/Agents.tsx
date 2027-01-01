import { tr, language } from './i18n'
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
const display = (s: string) => (s === 'unknown' ? tr('Unbekannt') : s)
const provider = (s: string) =>
  ({
    nvidia: 'NVIDIA',
    openai: 'OpenAI',
    anthropic: 'Anthropic',
    openrouter: 'OpenRouter',
    xai: 'xAI',
    'x-ai': 'xAI',
    grok: 'xAI · Grok',
  })[s] ?? display(s)
const host = (s: string) =>
  s === 'custom' ? tr('Eigener Endpunkt') : s === 'local' ? tr('Lokal') : s || tr('Endpunkt unbekannt')
const task = (s: string) =>
  ({
    prompt_suggestion: tr('Eingabevorschläge'),
    background_review: tr('Hintergrundprüfung'),
    approval: tr('Freigaben'),
    vision: tr('Bildanalyse'),
    compression: tr('Komprimierung'),
    title_generation: tr('Titel'),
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
  const tasks = grouped(rows, (u) => (u.task ? task(u.task) : u.sub ? tr('Subagenten') : tr('Hauptagent')))
  const total = (key: 'input' | 'cached' | 'write' | 'output' | 'reasoning') =>
    rows.reduce((v, r) => v + r[key], 0)
  return (
    <div className="agent-open">
      <div className="agent-scope">
        <b>
          {fmt(calls(rows))} {tr('API-Aufrufe ·')} {fmt(tokens(rows))} Tokens
        </b>
        {sub.length > 0 && (
          <Choices
            label={tr('Agent auswählen')}
            className="agent-selection"
            searchable
            value={selected}
            onChange={choose}
            options={[
              [
                '',
                language === 'en'
                  ? `Total incl. ${sub.length} subagents`
                  : `Gesamt inkl. ${sub.length} Subagenten`,
              ],
              ['main', tr('Nur Hauptagent')],
              ...sub.map((x): [string, string] => [x.name, tr('Subagent · ') + x.name.slice(0, 6)]),
            ]}
          />
        )}
      </div>
      <div className="agent-breakdown">
        <Parts title={tr('API und Modell')}>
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
          {!models.length && <small>{tr('Keine Modellmessung')}</small>}
        </Parts>
        <Parts title={tr('Aufrufe nach Aufgabe')}>
          {tasks.map((t) => (
            <div className="agent-part" key={t.name}>
              <span>{t.name}</span>
              <b>{fmt(t.total)}</b>
            </div>
          ))}
        </Parts>
        <Parts title={tr('Tokenverteilung')}>
          {(
            [
              [tr('Eingabe ohne Cache'), 'input'],
              [tr('Cache gelesen'), 'cached'],
              [tr('Cache geschrieben'), 'write'],
              [tr('Ausgabe'), 'output'],
              [tr('davon Reasoning'), 'reasoning'],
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
        <small>
          {tr('Zuletzt gemessen ·')} {moment(recent(rows))}
        </small>
        {tools.length > 0 && (
          <button className="link" onClick={() => open(profile.id, selected)}>
            {fmt(calls(tools))} {tr('MCP-Aufrufe ansehen')} <ArrowUpRight size={15} />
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
        <Metric name={tr('Hermes-Profile')} value={profiles.length} />
        <Metric name={tr('API-Aufrufe')} value={apiCalls} />
        <Metric name={tr('Tokens inkl. Cache')} value={tokens(all)} compact />
        <Metric name={tr('MCP-Aufrufe')} value={calls(profiles.flatMap((p) => p.tools))} />
      </div>
      <section className="agent-table">
        <div className="agent-scope">
          <h2>{tr('API-Nutzung pro Profil')}</h2>
          <Choices
            label={tr('Profile sortieren')}
            value={sort}
            onChange={order}
            options={[
              ['calls', tr('Meiste API-Aufrufe')],
              ['tokens', tr('Meiste Tokens')],
              ['mcp', tr('Meiste MCP-Aufrufe')],
              ['last', tr('Zuletzt genutzt')],
            ]}
          />
        </div>
        <div className="agent-row agent-head">
          <span>{tr('Profil')}</span>
          <span>{tr('Anbieter und Modell')}</span>
          <span>{tr('API-Aufrufe')}</span>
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
        {!ranking.length && <p className="agent-empty">{tr('Noch keine Hermes-Profile synchronisiert.')}</p>}
      </section>
      <p className="agent-note">
        {tr(
          'Ein Profil öffnen für Endpunkt, Modelle, Aufgaben und Subagenten. Die Zähler umfassen auch Hintergrundaufgaben. Hermes meldet hier keine verlässlichen Rechnungsbeträge. Die Codex-Limits bleiben getrennt.',
        )}
      </p>
    </>
  )
}

function Mcp({
  local,
  rows,
  profiles,
  source,
  change,
  session,
  setSession,
}: {
  local?: Data['local']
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
        <Metric name={tr('MCP-Dienste')} value={servers.length} />
        <Metric
          name={tr('Benannte Werkzeuge')}
          value={count(
            filtered.filter((r) => r.tool !== 'unknown'),
            (r) => r.server + '/' + r.tool,
          )}
        />
        <Metric name={tr('MCP-Aufrufe')} value={total} />
        <Metric name={tr('Bestätigte Fehler')} value={known ? failed(filtered) : null} />
      </div>
      <section className="agent-table">
        <div className="mcp-filters">
          <Choices
            label={tr('MCP-Quelle')}
            className="mcp-sources"
            searchable
            value={source}
            onChange={(v) => {
              change(v)
              setSession('')
              select('')
            }}
            options={[
              ['', tr('Alle Quellen')],
              ...(!local || local.enabled.codex ? [['codex', 'Codex'] as [string, string]] : []),
              ...(!local || local.enabled.hermes
                ? [['hermes', tr('Hermes · alle Profile')] as [string, string]]
                : []),
              ...profiles.map((p): [string, string] => [p.id, p.label]),
            ]}
          />
          {session ? (
            <button className="link" onClick={() => setSession('')}>
              {session === 'main' ? tr('Hauptagent') : tr('Subagent · ') + session.slice(0, 6)} ×
            </button>
          ) : (
            <Choices
              label={tr('Agententyp')}
              value={role}
              onChange={setRole}
              options={[
                ['', tr('Alle Agenten')],
                ['main', tr('Ohne Subagenten')],
                ['sub', tr('Nur Subagenten')],
              ]}
            />
          )}
          <label className="mcp-search">
            <Search size={16} />
            <input
              aria-label={tr('MCP durchsuchen')}
              type="search"
              placeholder={tr('Dienst, Werkzeug oder Profil')}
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
            {tr('Alle Filter zurücksetzen')}
          </button>
        )}
        <div className="agent-row mcp-row agent-head">
          <span>{tr('Dienst')}</span>
          <span>{tr('Verwendet von')}</span>
          <span>{tr('Werkzeuge')}</span>
          <span>{tr('Aufrufe')}</span>
          <span>{tr('Fehler')}</span>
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
                  {!active && <small>{tr('Deaktiviert')}</small>}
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
                            {t.items.every((r) => r.disabled)
                              ? tr('Deaktiviert')
                              : tr('Teilweise deaktiviert')}
                          </small>
                        )}
                        <small>
                          {tr('Zuletzt ·')} {moment(recent(t.items))}
                        </small>
                      </div>
                      <div>
                        {grouped(
                          t.items,
                          (r) =>
                            r.actor +
                            (r.sub
                              ? tr(' · Subagent')
                              : r.kind === 'guardian'
                                ? tr(' · Prüfung')
                                : r.kind === 'system'
                                  ? tr(' · System')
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
                          <small className="mcp-error">
                            {fmt(failed(t.items))} {tr('Fehler')}
                          </small>
                        )}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )
        })}
        {!servers.length && (
          <p className="agent-empty">{tr('Keine erfassten MCP-Aufrufe für diese Auswahl.')}</p>
        )}
      </section>
      <p className="agent-note">
        {tr('Status für')} {fmt(known)} {tr('von')} {fmt(total)} {tr('Aufrufen bekannt.')}{' '}
        {filtered.some((r) => r.tool === 'unknown') &&
          tr('Aufrufe ohne sicheren Werkzeugnamen zählen nur zur Aufrufsumme. ')}{' '}
        {tr(
          'Hermes meldet Werkzeugaufrufe ohne verlässlichen Erfolgsstatus. Gezählt werden direkt protokollierte Aufrufe. Ein Dienst kann weitere, hier unsichtbare Anfragen auslösen.',
        )}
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
  local,
  onSource,
  reports,
  devices,
  mcp,
  filter,
  open,
}: {
  reports: AgentReport[]
  local?: Data['local']
  onSource: (id: string) => void
  devices: Data['devices']
  mcp: boolean
  filter?: { id: string; session: string }
  open: (id: string, session?: string) => void
}) {
  const [hide, setHide] = useState(hideDisabled)
  const [choice, change] = useState(filter?.id ?? '')
  const source = local ? (filter?.id ?? '') : choice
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
            {tr('Gesamter Zeitraum')}
            {Number.isFinite(first) && end > 0 ? ' · ' + date(day(first)) + ' – ' + date(day(end)) : ''}
          </span>
          <span className={last && now() - last > 600 ? 'mcp-error' : ''}>
            {last
              ? (now() - last > 600 ? tr('Stand veraltet · ') : tr('Synchronisiert · ')) + moment(last)
              : tr('Noch keine Messungen')}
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
            {tr('Deaktivierte Werkzeuge ausblenden')}
            {disabled.length > 0 ? ' (' + fmt(calls(disabled)) + tr(' Aufrufe)') : ''}
          </label>
        )}
      </div>
      {mcp ? (
        <Mcp
          rows={rows}
          profiles={profiles}
          source={source}
          local={local}
          change={local ? onSource : change}
          session={session}
          setSession={setSession}
        />
      ) : (
        <Hermes profiles={profiles} open={open} />
      )}
    </div>
  )
}
