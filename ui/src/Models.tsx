import { revealChart } from './motion'
import { useState, useRef, useEffect } from 'react'
import { Cpu, ChartNoAxesColumn, ChevronUp, X } from 'lucide-react'
import { type ModelHistory, type ModelStats, date, day, fmt, pct, ratio, moment } from './data'
import { Choices } from './Choices'
import './models.css'
import './filter-choices.css'

const monthLabel = new Intl.DateTimeFormat('de-DE', { month: 'short', year: '2-digit', timeZone: 'UTC' })
const period = (r: ModelStats) => date(day(r.first)) + ' – ' + date(day(r.last))
const share = (amount: number, total: number) => {
  const fraction = ratio(amount, total)
  return fraction !== null && fraction > 0 && fraction < 0.005 ? '< 0,01 %' : pct(fraction)
}

function ModelPlot({ stats, range }: { stats: ModelStats; range: ModelStats }) {
  const [picked, pick] = useState<number>()
  const month = (t: number) => {
    const [year, m] = day(t).split('-').map(Number)
    return year * 12 + m - 1
  }
  const start = month(range.first),
    length = month(range.last) - start + 1
  const bins = Array.from({ length }, (_, i) => {
    const d = new Date(Date.UTC(Math.floor((start + i) / 12), (start + i) % 12, 1))
    const key = d.toISOString().slice(0, 7)
    return { key, label: monthLabel.format(d), amount: stats.months[key] ?? null }
  })
  const max = Math.max(...bins.map((b) => b.amount ?? 0))
  const active = picked ?? bins.findIndex((b) => b.amount === max)
  const point = bins[active]
  return (
    <div className="model-plot">
      <div className="model-plot-caption">
        <span>Tokens pro Monat</span>
        {point && (
          <span aria-live="polite">
            {point.label} · <b>{point.amount == null ? 'Keine Messung' : fmt(point.amount, true)}</b>
          </span>
        )}
      </div>
      <div className="model-plot-scroll" onMouseLeave={() => pick(undefined)}>
        <div
          className="model-columns"
          ref={revealChart}
          style={{ minWidth: Math.max(1, bins.length * 18) + 'px' }}
        >
          {bins.map((b, i) => {
            const description =
              b.label + ' · ' + (b.amount == null ? 'Keine Messung' : fmt(b.amount) + ' Tokens')
            return (
              <button
                key={b.key}
                type="button"
                aria-label={description}
                title={description}
                data-focus={active === i}
                data-empty={!b.amount}
                onClick={() => pick(i)}
                onFocus={() => pick(i)}
                onBlur={() => pick(undefined)}
                onMouseEnter={() => pick(i)}
              >
                <i
                  style={{
                    animationDelay: (220 * i) / length + 'ms',
                    height: b.amount ? (b.amount * 100) / max + '%' : '0',
                  }}
                />
                {(i === 0 || i === bins.length - 1 || (i % 4 === 0 && i < bins.length - 2)) && (
                  <small>{b.label}</small>
                )}
              </button>
            )
          })}
        </div>
      </div>
    </div>
  )
}

export function Models({ history, initial }: { history: ModelHistory; initial?: string }) {
  const [chats, filter] = useState(false)
  const [selection, select] = useState(initial)
  const [sort, order] = useState('total')
  const listing = useRef<HTMLElement>(null),
    detail = useRef<HTMLElement>(null)
  const report = chats ? history.chats : history.all
  const summary = report.summary
  const models = [...report.models]
  if (sort === 'last') models.sort((a, b) => b.last - a.last)
  if (sort === 'days') models.sort((a, b) => b.days - a.days)
  if (sort === 'name') models.sort((a, b) => a.name.localeCompare(b.name, 'de', { numeric: true }))
  const active = models.find((m) => m.name === selection)
  const info = active ?? summary
  function switchFilter(onlyChats: boolean) {
    filter(onlyChats)
    select(undefined)
  }
  useEffect(() => {
    if (!initial || !window.matchMedia('(max-width: 900px)').matches) return
    const frame = requestAnimationFrame(() => detail.current?.scrollIntoView({ block: 'start' }))
    return () => cancelAnimationFrame(frame)
  }, [initial])
  function show(model?: string) {
    select(model)
    if (window.matchMedia('(max-width: 900px)').matches) {
      const target = model ? detail : listing
      requestAnimationFrame(() => target.current?.scrollIntoView({ block: 'start' }))
    }
  }
  return (
    <div className="models-page">
      <div className="model-toolbar">
        <span>
          Gesamter Zeitraum
          {summary && (
            <>
              {' '}
              · <b>{period(summary)}</b>
            </>
          )}
        </span>
        <div className="model-switch" role="group" aria-label="Aktivitäten">
          <button aria-pressed={!chats} onClick={() => switchFilter(false)}>
            Alle Aktivitäten
          </button>
          <button aria-pressed={chats} onClick={() => switchFilter(true)}>
            Nur Chats
          </button>
        </div>
      </div>
      {!summary || !info ? (
        <section className="empty">Keine gemessene Nutzung für diese Auswahl.</section>
      ) : (
        <div className="models-grid">
          <section ref={listing} className="model-ranking">
            <div className="model-heading">
              <h2>
                <Cpu size={18} />
                {report.count} {report.count === 1 ? 'Modell' : 'Modelle'}
              </h2>
              <Choices
                label="Modelle sortieren"
                value={sort}
                onChange={order}
                options={[
                  ['total', 'Meiste Tokens'],
                  ['last', 'Zuletzt genutzt'],
                  ['days', 'Aktive Tage'],
                  ['name', 'Name'],
                ]}
              />
            </div>
            <div className="model-row model-labels">
              <span>Modell</span>
              <span>{sort === 'days' ? 'Aktive Tage' : 'Zuletzt'}</span>
              <span>Tokens</span>
              <span>Anteil</span>
            </div>
            {models.map((m) => (
              <button
                type="button"
                className="model-row model-pick"
                key={m.name}
                aria-pressed={active === m}
                onClick={() => show(active === m ? undefined : m.name)}
              >
                <span className="model-name">
                  <b title={m.name}>{m.name}</b>
                  <span className="share-line">
                    <i style={{ width: (100 * m.total) / summary.total + '%' }} />
                  </span>
                </span>
                <span className="model-date">{sort === 'days' ? fmt(m.days) : date(day(m.last))}</span>
                <span title={fmt(m.total) + ' Tokens'}>
                  <span className="model-full">{fmt(m.total)}</span>
                  <span className="model-short">{fmt(m.total, true)}</span>
                </span>
                <b>{share(m.total, summary.total)}</b>
              </button>
            ))}
            <div className="model-sum">
              <span>Gesamt</span>
              <b>{fmt(summary.total)} Tokens</b>
            </div>
            {models.some((m) => m.name === 'Unbekannt') && (
              <small>„Unbekannt“ ist in der Summe enthalten und zählt nicht als Modell.</small>
            )}
          </section>
          <section className="model-focus" ref={detail}>
            <div className="model-heading">
              <h2>
                <ChartNoAxesColumn size={18} />
                {active?.name ?? 'Alle Modelle'}
              </h2>
              {active && (
                <button className="link" onClick={() => show()}>
                  <X size={15} /> Alle
                </button>
              )}
            </div>
            <div className="model-total">
              <strong>{fmt(info.total)}</strong> Tokens
            </div>
            <small>
              {active ? share(info.total, summary.total) + ' des Verbrauchs · ' : ''}
              {period(info)}
            </small>
            <ModelPlot key={String(chats) + '-' + active?.name} stats={info} range={summary} />
            <div className="model-metrics">
              <span>
                <b>{fmt(info.days)}</b>
                {info.days === 1 ? 'Aktiver Tag' : 'Aktive Tage'}
              </span>
              <span>
                <b>{fmt(info.sessions)}</b>
                {chats
                  ? info.sessions === 1
                    ? 'Chat'
                    : 'Chats'
                  : info.sessions === 1
                    ? 'Sitzung'
                    : 'Sitzungen'}
              </span>
              <span>
                <b>{fmt(info.projects)}</b>
                {info.projects === 1 ? 'Projekt' : 'Projekte'}
              </span>
            </div>
            <dl className="model-parts">
              <div>
                <dt>Eingabe</dt>
                <dd>{fmt(info.input)}</dd>
              </div>
              <div>
                <dt>davon Cache</dt>
                <dd>{fmt(info.cached)}</dd>
              </div>
              <div>
                <dt>Ausgabe</dt>
                <dd>{fmt(info.output)}</dd>
              </div>
              <div>
                <dt>davon Reasoning</dt>
                <dd>{fmt(info.reasoning)}</dd>
              </div>
            </dl>
            <small className="model-last">Zuletzt genutzt am {moment(info.last)} Uhr</small>
            <button
              type="button"
              className="link model-return"
              onClick={() => listing.current?.scrollIntoView({ block: 'start' })}
            >
              Zur Modellliste <ChevronUp size={15} />
            </button>
          </section>
        </div>
      )}
      <p className="model-footnote">
        {chats
          ? 'Nur Messungen aus Benutzerchats.'
          : 'Enthält auch automatische Prüfungen, Subagenten und Systemsitzungen.'}{' '}
        Die Anteile beziehen sich auf erfasste Tokens. Sitzungen mit Modellwechsel zählen in der Summe einmal.
      </p>
    </div>
  )
}
