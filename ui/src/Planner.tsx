import { tr, locale, language } from './i18n'
import { revealChart } from './motion'
import { useEffect, useRef, useState } from 'react'
import {
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  Check,
  X,
  SlidersHorizontal,
  Undo2,
  ArrowUpRight,
  ArrowDown,
  Pause,
  Info,
  ChartSpline,
  Clock3,
} from 'lucide-react'
import {
  type Data,
  type Limit,
  day,
  shift,
  now,
  date,
  shortDate,
  fmt,
  preciseTime,
  preciseMoment,
  pct,
  moment,
  limitName,
  groups,
} from './data'
import {
  clock,
  sameSchedule,
  withBreak,
  ruleAt,
  lengthLabel,
  allocate,
  defaults,
  enabled,
  flip,
  weekday,
  type Schedule,
  projection,
  type Plan,
} from './plan'
import type { Save } from './browse'

import { Breaks } from './Breaks'
import { Choices } from './Choices'
import { ResetStrip } from './GlobalResets'
import { RecentUsage } from './RecentUsage'
import { Countdown, useLimitExpiry } from './charts'
import { quotaState, timeLeftAtSample } from './quota'
const names = [tr('Mo'), tr('Di'), tr('Mi'), tr('Do'), tr('Fr'), tr('Sa'), tr('So')]

function BudgetShape({ strategy }: { strategy: string }) {
  const slope = strategy === 'early' ? -1 : strategy === 'late' ? 1 : 0
  return (
    <svg aria-hidden="true" width="46" height="22" viewBox="0 0 46 22" fill="currentColor">
      {names.map((day, i) => {
        const height = 13 + (i - 3) * slope * 2
        return <rect key={day} x={3 + i * 6} y={21 - height} width="4" height={height} rx="1.5" />
      })}
    </svg>
  )
}

function Calendar({
  value,
  commit,
  close,
  busy,
  samples,
}: {
  value: Schedule
  samples: Limit[]
  commit: (s: Schedule) => Promise<boolean>
  close: () => void
  busy: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const original = useRef(value)
  const conflict = !busy && !sameSchedule(value, original.current)
  const [draft, set] = useState(value)
  const [budget, showBudget] = useState(false)
  const plan = allocate(samples, draft, now())
  const nextActive = plan && projection(plan).next
  const [error, warn] = useState(false)
  const today = day(),
    current = today.slice(0, 7) + '-01'
  const [month, move] = useState(current)
  const next = shift(month, 32).slice(0, 7) + '-01'
  const length = (Date.parse(next) - Date.parse(month)) / 86400000
  useEffect(() => {
    const dialog = ref.current!
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return (
    <dialog className="calendar" ref={ref} onCancel={close} aria-label={tr('Nutzungstage planen')}>
      <div className="spread">
        <h2>{tr('Nutzungstage planen')}</h2>
        <button aria-label={tr('Schließen')} onClick={close}>
          <X size={17} />
        </button>
      </div>
      <div className="calendar-tabs">
        <button aria-pressed={!budget} onClick={() => showBudget(false)}>
          {tr('Nutzungstage')}
        </button>
        <button aria-pressed={budget} onClick={() => showBudget(true)}>
          {tr('Budget & Reserve')}
        </button>
      </div>
      {!budget ? (
        <>
          <p>{tr('Regelmäßige Nutzungstage')}</p>
          <div className="seven">
            {names.map((n, i) => (
              <button
                key={i}
                aria-pressed={!draft.weekdays.includes(i)}
                onClick={() =>
                  set({
                    ...draft,
                    weekdays: draft.weekdays.includes(i)
                      ? draft.weekdays.filter((x) => x !== i)
                      : draft.weekdays.concat(i),
                  })
                }
              >
                {n}
              </button>
            ))}
          </div>
          <div className="presets">
            <button onClick={() => set({ ...draft, weekdays: [5, 6] })}>{tr('Mo – Fr')}</button>
            <button onClick={() => set({ ...draft, weekdays: [] })}>{tr('Jeden Tag')}</button>
            <button onClick={() => set({ ...draft, exceptions: {} })}>{tr('Ausnahmen löschen')}</button>
          </div>
          <div className="spread monthbar">
            <button
              disabled={month === current}
              aria-label={tr('Voriger Monat')}
              onClick={() => move(shift(month, -1).slice(0, 7) + '-01')}
            >
              <ChevronLeft size={16} />
            </button>
            <b>
              {new Date(month).toLocaleDateString(locale, {
                month: 'long',
                year: 'numeric',
                timeZone: 'UTC',
              })}
            </b>
            <button aria-label={tr('Nächster Monat')} onClick={() => move(next)}>
              <ChevronRight size={16} />
            </button>
          </div>
          <div className="seven dates">
            {names.map((n) => (
              <small key={n}>{n}</small>
            ))}
            {Array.from({ length }, (_, i) => {
              const d = shift(month, i)
              return (
                <button
                  key={d}
                  disabled={d < today}
                  aria-label={date(d)}
                  aria-pressed={enabled(draft, d)}
                  className={d in draft.exceptions ? 'exception' : ''}
                  style={i === 0 ? { gridColumnStart: weekday(d) + 1 } : {}}
                  onClick={() => set(flip(draft, d))}
                >
                  {i + 1}
                </button>
              )
            })}
          </div>
          <p>{tr('Gestrichene Tage sind Pausen. Eingerahmte Termine haben Vorrang vor der Wochenregel.')}</p>
        </>
      ) : (
        <div className="plan-settings">
          <div className="choice-caption">{tr('Verteilung bis zum Reset')}</div>
          <Choices
            className="budget-strategies"
            label={tr('Budgetverteilung')}
            value={draft.strategy ?? 'even'}
            onChange={(v) => set({ ...draft, strategy: v as Schedule['strategy'] })}
            options={Object.entries(strategies).map(
              ([v, label]) => [v, label, <BudgetShape key={v} strategy={v} />] as const,
            )}
          />
          <label className="reserve-amount" htmlFor="reserve-range">
            {tr('Reserve vom Wochenlimit')} <b>{draft.reserve ?? 0} %</b>
          </label>
          <input
            aria-label={tr('Wochenreserve')}
            type="range"
            min="0"
            max="30"
            step="1"
            id="reserve-range"
            value={draft.reserve ?? 0}
            onChange={(e) => set({ ...draft, reserve: +e.target.value })}
          />
          <small>
            {plan
              ? fmt(plan.spendable) +
                tr(' Pkt. für den Plan · ') +
                fmt(plan.reserve) +
                tr(' Pkt. zurückgelegt.')
              : tr('Die Reserve bleibt aus dem Tagesplan herausgerechnet.')}{' '}
            {tr('Das Kontolimit bleibt gleich.')}
          </small>
          {plan && (
            <div className="share-preview" aria-label={tr('Vorschau der Tagesbudgets')}>
              {plan.days.map((d, i) => (
                <span key={d.date} data-enabled={d.on}>
                  <small>{d.on ? fmt(d.amount) : '–'}</small>
                  <i
                    style={{
                      height:
                        Math.max(
                          1,
                          (54 * d.amount) / Math.max(0.001, ...plan.days.map((item) => item.amount)),
                        ) + 'px',
                    }}
                  />
                  <small>{i === 0 ? tr('Heute') : names[weekday(d.date)]}</small>
                </span>
              ))}
            </div>
          )}
          {plan && <small>{tr('Restbudget je Tag in Prozentpunkten bis zum Reset.')}</small>}
        </div>
      )}
      {plan && (
        <div className="calendar-preview" aria-live="polite">
          <b>{tr('Vorschau bis zum Reset')}</b>
          <span>
            {plan.days[0].on ? tr('Heute noch ') + fmt(plan.days[0].amount) + tr(' Pkt.') : tr('Heute Pause')}{' '}
            ·{' '}
            {nextActive
              ? names[weekday(nextActive.date)] +
                ' ' +
                shortDate(nextActive.date) +
                ' ' +
                fmt(nextActive.amount) +
                tr(' Pkt.')
              : tr('Keine weiteren Nutzungstage')}
          </span>
        </div>
      )}
      <div className="spread">
        <button onClick={close}>{tr('Abbrechen')}</button>
        <button
          className="primary"
          disabled={busy || conflict}
          onClick={async () => {
            if (await commit(draft)) close()
            else warn(true)
          }}
        >
          {tr('Speichern')}
        </button>
      </div>
      {conflict && <p role="alert">{tr('Plan zwischenzeitlich geändert. Bitte Kalender neu öffnen.')}</p>}
      {error && <p role="alert">{tr('Speichern fehlgeschlagen. Bitte erneut versuchen.')}</p>}
    </dialog>
  )
}

const fullDay = new Intl.DateTimeFormat(locale, {
  timeZone: 'UTC',
  weekday: 'long',
  day: 'numeric',
  month: 'long',
})
const named = (d: string) => fullDay.format(new Date(d))
const shortDay = (d: string) => names[weekday(d)] + ', ' + shortDate(d)

function Dial({ value, timeLeft }: { value: number | null; timeLeft: number | null }) {
  return (
    <span className="machined" ref={revealChart} aria-hidden="true">
      <svg viewBox="0 0 200 200" fill="none" strokeWidth="11">
        <circle
          cx="100"
          cy="100"
          r="70"
          stroke="var(--line)"
          strokeDasharray={value == null ? '5 5' : undefined}
        />
        {value != null && (
          <circle
            cx="100"
            cy="100"
            r="70"
            className="arc"
            stroke={value <= 10 ? 'var(--warm)' : 'var(--signal)'}
            pathLength="100"
            strokeDasharray={value + ' 100'}
            transform="rotate(-90 100 100)"
          />
        )}
        {timeLeft != null && (
          <line
            x1="100"
            y1="19"
            x2="100"
            y2="41"
            transform={'rotate(' + timeLeft * 3.6 + ' 100 100)'}
            stroke="var(--ink)"
            strokeWidth="4"
            strokeLinecap="round"
          />
        )}
      </svg>
      <span>
        {value == null ? (
          <b>–</b>
        ) : (
          <>
            <b className={fmt(value).length > 3 ? 'fractional' : ''}>
              {fmt(value)}
              <em>%</em>
            </b>
            <small>{tr('frei')}</small>
          </>
        )}
      </span>
    </span>
  )
}

function LimitReading({
  sample,
  minutes,
  live,
  open,
}: {
  sample?: Limit
  minutes: 300 | 10080
  live: boolean
  open: () => void
}) {
  const time = now()
  const status = quotaState(sample, time)
  const name = minutes === 300 ? tr('5-Stunden-Limit') : tr('Wochenlimit')
  const current =
    (status === 'active' || status === 'old') &&
    sample &&
    sample.minutes === minutes &&
    sample.reset &&
    sample.used != null
      ? sample
      : null
  const free = current ? 100 - current.used! : null
  const measured = sample && sample.ts <= time + 60 ? sample.ts : null
  const stamp = measured ? (day(measured) === day() ? preciseTime(measured) : preciseMoment(measured)) : null
  const source = live && measured && time - measured < 360 ? tr('Live-Abruf') : tr('Stand')
  const unavailable = status === 'undated' ? tr('Reset unbekannt') : tr('Kein aktueller Wert')
  const marker = timeLeftAtSample(current ?? undefined, time)
  const hint = marker == null ? '' : tr('Zeitmarke · Restzeit bei Messung') + ' ' + pct(marker)
  const summary = current
    ? name +
      ', ' +
      pct(free) +
      tr(' frei, ') +
      pct(current.used) +
      tr(' verbraucht. Reset ') +
      preciseMoment(current.reset!) +
      '. ' +
      source +
      ' ' +
      stamp
    : name + ', ' + unavailable + (stamp ? tr('. Letzte Messung ') + stamp : '')
  return (
    <button
      className={'limit-reading ' + (minutes === 300 ? 'five-hour' : 'weekly')}
      data-state={status}
      title={hint || undefined}
      aria-label={summary + (hint ? ', ' + hint : '') + tr('. Limits und Resets öffnen')}
      onClick={open}
    >
      <Dial value={free} timeLeft={marker} />
      <span className="limit-heading">
        {name}
        <ArrowUpRight size={14} />
      </span>
      {current ? (
        <span className="limit-metrics">
          <b className={free! <= 10 ? 'amber' : undefined}>
            {pct(current.used)} {tr('verbraucht')}
          </b>
          <span className="until-reset">
            <span>{tr('Reset in')}</span>{' '}
            <strong>
              <Countdown reset={current.reset} />
            </strong>
          </span>
          <small>
            {shortDay(day(current.reset!))} · {preciseTime(current.reset!)}
          </small>
          <small className={'limit-stamp' + (status === 'old' ? ' amber' : '')}>
            {status === 'old' ? tr('Älterer Stand') : source} {stamp}
          </small>
        </span>
      ) : (
        <span className="limit-metrics missing">
          <b>{unavailable}</b>
          {stamp ? (
            <>
              <small>{tr('Letzte Messung')}</small>
              <small>{stamp}</small>
            </>
          ) : (
            <small>{tr('Keine Messung vorhanden')}</small>
          )}
          <span className="limit-link">{sample ? tr('Verlauf ansehen') : tr('Zu den Limits')}</span>
        </span>
      )}
    </button>
  )
}

function Today({ plan }: { plan: Plan }) {
  const { days, spent, target, remaining } = plan
  const active = days[0].on
  const over = spent == null ? 0 : Math.max(0, spent - target)
  const meterMax = Math.max(target * 1.24, spent ?? 0, 0.01)
  const exhausted = remaining <= 0
  const warning = active && over >= 0.005
  const caption = exhausted
    ? tr('Wochenlimit erreicht')
    : plan.spendable === 0
      ? tr('Reserve erreicht')
      : !active
        ? days[0].selected
          ? tr('Keine Zeit mehr eingeplant')
          : tr('Pause geplant')
        : warning
          ? tr('über Plan')
          : days[0].amount < 0.005
            ? tr('Tagesbudget genutzt')
            : tr('noch verfügbar')
  return (
    <div className="today-block">
      <div className="kicker">
        {tr('Heute')} <span>·</span> {named(days[0].date)}
        <button
          className="to-charts plain"
          onClick={() => {
            const charts = document.getElementById('verbrauch-diagramme')
            charts?.focus({ preventScroll: true })
            charts?.scrollIntoView({ block: 'start' })
          }}
        >
          {tr('Verbrauch')} <ArrowDown />
        </button>
      </div>
      <div className={'readout' + (warning ? ' amber' : '')} aria-live="polite">
        {active && plan.spendable > 0 && (warning || days[0].amount >= 0.005) ? (
          <>
            <strong>{fmt(warning ? over : days[0].amount)}</strong>
            <span>
              {tr('Pkt.')} {caption}
            </span>
          </>
        ) : (
          <b>{caption}</b>
        )}
      </div>
      {active && spent != null ? (
        <div
          className="target-bar"
          role="img"
          aria-label={fmt(spent) + tr(' Punkte genutzt, ') + fmt(target) + tr(' Punkte geplant')}
        >
          <div style={{ width: (100 * Math.min(spent, target)) / meterMax + '%' }} />
          <div className="excess" style={{ width: (100 * over) / meterMax + '%' }} />
          <i style={{ left: (100 * target) / meterMax + '%' }} />
        </div>
      ) : null}
      <div className="target-caption">
        {spent != null ? (
          <span>
            {tr('Genutzt')}{' '}
            <b>
              {fmt(spent)} {tr('Pkt.')}
            </b>
          </span>
        ) : (
          <span>{tr('Vorläufig · Tagesanfang unbekannt')}</span>
        )}
        {active && (
          <span>
            {spent != null ? tr('Geplant') : tr('Restanteil')}{' '}
            <b>
              {fmt(target)} {tr('Pkt.')}
            </b>
          </span>
        )}
      </div>
    </div>
  )
}

function Simulator({
  plan,
  extra,
  setExtra,
  close,
}: {
  plan: Plan
  extra: number
  setExtra: (value: number) => void
  close: () => void
}) {
  const future = projection(plan, extra)
  const normal = projection(plan)
  const diff = future.next && normal.next ? future.next.amount - normal.next.amount : 0
  return (
    <div className="simulate">
      <div>
        <label htmlFor="scenario">
          {tr('Heute zusätzlich verbrauchen')}{' '}
          <b>
            {fmt(extra)} {tr('Pkt.')}
          </b>
        </label>
        <input
          id="scenario"
          type="range"
          min="0"
          max={plan.remaining}
          step="0.01"
          value={extra}
          onChange={(e) => setExtra(+e.target.value)}
        />
        <div className="quicksteps">
          {[0, 2, 5, 10]
            .filter((n) => n <= plan.remaining)
            .map((n) => (
              <button key={n} aria-pressed={extra === n} onClick={() => setExtra(n)}>
                {n === 0 ? tr('Stopp für heute') : '+' + n + tr(' Pkt.')}
              </button>
            ))}
        </div>
      </div>
      <div aria-live="polite">
        <b>
          {fmt(plan.remaining - extra)} {tr('% Wochenrest')}
        </b>
        {plan.reserve > 0 && (
          <small>
            {' '}
            ·{' '}
            {extra > plan.spendable
              ? fmt(extra - plan.spendable) + tr(' Pkt. aus Reserve')
              : fmt(plan.reserve) + tr(' Pkt. Reserve')}
          </small>
        )}
        <p>
          {future.next ? (
            <>
              {language === 'en'
                ? 'Remaining on ' + shortDay(future.next.date) + ' · '
                : 'Am ' + shortDay(future.next.date) + ' bleiben '}
              <b>
                {fmt(future.next.amount)} {tr('Punkte')}
              </b>
              {Math.abs(diff) >= 0.005 ? ' (' + (diff > 0 ? '+' : '') + fmt(diff) + tr(' zum Plan)') : ''}.
            </>
          ) : (
            tr('Kein weiterer Nutzungstag bis zum Reset.')
          )}
        </p>
        <small>{tr('Vorschau · keine Änderung am gespeicherten Plan')}</small>
      </div>
      <button aria-label={tr('Simulation schließen')} onClick={close}>
        <X size={16} />
      </button>
    </div>
  )
}

export function Planner({
  data,
  save,
  busy,
  go,
}: {
  data: Data
  save: Save
  busy: boolean
  go: (n: number, limit?: string) => void
}) {
  const [edit, show] = useState(false)
  const [breaks, setBreaks] = useState<string>()
  const [quick, setQuick] = useState<{ date: string; minutes: number; original: Schedule }>()
  const origin = useRef<HTMLButtonElement | null>(null)
  const finishQuick = () => {
    setQuick(undefined)
    requestAnimationFrame(() => origin.current?.focus({ preventScroll: true }))
  }
  const [extra, setExtra] = useState<number | null>(null)
  const [undo, setUndo] = useState<{ before: Schedule; after: Schedule } | null>(null)
  const [info, explain] = useState(false)
  const [curve, toggleCurve] = useState(false)
  const [pending, setPending] = useState<Schedule | null>(null)
  const saved = data.settings.schedule ?? defaults
  const schedule = pending ?? saved
  useLimitExpiry(data.limits)
  const five = data.limits.findLast((l) => l.key === 'codex/300')
  const samples = data.limits.filter((l) => l.key === 'codex/10080')
  const last = samples.at(-1)
  const weeklyState = quotaState(last, now())
  const plan = weeklyState === 'active' || weeklyState === 'old' ? allocate(samples, schedule, now()) : null
  const useHistory =
    !!plan &&
    ['pro', 'prolite', 'promax'].includes(last?.plan?.toLowerCase() ?? '') &&
    (!five || quotaState(five, now()) === 'expired')
  const scenario = extra != null && plan ? Math.min(plan.remaining, extra) : null
  const conflict = !!quick && !sameSchedule(saved, quick.original)
  const edited = quick && !conflict ? withBreak(saved, quick.date, { minutes: quick.minutes }) : null
  const preview = edited && plan ? allocate(samples, edited, now()) : null
  const result = plan ? projection(preview ?? plan, scenario ?? undefined) : null
  const other = groups(data.limits, (l) => l.key)
    .map(([, v]) => v.at(-1)!)
    .filter((l) => !['codex/10080', 'codex/300'].includes(l.key) && l.reset && l.reset > now())
  async function commit(s: Schedule, back = false) {
    setPending(s)
    const ok = await save({ schedule: s })
    if (ok) setUndo(back ? null : { before: saved, after: s })
    setPending(null)
    return ok
  }
  useEffect(() => {
    setExtra(null)
    setQuick(undefined)
    setUndo(null)
  }, [last?.reset, day()])
  return (
    <div className="console-panel">
      <div className="readings">
        {plan ? (
          <Today plan={plan} />
        ) : (
          <div className="today-block">
            <div className="kicker">
              {tr('Heute ·')} {named(day())}
            </div>
            <div className="readout">
              <b>{tr('Tagesbudget offen')}</b>
            </div>
            <small>{tr('Berechnung mit der nächsten gültigen Wochenmessung.')}</small>
          </div>
        )}
        {useHistory ? (
          <RecentUsage samples={samples} open={() => go(5, 'codex/10080:5h')} />
        ) : (
          <LimitReading
            sample={five}
            minutes={300}
            live={!!five && data.devices.some((d) => d.quality?.Live === five.ts)}
            open={() => go(5, 'codex/300')}
          />
        )}
        <LimitReading
          sample={last}
          minutes={10080}
          live={!!last && data.devices.some((d) => d.quality?.Live === last.ts)}
          open={() => go(5, 'codex/10080')}
        />
      </div>
      {plan && weeklyState === 'old' && (
        <div className="staleplan">
          {tr('Letzter Wochenstand vom')} {moment(last!.ts)}
          {tr(' Uhr. Planung vorläufig.')}
        </div>
      )}
      {other.length > 0 && (
        <div className="other">
          {other.map((l) => (
            <button key={l.key} onClick={() => go(5, l.key)}>
              {limitName(l)} · {l.key} · {l.used == null ? '–' : pct(100 - l.used)} {tr('frei · Reset')}{' '}
              {moment(l.reset)}
            </button>
          ))}
        </div>
      )}
      <ResetStrip feed={data.codex_reset} open={() => go(5, 'global')} />
      <div className="week-head">
        <div className="titlepair">
          <h2>{tr('Wochenplan')}</h2>
          <button
            className="plain"
            aria-label={tr('Budgetberechnung')}
            aria-expanded={info}
            onClick={() => explain(!info)}
          >
            <Info size={16} />
          </button>
        </div>
        <div className="plan-actions">
          {plan && (
            <button
              className="control"
              disabled={plan.remaining === 0 || !!quick}
              aria-pressed={extra !== null}
              onClick={() => setExtra(extra == null ? Math.min(plan.remaining, 5) : null)}
            >
              <SlidersHorizontal size={15} />
              {tr('Simulieren')}
            </button>
          )}
          <button
            className="control"
            onClick={() => setBreaks(day())}
            disabled={busy || !!quick || scenario != null}
          >
            <Clock3 size={15} />
            {tr('Auszeiten')}
          </button>
          <button
            className="control"
            disabled={busy || !!quick || scenario != null}
            onClick={() => show(true)}
          >
            <CalendarDays size={15} />
            {tr('Kalender')}
          </button>
        </div>
      </div>
      {!!(schedule.reserve || (schedule.strategy && schedule.strategy !== 'even')) && (
        <div className="plan-note">
          {strategies[schedule.strategy ?? 'even']} · {schedule.reserve ?? 0} {tr('% Reserve')}
          {plan ? ' · ' + fmt(plan.spendable) + tr(' Pkt. verplanbar') : ''}
        </div>
      )}
      {info && (
        <div className="explain">
          {tr(
            'Ein Punkt entspricht einem Prozent des Wochenlimits. Im Kalender kannst du eine Reserve zurücklegen und die Verteilung ändern. Der Plan berücksichtigt die nutzbare Zeit deiner aktiven Tage. Das Pausensymbol zeigt die Auszeit. Start- und Resettag zählen anteilig nach Berliner Zeit. Liegt ein Anfangsstand vor, ist der Verbrauch seit dem letzten Stand vor Mitternacht oder dem Reset abgezogen. „Wochenstand“ zeigt, wie viel insgesamt bis zum jeweiligen Abend oder Reset verbraucht sein darf, um im Plan zu bleiben. Diese Empfehlungen sperren Codex nicht.',
          )}
        </div>
      )}
      {plan && scenario != null && (
        <Simulator plan={plan} extra={scenario} setExtra={setExtra} close={() => setExtra(null)} />
      )}
      {plan && quick && (
        <div
          className="daily-pause"
          role="group"
          aria-label={tr('Auszeit anpassen')}
          onKeyDown={(e) => {
            if (e.key === 'Escape' && !busy) finishQuick()
          }}
        >
          <label htmlFor="day-pause">
            <b>{shortDay(quick.date)}</b>
            <span>
              {lengthLabel(quick.minutes)} {tr('Pause')}
            </span>
          </label>
          <input
            type="range"
            min="0"
            max="1440"
            step="15"
            id="day-pause"
            autoFocus
            disabled={busy || conflict}
            value={quick.minutes}
            aria-valuetext={lengthLabel(quick.minutes)}
            onChange={(e) => setQuick({ ...quick, minutes: +e.target.value })}
          />
          <div className="pause-impact" aria-live="polite">
            {conflict
              ? tr('Plan geändert. Bitte Auszeit erneut öffnen.')
              : preview && (
                  <>
                    <small>{tr('Vorschau · Heute verfügbar')}</small>
                    <b>
                      {fmt(plan.days[0].amount)} → {fmt(preview.days[0].amount)} {tr('Pkt.')}
                    </b>
                  </>
                )}
          </div>
          <div className="pause-actions">
            <button className="plain" disabled={busy} onClick={finishQuick}>
              {tr('Abbrechen')}
            </button>
            <button
              className="primary"
              disabled={
                busy || !edited || !preview || quick.minutes === (ruleAt(saved, quick.date)?.minutes ?? 0)
              }
              onClick={async () => {
                if (edited && (await commit(edited))) finishQuick()
              }}
            >
              {tr('Übernehmen')}
            </button>
          </div>
        </div>
      )}
      {plan && result && (
        <>
          <div
            className={'week-grid' + (scenario != null || quick ? ' previewing' : '')}
            style={{ '--n': result.days.length } as React.CSSProperties}
          >
            <div className="legend">
              <span>{scenario != null || quick ? tr('Vorschau') : tr('Nutzungstag')}</span>
              <span>
                {scenario != null ? tr('Simuliert') : tr('Restbudget')} <small>{tr('in Pkt.')}</small>
              </span>
              <span>{tr('Wochenstand')}</span>
            </div>
            {result.days.map((d, i) => {
              const active = d.on || (i === 0 && scenario != null)
              const reduced = d.selected && !!d.pause?.minutes
              const hint = !reduced
                ? ''
                : d.pause!.start == null
                  ? lengthLabel(d.pause!.minutes) + tr(' Pause')
                  : tr('Pause von ') +
                    clock(d.pause!.start) +
                    tr(' bis ') +
                    clock(d.pause!.start + d.pause!.minutes) +
                    tr(' Uhr')
              return (
                <div className="week-cell" key={d.date} data-editing={quick?.date === d.date}>
                  <button
                    className={'slot' + (i === 0 ? ' today' : '')}
                    disabled={busy || !!quick || scenario != null || !!pending}
                    aria-label={tr('Nutzung am ') + date(d.date)}
                    aria-pressed={d.selected}
                    title={[d.selected ? tr('Tag pausieren') : tr('Tag einplanen'), hint]
                      .filter(Boolean)
                      .join(' · ')}
                    onClick={() => commit(flip(schedule, d.date))}
                    aria-description={
                      active
                        ? fmt(d.amount) + tr(' Punkte, Wochenstand ') + pct(d.ceiling) + ' ' + hint
                        : tr('Pause')
                    }
                  >
                    <span className="day-label">
                      <span>
                        {i === 0 ? tr('Heute') : names[weekday(d.date)]} <small>{shortDate(d.date)}</small>
                        {reduced && (
                          <span className="paused-hours">
                            <Pause />
                            {lengthLabel(d.pause!.minutes)}
                            <span>{tr('Pause')}</span>
                          </span>
                        )}
                      </span>
                      <i>{d.selected ? <Check size={11} /> : null}</i>
                    </span>
                    <span className="day-value">
                      {active ? (
                        <b>{fmt(d.amount)}</b>
                      ) : (
                        <em>
                          <Pause size={12} />
                          {d.selected ? tr('Vorbei') : tr('Pause')}
                        </em>
                      )}
                      <span className="day-meter">
                        <span
                          style={{
                            width:
                              (100 * d.amount) / Math.max(0.001, ...result.days.map((x) => x.amount)) + '%',
                            animationDelay: i * 38 + 'ms',
                          }}
                        />
                      </span>
                    </span>
                    <span className="cap">{active ? pct(d.ceiling) : '–'}</span>
                  </button>
                  {scenario == null && (
                    <button
                      className="day-clock plain"
                      disabled={!!pending || busy || !!quick}
                      aria-label={tr('Auszeit am ') + date(d.date) + tr(' bearbeiten')}
                      title={tr('Auszeit für diesen Tag bearbeiten')}
                      onClick={(e) => {
                        if (!d.selected || d.pause?.start != null) {
                          setBreaks(d.date)
                          return
                        }
                        origin.current = e.currentTarget
                        setQuick({ date: d.date, minutes: d.pause?.minutes ?? 0, original: saved })
                      }}
                    >
                      <Clock3 />
                    </button>
                  )}
                </div>
              )
            })}
          </div>
          <div className="plan-footer">
            <div aria-live="polite">
              {scenario != null ? (
                tr('Simulation aktiv. Zum Bearbeiten der Tage die Vorschau schließen.')
              ) : !plan.active ? (
                tr('Keine Nutzungszeit bis zum Reset. Prüfe Tage und Auszeiten.')
              ) : result.next ? (
                <>
                  <span>{tr('Nächster Nutzungstag')} </span>
                  <b>
                    {shortDay(result.next.date)} · {fmt(result.next.amount)} {tr('Pkt.')}
                  </b>
                </>
              ) : result.unallocated > 0 ? (
                tr('Restbudget ohne weiteren Nutzungstag.')
              ) : (
                tr('Heute ist der letzte geplante Nutzungstag.')
              )}
            </div>
            <div className="foot-controls">
              {scenario == null && (
                <button className="plain" aria-expanded={curve} onClick={() => toggleCurve(!curve)}>
                  <ChartSpline />
                  {curve ? tr('Verlauf ausblenden') : tr('Planverlauf')}
                </button>
              )}
              {undo && !quick && scenario == null && sameSchedule(saved, undo.after) ? (
                <button className="plain" disabled={busy} onClick={() => commit(undo.before, true)}>
                  <Undo2 size={14} />
                  {tr('Rückgängig')}
                </button>
              ) : (
                scenario == null && !quick && <small>{tr('Tag pausieren · Uhr für Auszeit')}</small>
              )}
            </div>
          </div>
          {(curve || scenario != null) && (
            <PlanCurve samples={samples} result={result} test={scenario != null} />
          )}
        </>
      )}
      {breaks && (
        <Breaks
          initialDate={breaks}
          value={schedule}
          samples={samples}
          commit={commit}
          close={() => setBreaks(undefined)}
          busy={busy}
        />
      )}
      {edit && (
        <Calendar value={schedule} samples={samples} commit={commit} close={() => show(false)} busy={busy} />
      )}
    </div>
  )
}

function PlanCurve({
  samples,
  result,
  test,
}: {
  samples: Limit[]
  result: ReturnType<typeof projection>
  test: boolean
}) {
  const [point, setPoint] = useState<number>()
  const last = samples.at(-1)!
  const end = last.reset!,
    start = end - 604800
  const x = (t: number) => 1000 * Math.max(0, Math.min(1, (t - start) / 604800))
  const y = (v: number) => 150 - 1.5 * v
  const actual = samples.filter(
    (r) => r.used != null && r.plan === last.plan && r.ts >= start && Math.abs((r.reset ?? 0) - end) < 61,
  )
  const future = result.days.map((d) => ({ ts: d.until, used: d.ceiling }))
  const line = (list: { ts: number; used: number | null }[]) =>
    list.map((r) => x(r.ts) + ',' + y(r.used!)).join(' ')
  const ahead = [{ ts: Math.max(now(), last.ts), used: last.used }, ...future]
  const marks = [...actual, ...future]
  const marker =
    point == null
      ? last
      : marks.reduce((a, b) => (Math.abs(x(a.ts) - point) < Math.abs(x(b.ts) - point) ? a : b), last)
  const planned = marker.ts > last.ts
  return (
    <div className="plan-curve">
      <div className="curve-head">
        <b>{tr('Wochenverbrauch')}</b>
        <span>{tr('Gemessen')}</span>
        <span>{test ? tr('Simulation') : tr('Plan')}</span>
        <small>
          {planned ? tr('Ziel') : tr('Stand')} {moment(marker.ts)} · {pct(marker.used)}
        </small>
      </div>
      <div className="curve-plot" ref={revealChart}>
        {[0, 50, 100].map((n) => (
          <small key={n} style={{ bottom: n + '%' }}>
            {n} %
          </small>
        ))}
        <svg
          viewBox="0 0 1000 150"
          preserveAspectRatio="none"
          onPointerLeave={() => setPoint(undefined)}
          onPointerMove={(e) => {
            const box = e.currentTarget.getBoundingClientRect()
            setPoint((1000 * (e.clientX - box.left)) / box.width)
          }}
          onPointerDown={(e) => {
            const box = e.currentTarget.getBoundingClientRect()
            setPoint((1000 * (e.clientX - box.left)) / box.width)
          }}
          aria-label={tr('Gemessener Verbrauch und geplante Tagesendstände bis zum Reset')}
          role="img"
        >
          {[0, 75, 150].map((h) => (
            <path key={h} d={'M0 ' + h + 'H1000'} stroke="var(--line)" />
          ))}
          <g className="plot-lines">
            <polyline
              points={line(actual)}
              stroke="var(--signal)"
              strokeWidth="2.5"
              vectorEffect="non-scaling-stroke"
              fill="none"
            />
            <polyline
              points={line(ahead)}
              stroke="var(--series2)"
              strokeDasharray="6 4"
              strokeWidth="2"
              vectorEffect="non-scaling-stroke"
              fill="none"
            />
          </g>
          <line
            x1={x(marker.ts)}
            x2={x(marker.ts)}
            y1="0"
            y2="150"
            stroke="var(--muted)"
            strokeDasharray="3 4"
          />
        </svg>
        {future.map((r, i) => (
          <i key={i} style={{ left: x(r.ts) / 10 + '%', bottom: r.used + '%' }} />
        ))}
        <i className="curve-now" style={{ left: x(marker.ts) / 10 + '%', bottom: marker.used + '%' }} />
        {Array.from({ length: 8 }, (_, i) => (
          <small className="curve-label" key={i} style={{ left: (i / 7) * 100 + '%' }}>
            {shortDate(day(start + i * 86400))}
          </small>
        ))}
      </div>
    </div>
  )
}

const strategies = { even: tr('Gleichmäßig'), early: tr('Mehr am Anfang'), late: tr('Mehr am Ende') }
