import {
  allocate,
  flip,
  enabled,
  defaults,
  projection,
  available,
  ruleAt,
  sameSchedule,
  withBreak,
} from '../ui/src/plan.ts'
import assert from 'node:assert/strict'
const ts = (s) => Date.parse(s) / 1000
const now = ts('2026-12-30T12:00+01:00')
const sample = {
  minutes: 10080,
  reset: ts('2027-01-02T12:00+01:00'),
  key: 'codex/10080',
  plan: 'test',
  used: 40,
  ts: now,
}
const previous = { ...sample, used: 30, ts: now - 13 * 3600 }
const plan = (settings, rows = [previous, sample]) => allocate(rows, settings, now)
const a = plan(defaults)
assert.deepEqual(
  a.days.map((x) => x.amount),
  [10, 20, 20, 10],
)
assert.equal(a.limit, 50)
const skip = flip(defaults, '2026-12-31')
assert.deepEqual(
  plan(skip).days.map((x) => x.amount),
  [18, 0, 28, 14],
)
assert.equal(plan(flip(skip, '2026-12-30')).days[0].amount, 0)
assert.deepEqual(flip(skip, '2026-12-31'), defaults)
const all = { weekdays: [0, 1, 2, 3, 4, 5, 6], exceptions: {} }
assert.equal(plan(all).active, 0)
assert.equal(plan(flip(all, '2026-12-30')).days[0].amount, 60)
assert.equal(plan(defaults, [sample]).spent, null)
assert.equal(plan(defaults, [previous, { ...sample, reset: now }]), null)
assert.equal(plan(defaults, [previous, { ...sample, used: 100 }]).days[0].amount, 0)
assert.equal(plan(defaults, [previous, { ...sample, used: 65 }]).days[0].amount, 0)
assert.equal(enabled({ weekdays: [5, 6], exceptions: {} }, '2027-01-02'), false)
for (const [start, end] of [
  ['2026-03-28T15:00+01:00', '2026-03-31T00:00+02:00'],
  ['2026-10-24T15:00+02:00', '2026-10-27T00:00+01:00'],
]) {
  const t = ts(start)
  const p = allocate([{ ...sample, ts: t, reset: ts(end) }], defaults, t)
  assert.deepEqual(
    p.days.map((x) => x.amount),
    [20, 20, 20],
  )
}
console.log('OK · Pausen, Überziehung, Ausnahmen, Reset, fehlender Stand, Zeitumstellungen')
const custom = projection(a, 15)
assert.equal(custom.days[0].amount, 15)
assert.equal(custom.next.amount, 18)
assert.equal(custom.days.at(-1).ceiling, 100)
assert.equal(projection(plan(skip), 80).next.amount, 0)
assert.equal(projection(plan(all)).unallocated, 60)
assert.equal(projection(plan(all)).next, undefined)
assert.deepEqual(
  a.days.map((x) => x.amount),
  [10, 20, 20, 10],
)
const nowWorking = { ...skip, weekdays: [3] }
assert.equal(enabled(flip(nowWorking, '2026-12-31'), '2026-12-31'), true)
for (let mask = 0; mask < 16; mask++) {
  let s = defaults
  a.days.forEach((v, i) => {
    if (mask & (1 << i)) s = flip(s, v.date)
  })
  for (const budget of [undefined, 0, 9.5, 50, 100]) {
    const b = projection(plan(s), budget)
    assert.ok(Math.abs(b.days.reduce((n, d) => n + d.amount, 0) + b.unallocated - 60) < 1e-8)
    assert.ok(
      b.days.every((d, i) => d.amount >= 0 && d.ceiling <= 100 && (i === 0 || d.on || d.amount === 0)),
    )
  }
}
console.log('OK · Simulation, Wochenwechsel, 80 Verteilungen und Priorität der Ausnahmen')

const half = plan(withBreak(defaults, '2026-12-31', { minutes: 720 }))
assert.equal(half.days[1].weight, 0.5)
assert.equal(half.days[1].amount * 2, half.days[2].amount)
assert.equal(half.days[1].usable, 43200)
const onReset = (rule) => plan(withBreak(defaults, '2027-01-02', rule)).days.at(-1)
assert.equal(onReset({ start: 540, minutes: 240 }).seconds, 9 * 3600)
assert.equal(onReset({ start: 720, minutes: 60 }).seconds, 12 * 3600)
assert.equal(onReset({ minutes: 720 }).seconds, 6 * 3600)
const night = { start: 1320, minutes: 480 }
assert.equal(onReset(night).seconds, 6 * 3600)
const daily = withBreak(defaults, 'daily', night)
assert.equal(plan(daily).days[0].seconds, 16 * 3600)
assert.equal(plan(daily).days[0].usable, 10 * 3600)
const noEvening = plan(withBreak(defaults, '2026-12-30', { start: 720, minutes: 720 }))
assert.equal(noEvening.days[0].amount, 0)
assert.equal(noEvening.days[0].on, false)
assert.equal(noEvening.days[0].selected, true)
assert.equal(
  noEvening.days.reduce((n, d) => n + d.amount, 0),
  60,
)
const off = withBreak(defaults, 'daily', { minutes: 1440 })
assert.equal(plan(off).active, 0)
assert.equal(plan(flip(off, '2026-12-30')).days[0].amount, 60)
const weekly = withBreak(daily, 'w3', { minutes: 180 })
const skipRule = withBreak(weekly, '2026-12-31', { minutes: 0 })
assert.equal(ruleAt(weekly, '2026-12-31').minutes, 180)
assert.equal(ruleAt(skipRule, '2026-12-31').minutes, 0)
assert.equal(plan(withBreak(skip, 'daily', night)).days[1].amount, 0)
assert.ok(sameSchedule(withBreak(skipRule, '2026-12-31'), weekly))
assert.ok(
  sameSchedule(weekly, {
    ...defaults,
    breaks: { w3: { minutes: 180 }, daily: { minutes: 480, start: 1320 } },
  }),
)
assert.ok(!sameSchedule(weekly, daily))
for (const [date, offset, hours] of [
  ['2026-03-29', '+01:00', 23],
  ['2026-10-25', '+02:00', 25],
]) {
  const first = ts(date + 'T00:00' + offset),
    last = first + hours * 3600
  assert.equal(available(first, last, first, last, { start: 120, minutes: 60 }), 23 * 3600)
  assert.equal(available(first, last, first, last, night), 16 * 3600)
  assert.equal(available(first, last, first, last, { minutes: 720 }), hours * 1800)
}
console.log('OK · Halbe Tage, Vorrang, Nachtpausen, Reset, Tagesende und doppelte oder fehlende Stunde')
const reserved = plan({ ...defaults, reserve: 10 })
assert.equal(reserved.spendable, 50)
assert.equal(reserved.remaining, 60)
assert.ok(Math.abs(projection(reserved).days.at(-1).ceiling - 90) < 1e-8)
assert.equal(projection(reserved, 52).days.at(-1).ceiling, 92)
assert.equal(plan({ ...defaults, reserve: 30 }, [{ ...sample, used: 95 }]).spendable, 0)
assert.equal(plan(defaults, [{ ...previous, ts: now - 16 * 3600 }, sample]).spent, null)
assert.ok(!sameSchedule(defaults, { ...defaults, reserve: 10 }))
assert.ok(!sameSchedule(defaults, { ...defaults, strategy: 'late' }))
for (const strategy of ['early', 'late', 'even']) {
  const s = { ...defaults, reserve: 13, strategy }
  const current = plan(s)
  assert.equal(
    Math.sign(current.days[1].amount - current.days[2].amount),
    strategy === 'even' ? 0 : strategy === 'early' ? 1 : -1,
  )
  for (const extra of [0, 5, 45, 50, 60]) {
    const p = projection(current, extra)
    assert.ok(Math.abs(p.days.at(-1).ceiling - Math.max(87, 40 + extra)) < 1e-8)
  }
}
console.log('OK · Verteilung, Reserve, Mitternachtslücke und Simulation')
