import type { Limit } from './data'

// A reading is valid only for the window reported by its own meter.
export function quotaState(l: Limit | undefined, time: number) {
  if (
    !l ||
    !l.minutes ||
    l.ts > time + 60 ||
    l.used == null ||
    !Number.isFinite(l.used) ||
    l.used < 0 ||
    l.used > 100
  )
    return 'unavailable'
  if (!l.reset) return 'undated'
  if (l.reset <= time) return 'expired'
  const span = l.minutes * 60
  if (l.reset - l.ts > span + 60 || l.reset - time > span + 60 || l.ts >= l.reset) return 'unavailable'
  return time - l.ts > Math.min(3600, span / 10) ? 'old' : 'active'
}

export type HistoryRange = 'window' | '5h' | 'all'

export function quotaHistory(rows: Limit[], range: HistoryRange, time: number) {
  const last = rows.at(-1)
  if (!last || range === 'all') return rows
  if (!last.reset || !last.minutes) return []
  const from = Math.max(last.reset - last.minutes * 60, range === '5h' ? time - 18000 : 0)
  return rows.filter(
    (r) =>
      r.key === last.key &&
      r.plan === last.plan &&
      r.minutes === last.minutes &&
      r.reset != null &&
      Math.abs(r.reset - last.reset!) <= 60 &&
      r.ts >= from &&
      r.ts <= time &&
      r.ts < last.reset!,
  )
}

// Five-hour change is measured in points of the weekly window. An estimate is
// based only on the latest contiguous portion, never on a gap or another plan.
export function recentPace(rows: Limit[], time: number) {
  const window = quotaHistory(rows, '5h', time).filter((r) => r.used != null)
  const last = window.at(-1)
  let run = 0
  for (let i = 1; i < window.length; i++) {
    const prev = window[i - 1],
      r = window[i]
    if (r.used! < prev.used! || r.ts - prev.ts > 1800) run = i
  }
  // Corrections inside the same window don't erase earlier actual measurements.
  const points = window
  const first = points[0]
  if (!last || !first || last.ts <= first.ts) return { points, delta: null, hourly: null, hours: null }
  const delta = last.used! >= first.used! ? last.used! - first.used! : null
  const base = window[run]
  const span = last.ts - base.ts
  const difference = last.used! - base.used!
  const reliable =
    window.length - run >= 6 && span >= 1800 && time - last.ts <= 900 && difference >= 2 && last.used! < 100
  const hourly = reliable ? (difference * 3600) / span : null
  const hours = hourly ? (100 - last.used!) / hourly : null
  return { points, delta, hourly, hours }
}

// Compare both values at the same measurement time. This is a clock marker,
// independent of the user's planned working days, reserve and forecast.
export function timeLeftAtSample(sample: Limit | undefined, time: number) {
  if (quotaState(sample, time) !== 'active' || !sample?.reset || !sample.minutes) return null
  return Math.min(100, ((sample.reset - sample.ts) * 100) / (sample.minutes * 60))
}
