// Extract the two comparison tables for both the website and the self-contained HTML.
import assert from 'node:assert/strict'
import {existsSync, readFileSync, writeFileSync} from 'node:fs'

const read = name => JSON.parse(readFileSync(new URL('./public/data/' + name + '.json', import.meta.url), 'utf8'))
const index = read('index'), lab = read('lab'), study = read('v23/study'), gru = read('v23/gru/index')
assert(!index.smoke && index.run_id === 'qmv1' && [lab, study, gru].every(x => x.base_run === index.run_id))
assert(lab.run_id === 'qm21' && study.run_id === lab.run_id && gru.run_id === 'gru23')
assert.deepEqual(new Set(gru.sessions), new Set(index.sessions.map(s => s.session)))
const drivers = [...new Set(index.sessions.map(s => s.driver))].sort()
assert.equal(drivers.length, 5)
const sum = values => values.reduce((a, b) => a + b, 0)
const mean = values => sum(values) / values.length

// Macro-F1 is averaged over drivers. Event counts, precision and recall use pooled totals.
const eventCount = lab.events.length
const recognition = {}
function score(rows) {
  assert.deepEqual(rows.map(r => r.driver).sort(), ['All', ...drivers])
  const people = rows.filter(r => r.driver !== 'All'), total = rows.find(r => r.driver === 'All')
  for (const key of ['detected', 'missed', 'false_alarms']) {
    assert.equal(sum(people.map(r => r[key])), total[key])
  }
  assert.equal(total.detected + total.missed, eventCount)
  const f1 = mean(people.map(r => r.f1 ?? r.macro_f1))
  assert(f1 >= 0 && f1 <= 1)
  if (total.macro_f1 != null) assert(Math.abs(f1 - total.macro_f1) < 1e-12)
  return {f1, detected: total.detected, falseAlarms: total.false_alarms}
}
for (const model of ['LR', 'RF', 'ET', 'ET-hold']) {
  recognition[model] = score(lab.scores.filter(r => r.model === model))
}
const variant = key => score(study.rows.map(r => ({driver: r.driver, ...r[key]})))
assert.deepEqual(variant('baseline'), recognition['ET-hold'])
recognition.tuned = variant('tuned')
recognition['XGB-hold'] = variant('xgb')

// One RMSE per driver, then average seeds. A scored timestamp counts only once.
const forecast = {}, forecastCounts = {}
const rows = [...index.forecast, ...gru.forecast].filter(r => r.scenario === 'All' && r.label === -2)
for (const model of ['Persistence', 'AR', 'ARIMA', 'LSTM-1', 'LSTM-6', 'GRU-6']) {
  const seeds = model.startsWith('LSTM-') || model === 'GRU-6' ? [42, 43, 44] : [0]
  forecast[model] = {}
  for (const h of [5, 10, 20]) {
    const seconds = h / 10
    const selected = rows.filter(r => r.model === model && r.h === h && r.driver === 'Mean')
    assert.deepEqual(selected.map(r => r.seed).sort(), seeds)
    forecastCounts[seconds] ??= selected[0].n
    assert(selected.every(r => r.n === forecastCounts[seconds] && r.n > 0 && Number.isFinite(r.rmse)))
    forecast[model][seconds] = mean(selected.map(r => r.rmse))
  }
}
const out = new URL('./src/comparisonSnapshot.json', import.meta.url)
const text = JSON.stringify({eventCount, recognition, forecastCounts, forecast}, null, 2) + '\n'
if (!existsSync(out) || readFileSync(out, 'utf8') !== text) writeFileSync(out, text)
