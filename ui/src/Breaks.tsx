import { tr, locale } from './i18n'
import { useEffect, useRef, useState } from 'react'
import { ChevronLeft, ChevronRight, CalendarDays, Clock3, X } from 'lucide-react'
import { day, date, shift, fmt, type Limit, now } from './data'
import { Choices } from './Choices'
import {
  allocate,
  breakRanges,
  clock,
  daySelected,
  flip,
  lengthLabel,
  ruleAt,
  sameSchedule,
  weekday,
  withBreak,
  type Schedule,
  type Break,
} from './plan'

type Props = {
  initialDate?: string
  value: Schedule
  samples: Limit[]
  busy: boolean
  close: () => void
  commit: (s: Schedule) => Promise<boolean>
}
const dayNames = [
  tr('Montag'),
  tr('Dienstag'),
  tr('Mittwoch'),
  tr('Donnerstag'),
  tr('Freitag'),
  tr('Samstag'),
  tr('Sonntag'),
]
const scopeNames = [tr('Datum'), tr('Wochentag'), tr('Täglich')]
const minutes = (t: string) => Number(t.slice(0, 2)) * 60 + Number(t.slice(3))
const noBreak: Break = { minutes: 0 }

export function Breaks({ initialDate, value, samples, busy, close, commit }: Props) {
  const ref = useRef<HTMLDialogElement>(null)
  const original = useRef(value)
  const [draft, setDraft] = useState(value)
  const [error, warn] = useState(false)
  const [d, setDate] = useState(initialDate ?? day())
  const [scope, setScope] = useState(0)
  const today = day()
  const w = weekday(d),
    wkey = 'w' + w
  const key = [d, wkey, 'daily'][scope]
  const spec = draft.breaks?.[key]
  const rule = spec ?? (scope === 0 ? ruleAt(draft, d) : scope === 1 ? draft.breaks?.daily : null) ?? noBreak
  const selected = daySelected(draft, d)
  const timed = rule.start != null
  const invalid = timed && !rule.minutes
  const blocked = scope !== 0 && (draft.breaks?.[d] != null || (scope === 2 && draft.breaks?.[wkey] != null))
  const preview = allocate(samples, draft, now())
  const target = preview?.days.find((item) => item.date === d)
  const conflict = !busy && !sameSchedule(original.current, value)
  const update = (r?: Break) => {
    setDraft(withBreak(draft, key, r))
  }
  const changeDay = (v: string) => {
    if (v >= today && v.length === 10) {
      setDate(v)
    }
  }
  const intervals = timed ? breakRanges(rule) : [[1440 - rule.minutes, 1440]]
  const duration = rule.minutes
  useEffect(() => {
    const dialog = ref.current!
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return (
    <dialog ref={ref} className="calendar breaks" onCancel={close} aria-label={tr('Auszeiten planen')}>
      <div className="spread">
        <h2>
          <Clock3 size={18} />
          {tr('Auszeiten planen')}
        </h2>
        <button aria-label={tr('Schließen')} onClick={close}>
          <X size={16} />
        </button>
      </div>
      <div className="break-days" role="group" aria-label={tr('Nächste sieben Tage')}>
        {Array.from({ length: 7 }, (_, i) => {
          const targetDay = shift(today, i)
          const pause = daySelected(draft, targetDay) ? (ruleAt(draft, targetDay)?.minutes ?? 0) : 1440
          const summary =
            pause === 1440
              ? tr('Ganzer Tag Pause')
              : pause
                ? lengthLabel(pause) + tr(' Pause')
                : tr('Keine Pause')
          return (
            <button
              key={targetDay}
              aria-pressed={targetDay === d}
              disabled={invalid}
              aria-label={date(targetDay) + ' · ' + summary}
              title={summary}
              onClick={() => {
                changeDay(targetDay)
                setScope(0)
              }}
            >
              {dayNames[weekday(targetDay)].slice(0, 2)}
              <b>{targetDay.slice(-2)}</b>
              <i style={{ width: (100 * pause) / 1440 + '%' }} />
            </button>
          )
        })}
      </div>
      <div className="day-step">
        <button
          disabled={invalid || d <= today}
          aria-label={tr('Voriger Tag')}
          onClick={() => changeDay(shift(d, -1))}
        >
          <ChevronLeft />
        </button>
        <label>
          <span>
            {d === today ? tr('Heute · ') : ''}
            {dayNames[w]}
          </span>
          <span className="break-date">
            <span aria-hidden="true">
              {date(d)} <CalendarDays size={15} />
            </span>
            <input
              aria-label={tr('Datum der Auszeit')}
              lang={locale}
              type="date"
              min={today}
              value={d}
              disabled={invalid}
              onChange={(e) => changeDay(e.target.value)}
            />
          </span>
        </label>
        <button
          disabled={invalid || d >= '9999-12-30'}
          aria-label={tr('Nächster Tag')}
          onClick={() => changeDay(shift(d, 1))}
        >
          <ChevronRight />
        </button>
      </div>
      <div className="break-scope">
        <div className="choice-caption">{tr('Gültig für')}</div>
        <Choices
          className="break-scopes"
          disabled={invalid}
          label={tr('Gültig für')}
          value={String(scope)}
          onChange={(v) => setScope(+v)}
          options={[
            ['0', tr('Nur ') + date(d)],
            ['1', tr('Jeden ') + dayNames[w]],
            ['2', tr('Jeden Tag')],
          ]}
        />
      </div>
      <div className="break-tabs">
        <button
          aria-pressed={!timed}
          onClick={() => timed && update({ minutes: Math.round(duration / 15) * 15 })}
        >
          {tr('Dauer')}
        </button>
        <button
          aria-pressed={timed}
          onClick={() =>
            !timed && update({ start: 0, minutes: duration > 0 && duration < 1440 ? duration : 480 })
          }
        >
          {tr('Von / bis')}
        </button>
      </div>
      {timed ? (
        <div className="break-times">
          <label>
            {tr('Von')}
            <input
              type="time"
              required
              value={clock(rule.start!)}
              onChange={(e) => {
                if (!e.target.value) return
                const start = minutes(e.target.value)
                const length = (rule.start! + duration - start + 1440) % 1440
                update({ start, minutes: length })
              }}
            />
          </label>
          <label>
            {tr('Bis')}
            <input
              type="time"
              required
              value={clock(rule.start! + duration)}
              onChange={(e) => {
                if (!e.target.value) return
                const length = (minutes(e.target.value) - rule.start! + 1440) % 1440
                update({ start: rule.start, minutes: length })
              }}
            />
          </label>
        </div>
      ) : (
        <>
          <label className="duration-label" htmlFor="pause-length">
            {tr('Zeit ohne Codex')} <b>{lengthLabel(duration)}</b>
          </label>
          <input
            id="pause-length"
            type="range"
            min="0"
            max="1440"
            step="15"
            value={duration}
            aria-valuetext={lengthLabel(duration)}
            onChange={(e) => update({ minutes: +e.target.value })}
          />
          <div className="break-chips">
            {[0, 4, 8, 12, 16, 24].map((h) => (
              <button key={h} aria-pressed={duration === h * 60} onClick={() => update({ minutes: h * 60 })}>
                {h} h
              </button>
            ))}
          </div>
        </>
      )}
      <div className="break-chart">
        <div className="spread">
          <b>
            {lengthLabel(1440 - duration)} {tr('eingeplant')}
          </b>
          <small>
            {lengthLabel(duration)} {tr('Pause')}
          </small>
        </div>
        <div className="break-scale" aria-hidden="true">
          {intervals.map(([start, end], i) => (
            <i key={i} style={{ left: start / 14.4 + '%', width: (end - start) / 14.4 + '%' }} />
          ))}
        </div>
        {timed ? (
          <div className="spread">
            {[0, 6, 12, 18, 24].map((h) => (
              <small key={h}>{h} h</small>
            ))}
          </div>
        ) : null}
      </div>
      {invalid ? (
        <p role="alert">{tr('Bitte verschiedene Uhrzeiten wählen.')}</p>
      ) : (
        <p>
          {timed
            ? intervals.length === 2
              ? tr('Auf diesen Tag verteilt von 00:00 bis ') +
                clock(intervals[0][1]) +
                tr(' und von ') +
                clock(intervals[1][0]) +
                tr(' bis 24:00.')
              : tr('Pause von ') +
                clock(rule.start!) +
                tr(' bis ') +
                clock(rule.start! + duration) +
                tr(' Uhr · Berliner Zeit.')
            : tr('Für das Budget zählen ') +
              fmt((1440 - duration) / 14.4) +
              (scope === 2 && duration < 1440
                ? tr(' % der Zeit. Bei gleichem Anteil an allen Tagen bleibt die Verteilung gleich.')
                : tr(' % der Tageszeit. Beginn und Reset des Wochenlimits zählen anteilig.'))}
        </p>
      )}
      <div className="break-rule">
        <small>
          {spec
            ? tr('Eigene Regel · ') + scopeNames[scope]
            : scope === 2
              ? tr('Keine tägliche Vorgabe')
              : scope === 0 && draft.breaks?.[wkey]
                ? tr('Wie jeden ') + dayNames[w]
                : draft.breaks?.daily
                  ? tr('Tägliche Vorgabe')
                  : tr('Keine Auszeit hinterlegt')}
        </small>
        {spec && <button onClick={() => update()}>{tr('Regel entfernen')}</button>}
      </div>
      <div className="calendar-preview" aria-live="polite">
        <b>
          {tr('Vorschau ·')} {date(d)}
        </b>
        {blocked && <span>{tr('Eine genauere Regel hat für diesen Tag Vorrang.')}</span>}
        {invalid ? (
          <span>{tr('Vorschau nach Eingabe der Uhrzeiten.')}</span>
        ) : !selected ? (
          <div className="spread">
            <span>{tr('Ganztägige Pause')}</span>
            <button onClick={() => setDraft(flip(draft, d))}>{tr('Tag aktivieren')}</button>
          </div>
        ) : !target ? (
          <span>{tr('Noch kein Wochenlimit für diesen Tag gemessen.')}</span>
        ) : !target.on ? (
          <span>{tr('Für diesen Tag bleibt bis zum Reset keine Nutzungszeit.')}</span>
        ) : (
          <span>
            {d === today ? tr('Heute noch ') : tr('Tagesbudget ')}
            {fmt(target.amount)} {tr('Pkt. ·')} {lengthLabel(Math.round(target.usable / 60))}{' '}
            {d === today ? tr('ab jetzt') : tr('bis Tagesende oder Reset')}
          </span>
        )}
      </div>
      {conflict && <p role="alert">{tr('Plan wurde geändert. Bitte Auszeiten neu öffnen.')}</p>}
      {error && <p role="alert">{tr('Speichern fehlgeschlagen. Bitte erneut versuchen.')}</p>}
      <div className="spread">
        <button onClick={close}>{tr('Abbrechen')}</button>
        <button
          className="primary"
          disabled={busy || invalid || conflict || sameSchedule(original.current, draft)}
          onClick={async () => {
            if (await commit(draft)) close()
            else warn(true)
          }}
        >
          {tr('Speichern')}
        </button>
      </div>
    </dialog>
  )
}
