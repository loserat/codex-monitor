import type { Limit } from './data'
export type Break = { minutes: number; start?: number }
export const strategies = { even: 'Gleichmäßig', early: 'Mehr am Anfang', late: 'Mehr am Ende' }
export type Schedule = {
  strategy?: keyof typeof strategies
  reserve?: number
  weekdays: number[]
  exceptions: Record<string, boolean>
  breaks?: Record<string, Break>
}
export const defaults: Schedule = { weekdays: [], exceptions: {} }
const berlin = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Berlin' })
const iso = (ts: number) => berlin.format(ts * 1000)
export const weekday = (d: string) => (new Date(d + 'T12:00Z').getUTCDay() + 6) % 7
export const ruleAt = (s: Schedule, d: string) =>
  s.breaks?.[d] ?? s.breaks?.['w' + weekday(d)] ?? s.breaks?.daily
export const daySelected = (s: Schedule, d: string) => s.exceptions[d] ?? !s.weekdays.includes(weekday(d))
export const enabled = (s: Schedule, d: string) => daySelected(s, d) && ruleAt(s, d)?.minutes !== 1440
export const lengthLabel = (minutes: number) =>
  minutes % 60
    ? (minutes >= 60 ? Math.floor(minutes / 60) + ' h ' : '') + (minutes % 60) + ' min'
    : minutes / 60 + ' h'
export const clock = (minute: number) =>
  String(Math.floor(minute / 60) % 24).padStart(2, '0') + ':' + String(minute % 60).padStart(2, '0')
export function sameSchedule(a: Schedule, b: Schedule) {
  const stable = (s: Schedule) =>
    JSON.stringify([
      s.reserve ?? 0,
      s.strategy ?? 'even',
      s.weekdays,
      Object.entries(s.exceptions).sort(),
      Object.entries(s.breaks ?? {})
        .map(([k, v]) => [k, v.minutes, v.start ?? null])
        .sort(),
    ])
  return stable(a) === stable(b)
}
export function withBreak(s: Schedule, key: string, rule?: Break): Schedule {
  const breaks = { ...s.breaks }
  if (rule) breaks[key] = rule
  else delete breaks[key]
  return { ...s, breaks }
}
export function flip(s: Schedule, d: string): Schedule {
  const exceptions = { ...s.exceptions }
  const next = !enabled(s, d)
  if (next === !s.weekdays.includes(weekday(d))) delete exceptions[d]
  else exceptions[d] = next
  const result = { ...s, exceptions }
  return next && ruleAt(s, d)?.minutes === 1440 ? withBreak(result, d, { minutes: 0 }) : result
}

// Find civil midnight without using the browser's own time zone.
function midnight(d: string) {
  let hi = Date.parse(d) / 1000,
    lo = hi - 10800
  while (hi - lo > 1) {
    const mid = Math.floor((hi + lo) / 2)
    if (iso(mid) < d) lo = mid
    else hi = mid
  }
  return hi
}
// A clock range belongs to its selected Berlin date. A range crossing
// midnight covers its early and late parts on that same date.
export function breakRanges(rule: Break): [number, number][] {
  if (rule.start == null || !rule.minutes) return []
  const end = rule.start + rule.minutes
  return end <= 1440
    ? [[rule.start, end]]
    : [
        [0, end - 1440],
        [rule.start, 1440],
      ]
}

// Build only the clock offset segments needed for a Berlin civil day.
// On the autumn clock change both occurrences of a repeated hour count.
export function available(start: number, next: number, from: number, to: number, rule?: Break) {
  const span = Math.max(0, to - from)
  if (!rule?.minutes || !span) return span
  if (rule.start == null) return (span * (1440 - rule.minutes)) / 1440
  const offset = next - start - 86400
  const transition = start + (offset < 0 ? 2 : 3) * 3600
  const parts =
    offset === 0
      ? [[start, next, start]]
      : [
          [start, transition, start],
          [transition, next, start + offset],
        ]
  let free = span
  for (const [a, b] of breakRanges(rule)) {
    for (const [lower, upper, origin] of parts) {
      free -= Math.max(0, Math.min(to, upper, origin + b * 60) - Math.max(from, lower, origin + a * 60))
    }
  }
  return Math.max(0, free)
}

export function allocate(samples: Limit[], schedule: Schedule, now: number) {
  const last = samples.at(-1)
  if (
    !last ||
    last.used == null ||
    !last.reset ||
    last.reset <= now ||
    last.minutes !== 10080 ||
    last.reset - now > 604860 ||
    last.ts > now + 60
  )
    return null
  const end = last.reset,
    start = end - 604800,
    today = iso(now),
    first = midnight(today)
  const remaining = Math.max(0, 100 - last.used)
  const reserve = Math.min(remaining, schedule.reserve ?? 0)
  const spendable = Math.max(0, remaining - reserve)
  const baseline = samples.findLast(
    (r) =>
      r.ts < first &&
      r.ts >= first - 3600 &&
      r.ts >= start - 60 &&
      r.key === last.key &&
      r.plan === last.plan &&
      r.reset != null &&
      Math.abs(r.reset - end) <= 60 &&
      r.used != null,
  )
  const anchor = start >= first ? 0 : baseline?.used
  const spent = anchor != null && anchor <= last.used && last.ts >= first ? last.used - anchor : null
  const days = []
  for (let t = first; t < end; ) {
    const date = iso(t),
      next = midnight(iso(t + 30 * 3600))
    const from = Math.max(t, start),
      until = Math.min(next, end)
    const pause = ruleAt(schedule, date)
    const selected = enabled(schedule, date)
    const seconds = available(t, next, from, until, pause)
    const usable = available(t, next, Math.max(now, from), until, pause)
    // A linear slope fixed to the quota cycle stays consistent when the date changes.
    const phase = Math.min(1, Math.max(0, ((from + until) / 2 - start) / 604800))
    const multiplier =
      schedule.strategy === 'early' ? 1.5 - phase : schedule.strategy === 'late' ? 0.5 + phase : 1
    const weight = (seconds / (next - t)) * multiplier
    days.push({
      date,
      until,
      weight,
      selected,
      pause,
      seconds,
      usable,
      on: selected && usable > 0,
      amount: 0,
    })
    t = next
  }
  const weights = days.map((d) => (d.on ? d.weight : 0))
  const future = weights.slice(1).reduce((a, b) => a + b, 0)
  const target = weights[0] ? ((spendable + (spent ?? 0)) * weights[0]) / (future + weights[0]) : 0
  days[0].amount = Math.min(spendable, Math.max(0, target - (spent ?? 0)))
  if (future)
    for (const d of days.slice(1)) if (d.on) d.amount = ((spendable - days[0].amount) * d.weight) / future
  return {
    days,
    spent,
    target,
    remaining,
    reserve,
    spendable,
    future,
    limit: last.used + days[0].amount,
    active: days.filter((d) => d.on).length,
  }
}

export type Plan = NonNullable<ReturnType<typeof allocate>>

// Redistribute only tomorrow and later. Never adjust a measured value.
export function projection(plan: Plan, extra = plan.days[0].amount) {
  const today = Math.min(plan.remaining, Math.max(0, extra))
  const left = Math.max(0, plan.spendable - today)
  let ceiling = 100 - plan.remaining
  const days = plan.days.map((d, i) => {
    const amount = i === 0 ? today : plan.future && d.on ? (left * d.weight) / plan.future : 0
    ceiling = Math.min(100, ceiling + amount)
    return { ...d, amount, ceiling }
  })
  const next = days.find((d, i) => i > 0 && d.on)
  return { days, next, unallocated: plan.future ? 0 : left }
}
