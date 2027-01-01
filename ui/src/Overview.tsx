import { modelName, tr } from './i18n'
import { Choices } from './Choices'
import { revealChart } from './motion'
import { useState, useMemo, useRef, type ReactNode } from 'react'
import {
  X,
  ArrowUpRight,
  ArrowLeft,
  ChevronRight,
  ChevronLeft,
  FolderClosed,
  MonitorSmartphone,
  History,
  Maximize2,
  Minimize2,
  Activity,
  ChartPie,
  MessagesSquare,
  Database,
  Cpu,
  Bot,
  Unplug,
} from 'lucide-react'
import {
  type Data,
  type Usage,
  sum,
  day,
  date,
  shortDate,
  shift,
  fmt,
  pct,
  money,
  ratio,
  delta,
  ranking,
  chatName,
  now,
  groups,
  hour,
  kind,
} from './data'
import { activityTotals } from './Agents'
import { Planner } from './Planner'
import type { Open, Save } from './browse'

type Props = {
  source: string
  save: Save
  busy: boolean
  data: Data
  rows: Usage[]
  prev: Usage[]
  go: (n: number, limit?: string) => void
  open: Open
  picker: ReactNode
  period: string[]
  pending?: string
  selected: number
  choose: (j: number) => void
}

type Grain = 'month' | 'day' | 'hour' | 'minute'
type Span = { grain: Grain; first: string; last: string; label: string }
type Slice = { name: string; color: string; matches: (r: Usage) => boolean }
type Interaction = {
  span?: Span
  select: (span?: Span) => void
  slice?: Slice
  clear: () => void
  subset: Usage[]
}

function bucket(ts: number, grain: Grain) {
  switch (grain) {
    case 'minute':
      return hour(ts)
    case 'hour':
      return hour(ts).slice(0, 2) + ':00'
    case 'month':
      return day(ts).slice(0, 7)
    case 'day':
      return day(ts)
  }
}
const weekdays = [tr('So'), tr('Mo'), tr('Di'), tr('Mi'), tr('Do'), tr('Fr'), tr('Sa')]
function ActivityBars({
  rows,
  period,
  interaction,
}: {
  rows: Usage[]
  period: string[]
  interaction: Interaction
}) {
  const { span, select, slice, clear } = interaction
  const drag = useRef<{ start: number; end: number; moved: boolean; id: number; previous?: Span } | null>(
    null,
  )
  const anchor = useRef<number | null>(null)
  const [picked, pick] = useState<string>()
  const start = period[0] || day(rows[0]?.ts),
    end = period[1] || day()
  const [zoom, focusHour] = useState<string | null>()
  const n = 1 + Math.round((Date.parse(end) - Date.parse(start)) / 86400000)
  const daily = n === 1,
    grouped = n > 93
  const byHour = useMemo(() => (daily ? groups(rows, (r) => hour(r.ts).slice(0, 2)) : []), [daily, rows])
  const hourPicker = useRef<HTMLButtonElement>(null)
  const changeHour = (next: string | null, keyboard = false) => {
    pick(undefined)
    select()
    anchor.current = null
    focusHour(next)
    if (keyboard) requestAnimationFrame(() => hourPicker.current?.focus({ preventScroll: true }))
  }
  const latest = byHour.at(-1)
  const detail =
    daily && zoom === undefined && span?.grain === 'minute'
      ? span.first.slice(0, 2)
      : daily && zoom === undefined && span?.grain !== 'hour' && latest && latest[1].length >= 5
        ? latest[0]
        : zoom && byHour.some(([h]) => h === zoom)
          ? zoom
          : null
  const hourIndex = byHour.findIndex(([h]) => h === detail)
  const before = byHour[hourIndex - 1]?.[0]
  const after = byHour[hourIndex + 1]?.[0]
  const label = (index: number) => {
    if (detail) return detail + ':' + String(index).padStart(2, '0')
    if (daily) return String(index).padStart(2, '0') + ':00'
    if (grouped) {
      const m = +start.slice(5, 7) - 1 + index
      return String(+start.slice(0, 4) + Math.floor(m / 12)) + '-' + String((m % 12) + 1).padStart(2, '0')
    }
    return shift(start, index)
  }
  const slots = detail
    ? 60
    : daily
      ? 24
      : grouped
        ? (+end.slice(0, 4) - +start.slice(0, 4)) * 12 + +end.slice(5, 7) - +start.slice(5, 7) + 1
        : n
  const grain: Grain = detail ? 'minute' : daily ? 'hour' : grouped ? 'month' : 'day'
  const selectedHour = byHour.find(([h]) => h === detail)?.[1]
  const bins = useMemo(
    () => groups(detail ? (selectedHour ?? []) : rows, (r) => bucket(r.ts, grain)),
    [rows, selectedHour, detail, grain],
  )
  const values = useMemo(() => new Map(bins.map(([k, v]) => [k, sum(v)])), [bins])
  const parts = useMemo(
    () => (slice ? new Map(bins.map(([k, v]) => [k, sum(v.filter(slice.matches))])) : null),
    [bins, slice],
  )
  const labels = Array.from({ length: Math.max(0, slots) }, (_, i) => label(i))
  const max = Math.max(1, ...Array.from(values.values(), (n) => n || 0))
  const selected = picked && labels.includes(picked) ? picked : undefined
  const full = (k: string) => (daily ? k + tr(' Uhr') : grouped ? k.split('-').reverse().join('/') : date(k))
  const tick = (k: string) =>
    detail
      ? k
      : daily
        ? k.slice(0, 2)
        : grouped
          ? k.slice(-2) + '/' + k.slice(2, 4)
          : slots === 7
            ? weekdays[new Date(k).getUTCDay()]
            : shortDate(k)
  const ticks = slots <= 7 ? slots : daily ? 6 : 5
  const highlight = selected ?? bucket(now(), grain)
  const mark = (a: number, b: number) => {
    const first = labels[Math.min(a, b)],
      last = labels[Math.max(a, b)]
    const label =
      grain === 'hour'
        ? first + ' – ' + last.slice(0, 2) + tr(':59 Uhr')
        : a === b
          ? full(first)
          : daily
            ? first + ' – ' + last + tr(' Uhr')
            : full(first) + ' – ' + full(last)
    select({ grain, first, last, label })
  }
  const inRange = (k: string) => !span || (k >= span.first && k <= span.last)
  const cancelDrag = () => {
    if (drag.current?.moved) select(drag.current.previous)
    drag.current = null
    pick(undefined)
  }
  const focusIndex = Math.max(0, labels.indexOf(highlight))
  const [unit, factor] =
    max >= 1e9
      ? [tr('Mrd.'), 1e9]
      : max >= 1e6
        ? [tr('Mio.'), 1e6]
        : max >= 1000
          ? [tr('Tsd.'), 1000]
          : ['', 1]
  const scale = (Math.ceil((max / factor) * 2) / 2) * factor
  const value = selected ? values.get(selected) : null
  return (
    <>
      {daily && (
        <div className="chart-zoom">
          <button
            ref={hourPicker}
            className={'plain ' + (detail ? 'day-back' : 'hour-entry')}
            onClick={() => changeHour(detail ? null : (byHour.at(-1)?.[0] ?? null), true)}
          >
            {detail ? (
              <>
                <ArrowLeft size={14} /> {tr('Ganzer Tag')}
              </>
            ) : (
              <>
                {tr('Letzte aktive Stunde')} <ChevronRight size={14} />
              </>
            )}
          </button>
          {detail ? (
            <>
              <small className="hour-total">{fmt(sum(selectedHour ?? []), true)} Tokens</small>
              <div className="hour-step" role="group" aria-label={tr('Stunde anzeigen')}>
                <button
                  type="button"
                  disabled={!before}
                  title={tr('Vorherige aktive Stunde')}
                  aria-label={tr('Vorherige aktive Stunde')}
                  onClick={() => changeHour(before)}
                >
                  <ChevronLeft size={16} />
                </button>
                <b aria-live="polite">
                  {detail}:00 – {detail}:59
                </b>
                <button
                  type="button"
                  disabled={!after}
                  title={tr('Nächste aktive Stunde')}
                  aria-label={tr('Nächste aktive Stunde')}
                  onClick={() => changeHour(after)}
                >
                  <ChevronRight size={16} />
                </button>
              </div>
            </>
          ) : (
            <small>{tr('Stundenbalken anklicken')}</small>
          )}
        </div>
      )}
      <div className="plot">
        <div className="bars-chart" onMouseLeave={() => pick(undefined)}>
          {[1, 0.5, 0].map((t) => (
            <div key={t} className="rule" style={{ bottom: 100 * t + '%' }}>
              <small>
                {fmt((t * scale) / factor)} {t ? unit : ''}
              </small>
            </div>
          ))}
          <div
            className="columns"
            ref={revealChart}
            key={detail ?? 'range'}
            role="group"
            aria-label={tr('Tokenverbrauch nach Zeit')}
            aria-description={tr(
              'Zum Markieren ziehen oder Umschalt und Pfeiltasten verwenden. Escape hebt die Auswahl auf.',
            )}
            onPointerMove={(e) => {
              const d = drag.current
              if (!d || d.id !== e.pointerId) return
              const box = e.currentTarget.getBoundingClientRect()
              const pos = Math.max(
                0,
                Math.min(slots - 1, Math.floor((slots * (e.clientX - box.left)) / box.width)),
              )
              if (pos === d.end) return
              d.moved = true
              d.end = pos
              pick(undefined)
              mark(d.start, pos)
            }}
            onPointerCancel={cancelDrag}
          >
            {labels.map((k, i) => {
              const v = values.get(k)
              const drill = daily && !detail && v != null
              const part = parts?.get(k)
              const inside = inRange(k)
              return (
                <button
                  key={k}
                  className="column"
                  data-active={highlight === k}
                  data-detail={!!detail}
                  data-range={span ? inside : undefined}
                  data-sliced={!!slice}
                  aria-pressed={!!span && inside}
                  onMouseEnter={() => pick(k)}
                  onFocus={() => pick(k)}
                  onPointerDown={(e) => {
                    if (e.button !== 0 || !e.isPrimary) return
                    drag.current = { id: e.pointerId, start: i, end: i, moved: false, previous: span }
                    anchor.current = i
                    e.currentTarget.setPointerCapture(e.pointerId)
                    pick(k)
                  }}
                  onPointerUp={(e) => {
                    if (drag.current?.id === e.pointerId) {
                      if (drag.current.moved) pick(undefined)
                      drag.current.id = -1
                    }
                  }}
                  onBlur={() => pick(undefined)}
                  data-zoom={drill}
                  tabIndex={i === focusIndex ? 0 : -1}
                  onKeyDown={(e) => {
                    if (e.key === 'Escape') {
                      if (span || slice) {
                        clear()
                        anchor.current = null
                        pick(undefined)
                      } else if (detail) changeHour(null, true)
                      else pick(undefined)
                      return
                    }
                    const target = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: slots - 1 }[e.key]
                    if (target === undefined) return
                    e.preventDefault()
                    const pos = Math.max(0, Math.min(slots - 1, target))
                    if (e.shiftKey) {
                      if (!span || anchor.current == null) anchor.current = i
                      mark(anchor.current, pos)
                    } else anchor.current = pos
                    const next = e.currentTarget.parentElement?.children[pos] as HTMLButtonElement
                    next?.focus({ preventScroll: true })
                  }}
                  onClick={(e) => {
                    const moved = e.detail !== 0 && drag.current?.moved
                    drag.current = null
                    if (moved) return
                    if (drill) changeHour(k.slice(0, 2), e.detail === 0)
                    else if (v != null) {
                      if (span?.first === k && span.last === k) select()
                      else mark(i, i)
                    } else pick(k)
                  }}
                  aria-label={
                    full(k) +
                    ', ' +
                    (v == null ? tr('keine Messung') : fmt(v) + ' Tokens') +
                    (drill ? tr(', Minuten anzeigen') : '')
                  }
                >
                  <span
                    style={{
                      height: v == null ? '0px' : 'max(3px,' + (100 * v) / scale + '%)',
                      animationDelay: (230 * i) / slots + 'ms',
                    }}
                  >
                    {slice && part != null && !!v && (
                      <i style={{ height: (100 * part) / v + '%', background: slice.color }} />
                    )}
                  </span>
                </button>
              )
            })}
          </div>
          {selected && (
            <span
              className="plot-tip"
              style={{
                left: Math.min(76, Math.max(24, ((labels.indexOf(selected) + 0.5) / slots) * 100)) + '%',
              }}
            >
              {full(selected)} · {value != null ? fmt(value) + ' Tokens' : tr('Keine Messung')}
              {slice && value != null && (
                <small>
                  {slice.name} · {fmt(parts?.get(selected) ?? 0)}
                </small>
              )}
            </span>
          )}
          <div className="x-axis">
            {Array.from({ length: ticks }, (_, j) => {
              const i = detail
                ? j * 10
                : daily
                  ? j * 4
                  : Math.round((j * (slots - 1)) / Math.max(ticks - 1, 1))
              return (
                <small key={j} style={{ left: ((i + 0.5) * 100) / slots + '%' }}>
                  {tick(labels[i])}
                </small>
              )
            })}
          </div>
        </div>
      </div>
    </>
  )
}
function UsageChart({
  pending,
  selected,
  choose,
  period,
  rows,
  prev,
  picker,
  data,
  open,
  go,
  interaction,
}: Props & { interaction: Interaction }) {
  const { span, slice, clear, subset } = interaction
  const cost = useMemo(() => (span || slice ? sum(subset, 'eur') : null), [span, slice, subset])
  const [exact, show] = useState(false)
  const { stats } = data
  const total = useMemo(() => sum(rows), [rows])
  const change = useMemo(() => delta(total, sum(prev)), [total, prev])
  const start = period[0] || day(rows[0]?.ts)
  const selectionTitle = [
    span?.label ?? (selected === 0 ? tr('Heute') : selected === 1 ? tr('Gestern') : tr('Zeitraum')),
    slice?.name,
  ]
    .filter(Boolean)
    .join(' · ')
  const values = [stats.today, stats.yesterday, stats.week, stats.month]
  const ids = [0, 1, 10, 5]
  const estimates = [
    stats.api_cost.today,
    stats.api_cost.yesterday,
    stats.api_cost.week,
    stats.api_cost.month,
  ]
  return (
    <div className="panel trend-panel">
      <div className="chart-head">
        <h2>
          <Activity />
          {tr('Tokenverbrauch')}
        </h2>
        <div className="chart-actions">
          <button
            className="plain"
            aria-label={exact ? tr('Kurzform') : tr('Exakte Werte')}
            title={exact ? tr('Kurzform') : tr('Exakte Werte')}
            onClick={() => show(!exact)}
          >
            {exact ? <Minimize2 /> : <Maximize2 />}
          </button>
          {picker}
        </div>
      </div>
      <div className={'time-totals' + (exact ? ' exact' : '')}>
        {[tr('Heute'), tr('Gestern'), tr('Diese Woche'), tr('Dieser Monat')].map((title, i) => (
          <button key={title} aria-pressed={selected === ids[i]} onClick={() => choose(ids[i])}>
            <small>{title}</small>
            <b>{fmt(values[i], !exact)}</b>
            <small
              className="api-inline"
              title={
                estimates[i].partial ? tr('API-Schätzung für den bepreisten Anteil') : tr('API-Schätzung')
              }
            >
              API {estimates[i].eur == null ? '–' : '≈ ' + money(estimates[i].eur, 'EUR')}
              {estimates[i].partial && estimates[i].eur != null ? '*' : ''}
            </small>
          </button>
        ))}
      </div>
      {estimates.some((e) => e.partial && e.eur != null) && (
        <small className="api-partial">{tr('* Teilbetrag für berechenbare Tokens')}</small>
      )}
      {selected === 9 && (
        <button className="link" onClick={() => open('range', '')}>
          {date(start)} – {date(period[1])} {tr('ändern')}
        </button>
      )}
      {pending ? (
        <div role="status" className="loading-range">
          {pending}
        </div>
      ) : rows.length ? (
        <ActivityBars key={start + period[1]} rows={rows} period={period} interaction={interaction} />
      ) : (
        <p className="empty-chart">{tr('Keine Messungen im gewählten Zeitraum.')}</p>
      )}
      {!pending &&
        (span || slice ? (
          <div className="chart-footer linked-summary">
            <span className="selection-label" title={selectionTitle}>
              {selectionTitle}
            </span>
            <b aria-live="polite">
              {subset.length ? fmt(sum(subset), !exact) + ' Tokens' : tr('Keine Messung')}
            </b>
            {cost != null && (
              <small>
                ≈ {money(cost, 'EUR')}
                {subset.some((e) => e.eur == null) ? '*' : ''}
              </small>
            )}
            <button
              className="plain"
              aria-label={tr('Auswahl aufheben')}
              title={tr('Auswahl aufheben')}
              onClick={clear}
            >
              <X />
            </button>
          </div>
        ) : (
          <div className="chart-footer">
            <button className="plain" onClick={() => go(3)}>
              <b>{fmt(total, !exact)} Tokens</b>
              <ArrowUpRight />
            </button>
            <small className="drag-tip">{tr('Ziehen zum Markieren')}</small>
            {change != null && (
              <small>
                {change > 0 ? '+' : ''}
                {pct(change)} {tr('zur Vorperiode')}
              </small>
            )}
          </div>
        ))}
    </div>
  )
}

const segments = ['var(--signal)', 'var(--series2)', 'var(--series3)', 'var(--series4)', 'var(--series5)']
const by = [
  (e: Usage) => e.project,
  (e: Usage) => modelName(e.model || tr('Unbekannt')),
  (e: Usage) => kind[e.kind],
  (e: Usage) => e.device,
]
const labels = [tr('Projekte'), tr('Modelle'), tr('Sitzungstypen'), tr('Geräte'), tr('Modelle · Gesamt')]

const distributionOptions = [FolderClosed, Cpu, MessagesSquare, MonitorSmartphone, History].map(
  (Icon, i): [string, string, ReactNode] => [String(i), labels[i], <Icon size={15} aria-hidden="true" />],
)
function LinkedCharts(props: Props) {
  const { rows, data, pending, go, open } = props
  const [preferred, setPreferred] = useState(() => {
    const saved = localStorage.getItem('distribution')
    if (saved && /^[0-4]$/.test(saved)) return Number(saved)
    return localStorage.getItem('allTimeModels') === 'no' || !data.stats.model_history.all.count ? 0 : 4
  })
  const [span, setSpan] = useState<Span>()
  const [pinned, pin] = useState<string>()
  const [over, hover] = useState<string>()
  const mode = data.local && preferred === 3 ? 0 : span && preferred === 4 ? 1 : preferred
  const select = (next?: Span) => {
    setSpan(next)
    pin(undefined)
    hover(undefined)
  }
  const key = by[mode === 4 ? 1 : mode]
  const grain = span?.grain
  const grouped = useMemo(() => (grain ? groups(rows, (r) => bucket(r.ts, grain)) : []), [rows, grain])
  const scoped = useMemo(
    () => (span ? grouped.filter(([k]) => k >= span.first && k <= span.last).flatMap(([, v]) => v) : rows),
    [span, grouped, rows],
  )
  const report = data.stats.model_history.all
  const all = useMemo(
    () => (mode === 4 ? report.models.map((m) => ({ name: m.name, value: m.total })) : ranking(scoped, key)),
    [mode, report, scoped, key],
  )
  const total = useMemo(
    () => (mode === 4 ? (report.summary?.total ?? null) : sum(scoped)),
    [scoped, mode, report],
  )
  const combined = all.slice(4).reduce((sum, m) => sum + (m.value ?? 0), 0)
  const top = all.length > 5 ? [...all.slice(0, 4), { name: tr('Weitere'), value: combined }] : all
  const focus = over ?? pinned
  const active = top.find((t) => t.name === focus)
  const selectedIndex = top.findIndex((t) => t.name === pinned)
  const slice = useMemo<Slice | undefined>(() => {
    if (pinned == null || selectedIndex < 0) return
    const more = all.length > 5 && selectedIndex === 4
    const names = new Set(all.slice(0, 4).map((t) => t.name))
    return {
      name: pinned,
      color: segments[selectedIndex],
      matches: (e) => (more ? !names.has(key(e)) : key(e) === pinned),
    }
  }, [pinned, selectedIndex, all, key])
  const subset = useMemo(() => (slice ? scoped.filter(slice.matches) : scoped), [slice, scoped])
  const clear = () => select()
  const toggle = (name: string) => {
    pin(name === pinned ? undefined : name)
    hover(undefined)
  }
  let offset = 0
  return (
    <div
      className="results"
      id="verbrauch-diagramme"
      tabIndex={-1}
      onKeyDown={(e) => {
        if (e.key === 'Escape' && (span || slice)) clear()
      }}
    >
      <UsageChart {...props} interaction={{ span, select, slice, clear, subset }} />
      <div className="panel breakdown-panel">
        <div className="chart-head">
          <h2>
            <ChartPie />
            {tr('Verteilung')}
          </h2>
          <Choices
            label={tr('Verteilung nach')}
            className="distribution-tabs"
            value={String(mode)}
            options={data.local ? distributionOptions.filter(([id]) => id !== '3') : distributionOptions}
            onChange={(v) => {
              if (+v === 4) setSpan(undefined)
              setPreferred(+v)
              pin(undefined)
              localStorage.setItem('distribution', v)
              hover(undefined)
            }}
          />
        </div>
        {pending && mode !== 4 ? (
          <div className="loading-range">{pending}</div>
        ) : !total ? (
          <p className="empty-chart">{tr('Keine Messungen im gewählten Zeitraum.')}</p>
        ) : (
          <div className="composition" key={mode} ref={revealChart} onMouseLeave={() => hover(undefined)}>
            <div className="donut">
              <svg
                viewBox="0 0 116 116"
                fill="none"
                strokeWidth="13"
                transform="rotate(-90)"
                role="img"
                aria-label={tr('Tokenanteile nach ') + labels[mode]}
              >
                {top.map(({ name, value }, i) => {
                  const percent = ((value ?? 0) / total) * 100
                  const base = offset
                  offset += percent
                  const gap = top.length > 1 ? Math.min(percent * 0.15, 0.8) : 0
                  return (
                    <circle
                      key={i}
                      cx="58"
                      cy="58"
                      r="49"
                      pathLength="100"
                      style={{ animationDelay: i * 66 + 'ms' }}
                      data-selected={focus === name}
                      stroke={segments[i]}
                      strokeDasharray={Math.max(0, percent - gap) + ' 100'}
                      strokeDashoffset={-base}
                      opacity={!active || focus === name ? 1 : 0.38}
                      onMouseEnter={() => hover(name)}
                      onClick={() => toggle(name)}
                    >
                      <title>
                        {name} {tr('· Im Verbrauch hervorheben')}
                      </title>
                    </circle>
                  )
                })}
              </svg>
              <span>
                <b>{active ? pct(ratio(active.value, total)) : mode === 4 ? report.count : all.length}</b>
                <small>{active ? tr('Anteil') : mode === 4 ? tr('Modelle') : labels[mode]}</small>
              </span>
            </div>
            <div className="legend-list">
              {top.map(({ name, value }, i) => (
                <button
                  key={i}
                  data-focus={name === focus}
                  data-pinned={name === pinned}
                  title={tr('Leertaste zum Hervorheben im Verbrauch')}
                  onKeyDown={(e) => {
                    if (e.key === ' ') {
                      e.preventDefault()
                      toggle(name)
                    }
                  }}
                  onFocus={() => hover(name)}
                  onMouseEnter={() => hover(name)}
                  onBlur={() => hover(undefined)}
                  onClick={() =>
                    mode === 4
                      ? go(9, all.length > 5 && i === 4 ? undefined : name)
                      : mode === 0 && !span
                        ? all.length > 5 && i === 4
                          ? go(1)
                          : open('project', name)
                        : toggle(name)
                  }
                >
                  <span className="legend-dot" style={{ background: segments[i] }} />
                  <span className="truncate" title={mode === 4 ? modelName(name) : name}>
                    {mode === 4 ? modelName(name) : name}
                  </span>
                  <b>{pct(ratio(value, total))}</b>
                  <span className="mini-track">
                    <i
                      style={{
                        width: ratio(value, total) + '%',
                        background: segments[i],
                        animationDelay: i * 58 + 'ms',
                      }}
                    />
                  </span>
                  <small>{fmt(value, true)}</small>
                </button>
              ))}
            </div>
          </div>
        )}
        {(!pending || mode === 4) && (
          <div className="chart-footer">
            <small>
              {fmt(total, true)} Tokens{mode === 4 ? tr(' gesamt') : span ? tr(' · Auswahl') : ''}
            </small>
            {span ? (
              <button className="plain" onClick={clear}>
                {tr('Zurücksetzen')} <X />
              </button>
            ) : (
              <button className="plain" onClick={() => go([1, 9, 2, 7, 9][mode])}>
                {mode === 1 ? tr('Modelle gesamt') : tr('Alle anzeigen')} <ArrowUpRight />
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export function Overview(props: Props) {
  const { data, save, busy, go, rows, open } = props
  const chats = ranking(
    rows.filter((r) => r.kind === 'chat'),
    (r) => r.chat,
  )
  const cost = sum(rows, 'eur')
  const history = data.stats.model_history.all
  const activity = activityTotals(data.agents ?? [])
  const totals = [
    {
      label: tr('Modelle'),
      icon: Cpu,
      value: history.summary ? fmt(history.count) : '–',
      info: fmt(history.summary?.total ?? null, true) + ' Tokens',
      page: 9,
    },
    {
      label: 'Hermes',
      icon: Bot,
      value: fmt(activity.api),
      info:
        tr('API-Aufrufe · ') + activity.profiles + (activity.profiles === 1 ? tr(' Profil') : tr(' Profile')),
      page: 10,
    },
    {
      label: 'MCP',
      icon: Unplug,
      value: fmt(activity.mcp),
      info: tr('Aufrufe · ') + activity.servers + (activity.servers === 1 ? tr(' Dienst') : tr(' Dienste')),
      page: 11,
    },
  ]
  return (
    <div className="brief">
      <Planner data={data} busy={busy} save={save} go={go} />
      <div className="all-activity" role="group" aria-label={tr('Gesamter Zeitraum')}>
        <small>{tr('Gesamt')}</small>
        {totals.map(({ label, icon: Icon, value, info, page }) => (
          <button
            key={label}
            onClick={() => go(page)}
            title={
              page === 11 && activity.hide
                ? tr('Gesamt ohne deaktivierte Werkzeuge')
                : tr('Gesamter Zeitraum')
            }
          >
            <Icon />
            <span>
              <span>
                {label} <b>{value}</b>
              </span>
              <small>{value === '–' ? tr('Noch keine Daten') : info}</small>
            </span>
            <ArrowUpRight />
          </button>
        ))}
      </div>
      <LinkedCharts key={props.source + '|' + props.period.join('/')} {...props} />
      {!props.pending && (
        <div className="bottomline">
          <button onClick={() => go(2)}>
            <MessagesSquare />
            {chats.length} {chats.length === 1 ? tr('Chat') : tr('Chats')}
          </button>
          <button onClick={() => go(3)}>
            <Database />
            {pct(ratio(sum(rows, 'cached'), sum(rows, 'input')))} Cache
          </button>
          {chats.length > 0 && (
            <button onClick={() => open('chat', chats[0].name)}>
              {tr('Größter Chat ·')} {chatName(chats[0].items[0])} · {fmt(chats[0].value, true)}{' '}
              <ChevronRight />
            </button>
          )}
          <button onClick={() => go(4, 'selected')}>
            {cost == null
              ? tr('API-Preise ansehen')
              : 'API ≈ ' + money(cost, 'EUR') + (rows.some((r) => r.eur == null) ? tr(' · Teilbetrag') : '')}
            <ArrowUpRight />
          </button>
        </div>
      )}
    </div>
  )
}
