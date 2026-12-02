import { readFileSync } from 'node:fs'
import { performance } from 'node:perf_hooks'
import { applyMarket, BANKS, intraday } from '../src/data.ts'
const snapshot = JSON.parse(readFileSync(process.argv[2] ?? '.qa/live-snapshot.json', 'utf8'))
const dateOptions = { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit' }
let start = performance.now()
for (const points of Object.values(snapshot.trends)) {
  points.filter(point => point.time.startsWith(new Intl.DateTimeFormat('en-CA', dateOptions).format(Date.now())))
}
const baseline = performance.now() - start
start = performance.now()
applyMarket(snapshot)
for (const bank of BANKS) for (const side of ['buy', 'sell']) intraday(bank, side)
const first = performance.now() - start
start = performance.now()
for (let round = 0; round < 100; round++) for (const bank of BANKS) for (const side of ['buy', 'sell']) intraday(bank, side)
const cached = (performance.now() - start) / 100
console.log(JSON.stringify({ points: Object.values(snapshot.trends).reduce((sum, points) => sum + points.length, 0), baselineMs: +baseline.toFixed(2), firstPassMs: +first.toFixed(2), cachedPassMs: +cached.toFixed(3) }, null, 2))
