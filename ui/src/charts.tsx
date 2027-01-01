import { tr, known } from './i18n'
import { motionAllowed, revealChart } from './motion'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { ResetPanel } from './GlobalResets'
import { Choices } from './Choices'
import './chart-choices.css'
import { quotaState, timeLeftAtSample, recentPace, quotaHistory, type HistoryRange } from './quota'
import { init, use } from 'echarts/core'
import { LineChart, BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'
import { Activity, CalendarDays, CalendarRange, History, ChevronRight, Clock3 } from 'lucide-react'
import {
  count,
  type Data,
  type Usage,
  type Limit,
  type Field,
  type N,
  groups,
  ranking,
  fmt,
  day,
  hour,
  shortDate,
  pct,
  sum,
  ratio,
  delta,
  now,
  moment,
  preciseTime,
  preciseMoment,
  limitName,
  order,
  money,
  chatName,
  shift,
  fields,
} from './data'
use([LineChart, BarChart, GridComponent, TooltipComponent, SVGRenderer])
export function Card({
  name,
  action,
  children,
  cls = '',
}: {
  name: string
  action?: ReactNode
  children: ReactNode
  cls?: string
}) {
  return (
    <section className={cls}>
      <div className="row hd">
        <h2>{name}</h2>
        {action}
      </div>
      {children}
    </section>
  )
}
export const Empty = ({ children = tr('Keine Daten im Zeitraum') }: { children?: ReactNode }) => (
  <p className="empty">{children}</p>
)
const colors = ['--signal', '--series2', '--series4', '--series3', '--series5', '--blue']
export function Series({
  values,
  unit = 'Tokens',
  color = colors[0],
  bars = false,
  timestamps,
}: {
  timestamps?: number[]
  values: [string, N][]
  unit?: string
  color?: string
  bars?: boolean
}) {
  const ref = useRef<HTMLDivElement>(null)
  const instance = useRef<ReturnType<typeof init> | null>(null)
  const points = JSON.stringify([values, timestamps])
  const show = values.some((p) => p[1] != null)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const chart = init(el, null, { renderer: 'svg' })
    instance.current = chart
    const resize = new ResizeObserver(() => {
      if (el.clientWidth !== chart.getWidth() || el.clientHeight !== chart.getHeight()) chart.resize()
    })
    resize.observe(el)
    return () => {
      resize.disconnect()
      chart.dispose()
      instance.current = null
    }
  }, [show])
  useEffect(() => {
    const chart = instance.current
    if (!chart) return
    const draw = () => {
      const css = getComputedStyle(document.body)
      const muted = css.getPropertyValue('--muted')
      const seriesColor = css.getPropertyValue(color).trim()
      // ECharts gradients need a concrete color, including when CSS minifies #rrggbb to #rgb.
      const hex =
        seriesColor.length === 4
          ? '#' +
            seriesColor
              .slice(1)
              .split('')
              .map((v) => v + v)
              .join('')
          : seriesColor
      const currency = unit === fields.eur ? 'EUR' : unit === fields.usd ? 'USD' : null
      chart.setOption({
        animation: motionAllowed() && !document.querySelector('.theme-editor[open]'),
        animationDuration: 640,
        animationDurationUpdate: 360,
        animationEasing: 'cubicOut',
        animationEasingUpdate: 'cubicInOut',
        tooltip: {
          trigger: 'axis',
          confine: true,
          renderMode: 'richText',
          backgroundColor: css.getPropertyValue('--ink'),
          borderWidth: 0,
          textStyle: { color: css.getPropertyValue('--surface') },
          valueFormatter: (v: N) => (currency ? money(v, currency) : fmt(v)),
          axisPointer: {
            label: {
              formatter: (p: { value: string | number }) =>
                timestamps ? preciseMoment(+p.value / 1000) : String(p.value),
            },
          },
        },
        grid: { left: 4, right: 16, top: 14, bottom: 9, containLabel: true },
        xAxis: {
          type: timestamps ? 'time' : 'category',
          data: timestamps ? undefined : values.map((p) => p[0]),
          boundaryGap: timestamps ? ['0%', '0%'] : bars,
          axisLabel: {
            color: muted,
            hideOverlap: true,
            margin: 15,
            ...(timestamps
              ? {
                  formatter: (t: number) =>
                    timestamps.at(-1)! - timestamps[0] < 86400000 ? hour(t / 1000) : shortDate(day(t / 1000)),
                }
              : {}),
          },
          axisTick: { show: false },
          axisLine: { show: false },
        },
        yAxis: {
          type: 'value',
          max: timestamps ? 100 : undefined,
          splitNumber: 4,
          axisLabel: {
            color: muted,
            formatter: (v: number) => (currency ? money(v, currency) : fmt(v, true)),
          },
          splitLine: { lineStyle: { color: css.getPropertyValue('--line'), type: 'dashed' } },
        },
        series: [
          {
            name: unit,
            type: bars ? 'bar' : 'line',
            data: values.map((p, i) => (timestamps ? [timestamps[i], p[1]] : p[1])),
            barMaxWidth: 36,
            showAllSymbol: values.length < 35,
            showSymbol: values.length < 35 || values.some((v) => v[1] == null),
            symbol: 'circle',
            symbolSize: 6,
            smooth: timestamps ? false : 0.22,
            smoothMonotone: 'x',
            lineStyle: { width: 3 },
            itemStyle: { color: seriesColor, borderRadius: [5, 5, 0, 0] },
            areaStyle: {
              color: {
                type: 'linear',
                x: 0,
                y: 0,
                x2: 0,
                y2: 1,
                colorStops: [
                  { offset: 0, color: hex + '5a' },
                  { offset: 1, color: hex + '04' },
                ],
              },
            },
          },
        ],
      })
    }
    draw()
    const observer = new MutationObserver(draw)
    observer.observe(document.documentElement, {
      attributeFilter: ['data-tone', 'data-palette', 'data-motion', 'style'],
    })
    const motion = matchMedia('(prefers-reduced-motion: reduce)')
    motion.addEventListener('change', draw)
    return () => {
      motion.removeEventListener('change', draw)
      observer.disconnect()
    }
  }, [points, color, unit, bars, show])
  return show ? (
    <div
      ref={ref}
      className="chart"
      role="img"
      aria-label={unit + tr(' im Zeitverlauf, ') + values.length + tr(' Messpunkte')}
    />
  ) : (
    <Empty />
  )
}
export function Trend({
  rows,
  prev = [],
  initial = 'total',
  fine = false,
  period,
}: {
  rows: Usage[]
  prev?: Usage[]
  initial?: Field
  fine?: boolean
  period?: string[]
}) {
  const [field, set] = useState<Field>(initial)
  const value = sum(rows, field),
    change = delta(value, sum(prev, field))
  const first = period?.[0] || day(rows[0]?.ts),
    last = period?.[1] || day(rows.at(-1)?.ts)
  const hourly = first === last
  const monthly = Date.parse(last) - Date.parse(first) > 180 * 86400000
  const key = (e: Usage) =>
    fine
      ? moment(e.ts)
      : hourly
        ? hour(e.ts).slice(0, 2) + ':00'
        : monthly
          ? day(e.ts).slice(0, 7)
          : day(e.ts)
  const data = new Map(groups(rows, key).map(([k, v]) => [k, sum(v, field)]))
  const days: string[] = []
  if (!fine && !hourly && !monthly)
    for (let k = first; k <= last && days.length < 185; k = shift(k, 1)) days.push(k)
  const labels = days.length
    ? days
    : hourly && !fine
      ? Array.from({ length: 24 }, (_, i) => String(i).padStart(2, '0') + ':00')
      : [...data.keys()]
  return (
    <Card cls="metric-chart" name={initial === 'total' ? tr('Verbrauchsverlauf') : tr('Kostenverlauf')}>
      <Choices
        label={tr('Messwert')}
        className="metric-options"
        value={field}
        onChange={(v) => set(v as Field)}
        options={Object.entries(fields)}
      />
      <div className="flex items-center gap-3 flex-wrap">
        <strong>
          {field === 'eur' || field === 'usd' ? money(value, field.toUpperCase()) : fmt(value, true)}
        </strong>
        {change != null && (
          <small>
            {change > 0 ? '+' : ''}
            {pct(change)} {tr('zur Vorperiode')}
          </small>
        )}
      </div>
      <Series
        values={labels.map((k) => [days.length ? shortDate(k) : k, data.get(k) ?? null])}
        unit={fields[field]}
        bars={monthly || (hourly && !fine)}
      />
      {rows.some((r) => r[field] == null) && (
        <small>{tr('Nur bekannte Werte enthalten. Fehlende Messungen bilden Lücken.')}</small>
      )}
    </Card>
  )
}
export function Bars({
  rows,
  by,
  name,
  select,
  field = 'total',
}: {
  rows: Usage[]
  by: (e: Usage) => string
  name: string
  select?: (k: string) => void
  field?: Field
}) {
  const [open, set] = useState(''),
    [all, more] = useState(false)
  const entries = ranking(rows, by, field),
    total = sum(rows, field)
  return (
    <Card
      name={name}
      action={
        entries.length > 5 ? (
          <button className="link" onClick={() => more(!all)}>
            {all ? tr('Weniger') : tr('Alle ') + entries.length}
          </button>
        ) : (
          <small>
            {entries.length} {tr('aktiv')}
          </small>
        )
      }
    >
      {!entries.length && <Empty />}
      {entries.slice(0, all ? undefined : 5).map(({ name: k, value, items }, i) => (
        <button
          className="bar"
          key={k}
          title={k}
          onClick={() => (select ? select(k) : set(open === k ? '' : k))}
        >
          <span className="row">
            <span className="truncate">{k}</span>
            <b>{field === 'total' ? fmt(value, true) : money(value, field.toUpperCase())}</b>
          </span>
          <span className="track">
            <span
              style={{
                width: (ratio(value, total) ?? 0) + '%',
                background: 'var(' + colors[i % colors.length] + ')',
              }}
            />
          </span>
          {select && entries.length <= 3 && (
            <small>
              {pct(ratio(value, total))} {tr('Anteil ·')} {count(items, 'chat')} {tr('Sitzungen')}
            </small>
          )}
          {open === k && (
            <small>
              {fmt(sum(items))} {tr('Tokens ·')} {pct(ratio(value, total))} {tr('Anteil')}
            </small>
          )}
        </button>
      ))}
    </Card>
  )
}
// Rerender at a window boundary even if the next data refresh is delayed.
export function useLimitExpiry(rows: Limit[]) {
  const [tick, advance] = useState(0)
  useEffect(() => {
    const time = now()
    const newest = new Map(rows.map((r) => [r.key, r]))
    let next = Infinity
    for (const l of newest.values()) {
      for (const deadline of [l.reset, l.ts + 360, l.ts + Math.min(3600, (l.minutes ?? 0) * 6) + 1]) {
        if (deadline && deadline > time) next = Math.min(next, deadline)
      }
    }
    if (!Number.isFinite(next)) return
    const id = window.setTimeout(
      () => advance((x) => x + 1),
      Math.min(2147483647, next * 1000 - Date.now() + 30),
    )
    return () => window.clearTimeout(id)
  }, [rows, tick])
}

export function Countdown({ reset }: { reset: N }) {
  const [t, set] = useState(now)
  useEffect(() => {
    const id = setInterval(() => set(now()), 1000)
    return () => clearInterval(id)
  }, [])
  if (!reset) return <>{tr('Nicht verfügbar')}</>
  const d = reset - t
  return d <= 0 ? (
    <>{tr('Abgelaufen')}</>
  ) : (
    <>
      {d >= 86400 && Math.floor(d / 86400) + tr(' T ')}
      {[Math.floor(d / 3600) % 24, Math.floor(d / 60) % 60, d % 60]
        .map((n) => String(n).padStart(2, '0'))
        .join(':')}
    </>
  )
}
function LimitHistory({ rows, color, recent }: { rows: Limit[]; color: string; recent: boolean }) {
  const [choice, choose] = useState<HistoryRange>(recent ? '5h' : 'window')
  const last = rows.at(-1)!
  const time = now()
  const expired = !!last.reset && last.reset <= time
  const weekly = last.minutes === 10080 && !expired
  const range = !last.reset || !last.minutes ? 'all' : choice === '5h' && !weekly ? 'window' : choice
  const windows: [string, string][] = []
  if (last.reset && last.minutes)
    windows.push(['window', expired ? tr('Letztes Fenster') : tr('Aktuelles Fenster')])
  if (weekly && last.reset) windows.push(['5h', tr('Letzte 5 Std.')])
  windows.push(['all', tr('Gesamter Verlauf')])
  const data = quotaHistory(rows, range, time)
  const first = data[0],
    end = data.at(-1)
  const difference =
    first?.used != null && end?.used != null && range !== 'all' && end.ts > first.ts
      ? end.used - first.used
      : null
  const label = (ts: number) => (first && end && day(first.ts) === day(end.ts) ? preciseTime(ts) : moment(ts))
  return (
    <>
      <div className="quota-range">
        <b>{tr('Verbrauch')}</b>
        <Choices
          label={tr('Zeitraum für ') + limitName(last)}
          className="quota-options"
          value={range}
          onChange={(v) => choose(v as HistoryRange)}
          options={windows}
        />
      </div>
      <Series
        values={data.map((p) => [moment(p.ts), p.used])}
        timestamps={data.map((p) => p.ts * 1000)}
        unit={tr('Verbraucht in %')}
        color={color}
      />
      {difference != null && end && (
        <div className="quota-change">
          <small>
            {label(first.ts)} – {label(end.ts)}
          </small>
          <b>
            {difference > 0 ? '+' : ''}
            {fmt(difference)} {tr('Pkt.')}
          </b>
        </div>
      )}
    </>
  )
}

export function Limits({
  data,
  full,
  go,
  preferred,
}: {
  data: Data
  full?: boolean
  go: () => void
  preferred?: string
}) {
  useLimitExpiry(data.limits)
  const initialKey = preferred === 'codex/10080:5h' ? 'codex/10080' : preferred
  const time = now()
  const historical = (v: Limit[]) => Number(!['old', 'active'].includes(quotaState(v.at(-1), time)))
  const [expanded, expand] = useState('')
  const history = groups(data.limits, (l) => l.key)
    .map(([, v]) => v.sort(order))
    .sort(
      (a, b) =>
        Number(b[0].key === initialKey) - Number(a[0].key === initialKey) ||
        historical(a) - historical(b) ||
        (b.at(-1)?.minutes ?? 0) - (a.at(-1)?.minutes ?? 0),
    )
  const last = history
    .map((v) => v.at(-1)!)
    .sort(order)
    .at(-1)
  const current = history.filter((v) => !full || !historical(v))
  const past = full ? history.filter((v) => historical(v)) : []
  const [showPast, setPast] = useState(!current.length || past.some((v) => v[0].key === initialKey))
  const renderLimits = (list: Limit[][]) => (
    <div className="grid2 limits" data-single={full && list.length === 1}>
      {list.map((v, i) => {
        const l = v.at(-1)!,
          f = data.stats.forecasts?.[l.key],
          left = l.used == null ? null : Math.max(0, 100 - l.used)
        const stale = !!historical(v)
        const status = quotaState(l, time)
        const marker = !stale ? timeLeftAtSample(l, time) : null
        const pace = !stale && l.minutes === 10080 ? recentPace(v, time) : null
        const color = stale ? '--muted' : left != null && left <= 10 ? '--red' : colors[i % colors.length]
        return (
          <section key={l.key} className={stale ? 'historical' : ''}>
            <div className="limit-summary">
              <button
                title={full ? tr('Messdetails ein- oder ausblenden') : undefined}
                aria-expanded={full ? expanded === l.key : undefined}
                onClick={() => (full ? expand(expanded === l.key ? '' : l.key) : go())}
                className="quota"
              >
                <span className="gauge" ref={revealChart}>
                  <svg viewBox="0 0 120 120">
                    <circle cx="60" cy="60" r="52" stroke="var(--line)" />
                    <circle
                      cx="60"
                      cy="60"
                      r="52"
                      stroke={'var(' + color + ')'}
                      pathLength={100}
                      strokeDasharray={String(left ?? 0) + ' 100'}
                      strokeLinecap="round"
                      transform="rotate(-90 60 60)"
                    />
                  </svg>
                  <span>
                    <b className={fmt(left).length > 3 ? 'fractional' : ''}>
                      {left == null ? '–' : pct(left).replace(' ', '')}
                    </b>
                    <small>{stale ? tr('zuletzt frei') : tr('verfügbar')}</small>
                  </span>
                </span>
                <span className="grow">
                  <span className="row">
                    <b className="heading">{limitName(l)}</b>
                    {!full && <ChevronRight size={17} />}
                  </span>
                  <small>
                    {pct(l.used)} {tr('verbraucht')}
                    {marker != null && (
                      <span title={tr('Zeitmarke · Restzeit bei Messung')}>
                        {' '}
                        · {pct(100 - marker)} {tr('Zeit verstrichen')}
                      </span>
                    )}
                  </small>
                  <span className="timer">
                    <Clock3 size={15} color={'var(' + color + ')'} />
                    {stale ? (
                      status === 'expired' ? (
                        tr('Historisch')
                      ) : status === 'undated' ? (
                        tr('Reset unbekannt')
                      ) : (
                        tr('Nicht verfügbar')
                      )
                    ) : (
                      <Countdown reset={l.reset} />
                    )}
                  </span>
                  <small>Reset · {l.reset ? preciseMoment(l.reset) : '–'}</small>
                </span>
              </button>
              <div className="foot row">
                <small>
                  {l.key} · {l.plan || tr('Tarif unbekannt')}
                </small>
                <small>
                  {data.devices.some((d) => d.quality?.Live === l.ts && now() - l.ts < 360)
                    ? tr('Live-Abruf')
                    : status === 'old'
                      ? tr('Älterer Stand')
                      : tr('Stand')}{' '}
                  {preciseMoment(l.ts)}
                </small>
              </div>
              {full && expanded === l.key && (
                <p>
                  {fmt(v.length)} {tr('Messungen seit')} {moment(v[0].ts)} {tr('· Fenster')} {fmt(l.minutes)}{' '}
                  {tr('Minuten')}
                </p>
              )}
            </div>
            {full && (
              <div className="limit-graph">
                <LimitHistory
                  rows={v}
                  color={color}
                  recent={preferred === 'codex/10080:5h' && l.key === initialKey}
                />
              </div>
            )}
            {full && !stale && (
              <div className="limit-forecast">
                {pace && pace.delta != null && (
                  <div className="limit-pace">
                    <h3>{tr('Letzte 5 Stunden')}</h3>
                    <p>
                      <b>
                        +{fmt(pace.delta)} {tr('Pkt.')}
                      </b>{' '}
                      {tr('vom Wochenlimit')}
                    </p>
                    <small>
                      {hour(pace.points[0].ts)} – {hour(pace.points.at(-1)!.ts)} {tr('Uhr')}
                      {pace.hourly != null && tr(' · Aktuelles Tempo ') + fmt(pace.hourly) + tr(' Pkt./h')}
                    </small>
                  </div>
                )}
                {f ? (
                  <>
                    <h3>{tr('Prognose')}</h3>
                    <p>
                      {tr('Risiko vor dem Reset ·')} <b>{known(f.risk)}</b>
                    </p>
                    <p>
                      {fmt(f.hour)} {tr('Prozentpunkte pro Stunde')}
                      {(l.minutes ?? 0) >= 1440 ? ' · ' + fmt(f.day) + tr(' pro Tag') : ''}
                    </p>
                    <p>
                      {l.minutes === 10080
                        ? tr('Dein Tagesbudget mit Pausen steht auf der Übersicht.')
                        : (l.minutes ?? 0) < 1440
                          ? tr('Bis zum Reset verbleiben ') + fmt(left) + tr(' Prozentpunkte.')
                          : tr('Rechnerisch pro Tag · ') + fmt(f.budget) + tr(' Prozentpunkte')}
                    </p>
                    <p>
                      {f.exhaust
                        ? tr('Rechnerisch erschöpft am ') + moment(f.exhaust)
                        : tr('Bei gleichbleibendem Verbrauch reicht das Kontingent bis zum Reset.')}
                    </p>
                  </>
                ) : pace?.delta == null ? (
                  <p>{tr('Für eine Prognose fehlen noch Messwerte.')}</p>
                ) : null}
              </div>
            )}
          </section>
        )
      })}
    </div>
  )
  return (
    <>
      {full && preferred === 'global' && <ResetPanel data={data} />}
      {!last ? (
        <section>
          <Empty>{tr('Keine Kontingentdaten übermittelt')}</Empty>
        </section>
      ) : (
        <>
          {!!current.length && renderLimits(current)}
          {(past.length > 0 || last.credits != null || last.extra != null || !full) && (
            <div className="limit-tools">
              {past.length > 0 && (
                <button
                  className="archive-toggle"
                  aria-expanded={showPast}
                  onClick={() => setPast(!showPast)}
                >
                  <History size={16} /> {tr('Frühere Limits')} <b>{past.length}</b>
                  <ChevronRight size={16} />
                </button>
              )}
              {(last.credits != null || last.extra != null) && (
                <small>
                  {last.credits != null && (
                    <>
                      Credits <b>{fmt(last.credits)}</b>
                    </>
                  )}
                  {last.credits != null && last.extra != null && ' · '}
                  {last.extra != null && (
                    <>
                      {tr('Reset-Guthaben')} <b>{fmt(last.extra)}</b>
                    </>
                  )}
                </small>
              )}
              {!full && (
                <button className="link" onClick={go}>
                  {tr('Verlauf & Prognose')} <ChevronRight size={15} />
                </button>
              )}
            </div>
          )}
          {showPast && !!past.length && <div className="archive">{renderLimits(past)}</div>}
        </>
      )}
      {full && (
        <>
          {preferred !== 'global' && <ResetPanel data={data} />}
          <Card name={tr('Im Konto erkannte Resets')}>
            {data.stats.resets?.length ? (
              data.stats.resets.map((r, i) => (
                <div className="listline row" key={i}>
                  <b>{r.key}</b>
                  <span>{r.early ? tr('Möglicher vorzeitiger Reset') : tr('Reset erkannt')}</span>
                  <small>{moment(r.ts)}</small>
                </div>
              ))
            ) : (
              <Empty />
            )}
          </Card>
          <Card name={tr('Kontoverlauf')}>
            <HistoryList data={data} />
          </Card>
        </>
      )}
    </>
  )
}
function HistoryList({ data }: { data: Data }) {
  const [limit, set] = useState(15)
  const list = [...data.limits].sort((a, b) => b.ts - a.ts)
  return (
    <>
      {!list.length && <Empty />}
      {list.slice(0, limit).map((v, i) => (
        <div key={i} className="listline row">
          <span>
            {moment(v.ts)} · {v.key}
          </span>
          <b>{pct(v.used)}</b>
          <small>
            {v.plan || '–'} {tr('· Reset')} {moment(v.reset)}
          </small>
        </div>
      ))}
      {list.length > limit && <button onClick={() => set(limit + 50)}>{tr('Weitere Einträge')}</button>}
    </>
  )
}
export function Snapshot({ data }: { data: Data }) {
  const { today, yesterday, week, month } = data.stats
  return (
    <section className="metrics">
      {[Activity, History, CalendarDays, CalendarRange].map((Icon, i) => (
        <div key={i}>
          <small>
            <Icon size={16} />
            {[tr('Heute'), tr('Gestern'), tr('Diese Woche'), tr('Dieser Monat')][i]}
          </small>
          <b title={fmt([today, yesterday, week, month][i])}>
            {fmt([today, yesterday, week, month][i], true)}
          </b>{' '}
          <span>Tokens</span>
        </div>
      ))}
    </section>
  )
}
export function Highlights({ rows, detail }: { rows: Usage[]; detail: (mode: string, k: string) => void }) {
  const first = ranking(rows, (r) => r.project)[0],
    chat = ranking(rows, (r) => r.chat)[0]
  return (
    <section className="metrics highlights">
      {[first, chat].map((v, i) => (
        <button key={i} disabled={!v} onClick={() => detail(i ? 'chat' : 'project', v.name)}>
          <small>{i ? tr('Top-Chat') : tr('Top-Projekt')}</small>
          <h3 className="truncate">{v ? (i ? chatName(v.items[0]) : v.name) : '–'}</h3>
          <span>{fmt(v?.value, true)} Tokens</span>
        </button>
      ))}
      <div>
        <small>{tr('API-Vergleichswert')}</small>
        <h3>{money(sum(rows, 'eur'), 'EUR')}</h3>
        <span>
          {rows.some((r) => r.eur == null) ? tr('Preise oder Kurse fehlen') : tr('Kalkulatorischer Wert')}
        </span>
      </div>
    </section>
  )
}
const weekdays = [tr('Mo'), tr('Di'), tr('Mi'), tr('Do'), tr('Fr'), tr('Sa'), tr('So')]
export function ActivityGrid({ rows }: { rows: Usage[] }) {
  const [selected, select] = useState('')
  const [half, pick] = useState(0)
  const weekday = (r: Usage) => weekdays[(new Date(day(r.ts)).getUTCDay() + 6) % 7]
  const data = new Map(groups(rows, (r) => weekday(r) + hour(r.ts).slice(0, 2)).map(([k, v]) => [k, sum(v)]))
  const max = Math.max(1, ...Array.from(data.values(), (n) => n ?? 0))
  return (
    <>
      <Card name={tr('Aktivität nach Uhrzeit')}>
        <div className="half">
          <Choices
            label={tr('Tageshälfte')}
            className="heat-options"
            value={String(half)}
            onChange={(v) => {
              pick(+v)
              select('')
            }}
            options={[
              ['0', tr('0–11 Uhr')],
              ['1', tr('12–23 Uhr')],
            ]}
          />
        </div>
        <div className={'heat half' + half}>
          <span />
          {Array.from({ length: 24 }, (_, i) => (
            <small key={i} className={i < 12 ? 'am' : 'pm'}>
              {i % 4 === 0 ? i : ''}
            </small>
          ))}
          {weekdays.map((d) => (
            <div key={d} style={{ display: 'contents' }}>
              <small>{d}</small>
              {Array.from({ length: 24 }, (_, i) => {
                const k = d + String(i).padStart(2, '0'),
                  v = data.get(k),
                  label =
                    d + ' · ' + i + tr(' Uhr · ') + (v == null ? tr('Keine Messung') : fmt(v) + ' Tokens')
                return (
                  <button
                    className={i < 12 ? 'am' : 'pm'}
                    aria-label={label}
                    key={i}
                    title={label}
                    style={{
                      backgroundColor:
                        v == null
                          ? 'var(--line)'
                          : 'color-mix(in srgb, var(--signal) ' + (15 + (85 * v) / max) + '%, var(--field))',
                    }}
                    onClick={() => select(label)}
                  />
                )
              })}
            </div>
          ))}
        </div>
        <small>{selected || tr('Zelle auswählen · Berliner Zeit')}</small>
      </Card>
      <Card name={tr('Wochentage')}>
        <Series bars values={weekdays.map((d) => [d, sum(rows.filter((r) => weekday(r) === d))])} />
      </Card>
    </>
  )
}
