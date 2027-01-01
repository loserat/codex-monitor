import { tr, locale, language, known } from './i18n'
export type N = number | null
export type Usage = {
  id: string
  chat: string
  parent: string | null
  project: string
  path_id: string
  title: string | null
  kind: 'chat' | 'agent' | 'system' | 'guardian'
  model: string | null
  effort: string | null
  task: string | null
  ts: number
  input: N
  cached: N
  write: N
  output: N
  reasoning: N
  total: N
  device: string
  device_id: string
  eur: N
  usd: N
  price_basis?: 'standard' | 'long' | 'custom' | null
  previous: boolean
}
export type Limit = {
  ts: number
  key: string
  used: N
  minutes: N
  reset: N
  credits: N
  plan: string | null
  extra: N
}
export type Project = { name: string; group: string; hidden: boolean }
export type Settings = {
  schedule?: import('./plan').Schedule
  prices: {
    date: string
    model: string
    input: number
    cached: number
    write?: number
    output: number
    currency: string
  }[]
  rates: { date: string; eur_per_usd: number }[]
  bookings: { date: string; label: string; amount: number; currency: string; kind: string }[]
  disabled: string[]
  read: string[]
  projects: Record<string, Project>
}
export type ModelStats = {
  first: number
  last: number
  total: number
  input: N
  output: N
  cached: N
  reasoning: N
  sessions: number
  projects: number
  days: number
  months: Record<string, number>
}
export type ModelEntry = ModelStats & { name: string }
export type ModelReport = { models: ModelEntry[]; summary: ModelStats | null; count: number }
export type ModelHistory = { all: ModelReport; chats: ModelReport }
export type AgentCount = { session: string; sub: boolean; calls: number; first: N; last: N }
export type AgentUse = AgentCount & {
  provider: string
  host: string
  model: string
  task: string
  input: number
  output: number
  cached: number
  write: number
  reasoning: number
}
export type AgentTool = AgentCount & {
  server: string
  tool: string
  disabled: boolean
  completed?: number
  failed?: number
  project?: string
  kind?: Usage['kind']
}
export type AgentProfile = { name: string; usage: AgentUse[]; tools: AgentTool[] }
export type AgentReport = {
  device_id: string
  synced: { codex?: number; hermes?: number }
  hermes: AgentProfile[]
  codex: AgentTool[]
}
type Estimates = Record<'today' | 'yesterday' | 'week' | 'month', { eur: N; partial: boolean }>
export type AgentSource = 'codex' | 'hermes' | 'claude'
export type Data = {
  local?: {
    enabled: Record<AgentSource, boolean>
    available: Record<AgentSource, boolean>
    observed: number | null
    codex_providers: string[]
    codex_excluded: string[]
    providers: string[]
    excluded: string[]
  } | null
  api_reference: {
    date: string
    fx_date: string
    usd_per_eur: number
    threshold: number
    prices: Record<string, { input: number; cached: number; output: number; write: N; long: boolean }>
  }
  agents?: AgentReport[]
  codex_reset?: import('./GlobalResets').ResetFeed
  events: Usage[]
  unmeasured: Usage[]
  limits: Limit[]
  limit_count?: number
  limit_recent?: Limit[]
  limit_summary?: Record<string, { first: number; count: number }>
  settings: Settings
  ca_sha256: string | null
  collector_origin?: string | null
  projects: (Project & {
    path_id: string
    original: string
    display: string
    device_id: string
    device: string
    assignment: Partial<Project>
  })[]
  devices: {
    id: string
    name: string
    last: N
    quality: Record<string, number>
    revoked: boolean
    stats: {
      api_cost: Estimates
      today: N
      yesterday: N
      week: N
      month: N
      first: N
      projects: number
      chats: number
      last_activity: N
      model_history: ModelHistory
    }
  }[]
  news: {
    id: string
    title: string
    ts: number
    category: string
    summary: string
    source: string
    url: string
    version?: string | null
    relevant: boolean
  }[]
  alerts: { id: string; type: string; text: string; ts: number }[]
  stats: {
    api_cost: Estimates
    saved: N
    model_history: ModelHistory
    resets?: { ts: number; key: string; early: boolean }[]
    today: N
    yesterday: N
    week: N
    month: N
    first: N
    forecasts: Record<string, { hour: N; day: N; budget: N; exhaust: N; risk: string }>
    news_failed: string[]
    news_ts: N
  }
}
export const kind = { chat: tr('Chat'), system: 'System', agent: 'Subagent', guardian: 'Guardian' }
export const notices: Record<string, string> = {
  '50': '50 %',
  '75': '75 %',
  '90': '90 %',
  '95': '95 %',
  '100': '100 %',
  reset: tr('Reset erkannt'),
  soon: tr('Reset steht bevor'),
  early: tr('Möglicher Sonderreset'),
  news: tr('Relevante Meldung'),
  global_reset: tr('Globaler Sonderreset gemeldet'),
  high: tr('Hoher Verbrauch'),
  source: tr('Datenquelle ausgefallen'),
  sync: tr('Synchronisierung gestört'),
}
export const ranges = [
  tr('Heute'),
  tr('Gestern'),
  tr('7 Tage'),
  tr('30 Tage'),
  tr('90 Tage'),
  tr('Dieser Monat'),
  tr('Letzter Monat'),
  tr('Dieses Jahr'),
  tr('Gesamt'),
  tr('Eigener Zeitraum'),
  tr('Diese Woche'),
]
export const fields = {
  total: tr('Tokens gesamt'),
  input: tr('Eingabe'),
  cached: tr('Davon Cache'),
  write: tr('Cache Write'),
  output: tr('Ausgabe'),
  reasoning: tr('Davon Reasoning'),
  eur: tr('API-Vergleich (EUR)'),
  usd: tr('API-Vergleich (USD)'),
}
export type Field = keyof typeof fields
export const now = () => Math.floor(Date.now() / 1000)
const tz = 'Europe/Berlin'
const dayFmt = new Intl.DateTimeFormat('sv-SE', { timeZone: tz })
const momentFmt = new Intl.DateTimeFormat(locale, {
  timeZone: tz,
  dateStyle: 'medium',
  timeStyle: 'short',
})
const hourFmt = new Intl.DateTimeFormat(locale, {
  timeZone: tz,
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})
const preciseFmt = new Intl.DateTimeFormat(locale, {
  timeZone: tz,
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hourCycle: 'h23',
})
export const preciseTime = (ts: number) => preciseFmt.format(ts * 1000)
export const preciseMoment = (ts: number) => date(day(ts)) + ' · ' + preciseTime(ts)
const integer = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 })
const short = new Intl.NumberFormat(locale, { notation: 'compact', maximumFractionDigits: 2 })
export const day = (ts = now()) => dayFmt.format(ts * 1000)
export const date = (iso: string) =>
  iso
    .split('-')
    .reverse()
    .join(language === 'en' ? '/' : '.')
export const shortDate = (iso: string) => date(iso).slice(0, language === 'en' ? 5 : 6)
export const moment = (ts: N) => (ts ? momentFmt.format(ts * 1000) : tr('Nicht verfügbar'))
export const hour = (ts: number) => hourFmt.format(ts * 1000)
export const fmt = (n: N, compact = false) => (n == null ? '–' : (compact ? short : integer).format(n))
export const pct = (n: N) => (n == null ? '–' : fmt(n) + ' %')
export const money = (n: N, currency: string) =>
  n == null
    ? '–'
    : n.toLocaleString(locale, {
        style: 'currency',
        currency,
        maximumFractionDigits: Math.abs(n) < 1 ? 4 : 2,
      })
export const shift = (d: string, n: number) =>
  new Date(Date.parse(d) + n * 86400000).toISOString().slice(0, 10)
export function range(i: number, custom: string[], today = day()) {
  const month = today.slice(0, 7) + '-01'
  if (i === 1) return [shift(today, -1), shift(today, -1)]
  if (i === 6) return [shift(month, -1).slice(0, 7) + '-01', shift(month, -1)]
  if (i === 9) return custom
  if (i === 10) return [shift(today, -((new Date(today).getUTCDay() + 6) % 7)), today]
  return [
    [
      today,
      '',
      shift(today, -6),
      shift(today, -29),
      shift(today, -89),
      month,
      '',
      today.slice(0, 4) + '-01',
      '',
    ][i],
    today,
  ]
}
export const count = (rows: Usage[], field: keyof Usage) =>
  new Set(rows.map((r) => r[field]).filter(Boolean)).size
export function sum(rows: Usage[], key: Field = 'total'): N {
  let total = 0,
    known = false
  for (const row of rows)
    if (row[key] != null) {
      total += row[key]
      known = true
    }
  return known ? total : null
}
export const ratio = (n: N, d: N) => (n == null || !d ? null : (n * 100) / d)
export const delta = (n: N, d: N) => (n == null || !d ? null : ((n - d) * 100) / d)
export const groups = <T>(rows: T[], key: (row: T) => string) => {
  const map = new Map<string, T[]>()
  for (const row of rows) {
    const k = key(row)
    if (!map.has(k)) map.set(k, [])
    map.get(k)!.push(row)
  }
  return Array.from(map.entries())
}
export const ranking = (rows: Usage[], key: (r: Usage) => string, field: Field = 'total') =>
  groups(rows, key)
    .map(([name, items]) => ({ name, items, value: sum(items, field) }))
    .sort((a, b) => (b.value ?? -1) - (a.value ?? -1))
export const chatName = (r: Usage) => r.title || kind[r.kind] + ' · ' + r.chat.slice(0, 8)
export const order = (a: { ts: number }, b: { ts: number }) => a.ts - b.ts
export const limitName = (l: Limit) =>
  l.minutes === 300
    ? tr('5-Stunden-Limit')
    : l.minutes === 10080
      ? tr('Wochenlimit')
      : l.minutes
        ? l.minutes % 60 === 0
          ? fmt(l.minutes / 60) + tr('-Stunden-Limit')
          : fmt(l.minutes) + tr('-Minuten-Limit')
        : l.key
export const toggle = (list: string[], id: string) =>
  list.includes(id) ? list.filter((x) => x !== id) : [...list, id]
export async function api(path: string, body?: object, signal?: AbortSignal) {
  const res = await fetch(
    '/api/' + path,
    body
      ? {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-Monitor': '1' },
          body: JSON.stringify(body),
        }
      : { cache: 'no-store', signal },
  )
  if (res.status === 401) throw new Error('401')
  if (res.status === 429) throw new Error(tr('Zu viele Versuche. Bitte eine Minute warten.'))
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}))
    throw new Error(
      typeof detail.detail === 'string'
        ? known(detail.detail)
        : tr('Anfrage fehlgeschlagen (') + res.status + ')',
    )
  }
  return res.status === 204 ? {} : res.json()
}
