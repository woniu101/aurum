import { test } from 'node:test'
import assert from 'node:assert/strict'
import * as data from '../src/data.ts'
const empty = () => ({ quotes: {}, trends: {}, bars: {}, errors: {}, rules: [], settings: {}, events: [], updatedAt: 0 })

test('missing quotes and history never turn into fictional prices', () => {
  data.applyMarket(empty())
  assert.equal(data.money(data.BANKS[0].buy), '—')
  assert.deepEqual(data.history(data.BANKS[0]), [])
  assert.deepEqual(data.intraday(data.BANKS[0], 'buy').prices, [])
})
test('buy/sell use independent previous closes and redemption history stays unavailable', () => {
  const snapshot = empty()
  snapshot.quotes.cgb = { bankId: 'cgb', buy: 780, sell: 776, previous: 790, sellPrevious: 780, timestamp: Date.now(), receivedAt: Date.now() }
  snapshot.bars.cgb = [{ date: '2026-11-30', open: 779, close: 780, high: 781, low: 778, change: 1, weekend: false }]
  data.applyMarket(snapshot)
  assert.equal(data.history(data.BANKS[0], 'buy').length, 1)
  assert.equal(data.history(data.BANKS[0], 'sell').length, 0)
  assert.equal(data.changeFor(data.BANKS[0], 'sell'), (776 / 780 - 1) * 100)
})
test('intraday excludes old days and preserves long session gaps', () => {
  const snapshot = empty(), date = data.shanghaiDate()
  snapshot.trends['cgb:buy'] = [{ time: '2020-01-01 12:00:00', price: 1 }, { time: `${date} 02:00:00`, price: 777 }, { time: `${date} 09:00:00`, price: 780 }]
  data.applyMarket(snapshot)
  assert.deepEqual(data.intraday(data.BANKS[0], 'buy').prices, [777, null, 780])
  assert.deepEqual(data.intraday(data.BANKS[0], 'sell').prices, [])
  const chart = data.intraday(data.BANKS[0], 'buy')
  assert.deepEqual(chart.gaps, [{ index: 1, from: '02:00', to: '09:00' }])
  data.applyMarket({ ...snapshot, quotes: { cgb: { buy: 800, sell: 796, previous: 790, sellPrevious: 786, timestamp: Date.now() } } })
  assert.equal(data.intraday(data.BANKS[0], 'buy'), chart, 'quote updates must reuse the cached chart data')
})

test('intraday keeps source seconds rather than merging distinct points in a minute', () => {
  const snapshot = empty(), date = data.shanghaiDate()
  snapshot.trends['cgb:buy'] = [{ time: `${date} 09:00:01`, price: 780 }, { time: `${date} 09:00:02`, price: 781 }]
  data.applyMarket(snapshot)
  assert.deepEqual(data.intraday(data.BANKS[0], 'buy').times, [`${date} 09:00:01`, `${date} 09:00:02`])
})

test('weekly bars aggregate source OHLC and compute change from the first previous close', () => {
  const row = (date, open, close, high, low, change) => ({ date, open, close, high, low, change, weekend: false })
  const result = data.aggregateBars([
    row('2026-11-23', 100, 105, 107, 99, 5), row('2026-11-24', 105, 102, 106, 98, (102 / 105 - 1) * 100),
    row('2026-11-30', 102, 103, 104, 101, (103 / 102 - 1) * 100),
  ], 'week')
  assert.equal(result.length, 2)
  assert.deepEqual([result[0].open, result[0].close, result[0].high, result[0].low], [100, 102, 107, 98])
  assert.ok(Math.abs(result[0].change - 2) < 1e-9)
})

test('five-day series preserves actual samples and overnight breaks', () => {
  const snapshot = empty()
  snapshot.trends['cgb:five'] = [{ time: '2026-11-30 23:55:00', price: 780 }, { time: '2026-12-01 00:05:00', price: 781 }]
  data.applyMarket(snapshot)
  assert.deepEqual(data.fiveDay(data.BANKS[0]).prices, [780, null, 781])
  assert.equal(data.fiveDay(data.BANKS[0]).times[2], '2026-12-01 00:05:00')
})
