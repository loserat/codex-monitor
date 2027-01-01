import assert from 'node:assert/strict'
import { timeLeftAtSample, quotaState, quotaHistory, recentPace } from '../ui/src/quota.ts'

const t = Date.parse('2026-12-30T16:30:00+01:00') / 1000
const short = { ts: t, minutes: 300, key: 'codex/300', used: 47.15, reset: t + 9000, plan: 'test' }
const week = { ...short, key: 'codex/10080', minutes: 10080, reset: t + 86400, used: 27 }
assert.equal(quotaState(short, t), 'active')
assert.equal(quotaState({ ...short, used: 0 }, t), 'active')
assert.equal(quotaState({ ...week, used: 100 }, t), 'active')
assert.equal(quotaState(short, short.reset), 'expired')
assert.equal(quotaState(short, t + 1801), 'old')
assert.equal(quotaState(week, t + 1801), 'active')
assert.equal(quotaState(week, t + 3601), 'old')
assert.equal(quotaState({ ...short, reset: null }, t), 'undated')
for (const r of [
  undefined,
  { ...short, ts: t + 61 },
  { ...week, used: null },
  { ...short, used: 110 },
  { ...week, used: -0.01 },
  { ...short, reset: t + 19000 },
]) {
  assert.equal(quotaState(r, t), 'unavailable')
}
const before = { ...week, ts: t - 18001, used: 10 }
const start = { ...week, ts: t - 18000, used: 11 }
const rows = [
  before,
  start,
  { ...week, ts: t - 45, reset: week.reset + 3600 },
  { ...week, ts: t - 2, plan: 'other' },
  short,
  week,
]
assert.deepEqual(quotaHistory(rows, '5h', t), [start, week])
assert.deepEqual(quotaHistory(rows, 'window', t), [before, start, week])
assert.deepEqual(quotaHistory(rows, 'all', t), rows)
assert.deepEqual(quotaHistory(rows, '5h', t + 18001), [])
assert.deepEqual(quotaHistory([], 'window', t), [])
assert.deepEqual(quotaHistory([{ ...short, ts: short.reset - 18001 }, short], 'window', t), [short])
console.log('OK · Getrennte Kontingente, abgelaufene Fenster, veraltete Messungen und 5-Stunden-Ausschnitt')

const samples = Array.from({ length: 7 }, (_, i) => ({ ...week, used: 4 + i, ts: t - 3600 + i * 600 }))
const pace = recentPace(samples, t)
assert.equal(pace.delta, 6)
assert.equal(pace.hourly, 6)
assert.equal(pace.hours, 15)
assert.equal(recentPace(samples, t + 901).hourly, null)
assert.equal(recentPace([...samples, { ...week, ts: t + 3700 }], t + 3700).hourly, null)
assert.equal(recentPace([...samples, { ...week, ts: t + 10, used: 0 }], t + 10).delta, null)
assert.equal(recentPace(samples.slice(1, 3), t).hourly, null)
assert.equal(recentPace([], t).delta, null)
const corrected = recentPace(
  [...samples, { ...week, ts: t + 5, used: 9 }, { ...week, ts: t + 10, used: 11 }],
  t + 10,
)
assert.equal(corrected.delta, 7)
assert.equal(corrected.points.length, 9)
assert.equal(corrected.hourly, null)
console.log('OK · 5h-Verbrauch, Tempo und Zurückhaltung bei Datenlücken')
assert.equal(timeLeftAtSample(short, t + 60), 50)
assert.equal(timeLeftAtSample(week, t), 100 / 7)
assert.equal(timeLeftAtSample(short, t + 1801), null)
assert.equal(timeLeftAtSample(short, short.reset), null)
assert.equal(timeLeftAtSample(undefined, t), null)
