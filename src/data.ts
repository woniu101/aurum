import type { MarketSnapshot } from './market'
export type BankId = 'cgb' | 'czb' | 'cib' | 'cmbc' | 'cncb' | 'icbc'
export type PriceSide = 'buy' | 'sell'
export type Page = 'overview' | 'analysis' | 'compare' | 'calendar' | 'history' | 'alerts' | 'settings'
export type Period = 'today' | 'week' | 'month' | 'halfyear' | 'year' | 'candles' | 'weekly' | 'monthly'
export interface Bank {
  id: BankId; name: string; short: string; mark: string; tint: string;
  buy: number; sell: number; previous: number; sellPrevious: number; high: number; low: number; open: number; change: number; timestamp: number; error?: string
}
export interface AlertRule { id: string; bankId: BankId; side: PriceSide; direction: 'below' | 'above'; value: number; enabled: boolean; triggered?: boolean; immediate?: boolean; oneShot?: boolean; desktop?: boolean; sound?: boolean }
export const INITIAL_ALERTS: AlertRule[] = []
const catalog = [
  ['cgb','广发银行','广发','广','#e57575'], ['czb','浙商银行','浙商','浙','#d89981'],
  ['cib','兴业银行','兴业','兴','#79a8df'], ['cmbc','民生银行','民生','民','#72b8b1'],
  ['cncb','中信银行','中信','信','#bf8cbd'], ['icbc','工商银行','工行','工','#cc9b70'],
]
const emptyBank = (row: string[]): Bank => ({ id: row[0] as BankId, name: row[1], short: row[2], mark: row[3], tint: row[4], buy: NaN, sell: NaN, previous: NaN, sellPrevious: NaN, high: NaN, low: NaN, open: NaN, change: NaN, timestamp: 0 })
export let BANKS = catalog.map(emptyBank)
let market: MarketSnapshot | undefined
const dateFormatter = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit' })
const timeFormatter = new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false })
export const quoteClock = (time: number) => time ? timeFormatter.format(time) : '等待报价'
type Intraday = { labels: string[]; times: string[]; prices: (number | null)[]; gaps: { index: number; from: string; to: string }[] }
const trendCache = new Map<string, { source: unknown; date: string; result: Intraday }>()
const noPoints: { time: string; price: number }[] = []
export function applyMarket(snapshot: MarketSnapshot) {
  const previous = market
  market = snapshot
  const date = shanghaiDate()
  BANKS = catalog.map(row => {
    const b = emptyBank(row), q = snapshot.quotes[b.id]
    const old = BANKS.find(bank => bank.id === b.id)
    if (old && previous?.quotes[b.id] === q && previous?.errors[b.id] === snapshot.errors[b.id] && previous?.trends[`${b.id}:buy`] === snapshot.trends[`${b.id}:buy`]) return old
    if (!q) return { ...b, error: snapshot.errors[b.id] }
    const points = snapshot.trends[`${b.id}:buy`]?.filter(p => p.time.startsWith(date)) ?? []
    return { ...b, ...q, id: b.id, change: (q.buy / q.previous - 1) * 100,
      high: points.length ? Math.max(...points.map(p => p.price)) : NaN, low: points.length ? Math.min(...points.map(p => p.price)) : NaN, open: points[0]?.price ?? NaN, error: snapshot.errors[b.id] }
  })
}
export function shanghaiDate(time = Date.now()) { return dateFormatter.format(time) }
export const money = (n: number) => Number.isFinite(n) ? n.toFixed(2) : '—'
export const signed = (n: number, digits = 2) => Number.isFinite(n) ? `${n > 0 ? '+' : ''}${n.toFixed(digits)}` : '—'
export const sideLabel = (side: PriceSide) => side === 'buy' ? '买入价' : '赎回价'
export function changeFor(bank: Bank, side: PriceSide) { return (bank[side] / (side === 'sell' ? bank.sellPrevious : bank.previous) - 1) * 100 }
export function intraday(bank: Bank, side: PriceSide, _offset = 0) {
  const date = shanghaiDate(), key = `${bank.id}:${side}`
  const source = market?.trends[key] ?? noPoints
  const cached = trendCache.get(key)
  if (cached?.source === source && cached.date === date) return cached.result
  const points = source.filter(p => p.time.startsWith(date))
  const labels: string[] = [], times: string[] = [], prices: (number | null)[] = []
  const gaps: Intraday['gaps'] = []
  let previous = 0
  points.forEach(p => {
    const minute = Number(p.time.slice(11,13)) * 60 + Number(p.time.slice(14,16))
    if (previous && minute - previous > 60) {
      gaps.push({ index: labels.length, from: labels.at(-1)!, to: p.time.slice(11,16) })
      labels.push('无报价时段'); times.push('无报价时段'); prices.push(null)
    }
    labels.push(p.time.slice(11,16)); times.push(p.time); prices.push(p.price); previous = minute
  })
  const result = { labels, times, prices, gaps }
  trendCache.set(key, { source, date, result })
  return result
}
export interface HistoryRow { date: string; open: number; close: number; high: number; low: number; change: number; weekend: boolean }
export function aggregateBars(rows: HistoryRow[], unit: 'week' | 'month'): HistoryRow[] {
  const groups = new Map<string, HistoryRow>()
  for (const row of rows) {
    const date = new Date(`${row.date}T00:00:00Z`)
    if (unit === 'week') date.setUTCDate(date.getUTCDate() - (date.getUTCDay() + 6) % 7)
    const key = unit === 'week' ? date.toISOString().slice(0, 10) : row.date.slice(0, 7)
    const current = groups.get(key)
    if (!current) groups.set(key, { ...row })
    else { const previous = current.close / (1 + current.change / 100); current.close = row.close; current.high = Math.max(current.high, row.high); current.low = Math.min(current.low, row.low); current.change = (row.close / previous - 1) * 100 }
  }
  return [...groups.values()]
}
export function fiveDay(bank: Bank): Intraday {
  const key = `${bank.id}:five`, source = market?.trends[key] ?? noPoints, cached = trendCache.get(key)
  if (cached?.source === source) return cached.result
  const labels: string[] = [], times: string[] = [], prices: (number | null)[] = []
  let previous = ''
  for (const p of source) {
    if (previous && (p.time.slice(0, 10) !== previous.slice(0, 10) || Date.parse(p.time.replace(' ', 'T') + '+08:00') - Date.parse(previous.replace(' ', 'T') + '+08:00') > 3600000)) { labels.push('无报价时段'); times.push('无报价时段'); prices.push(null) }
    labels.push(p.time.slice(5, 16)); times.push(p.time); prices.push(p.price); previous = p.time
  }
  const result = { labels, times, prices, gaps: [] }
  trendCache.set(key, { source, date: '', result }); return result
}
export function history(bank: Bank, side: PriceSide = 'buy', days = 100000): HistoryRow[] {
  // Long-term redemption OHLC is not published by the verified endpoint.
  if (side === 'sell') return []
  return (market?.bars[bank.id] ?? []).slice(-days)
}
export const PAGE_INFO: Record<Page, { title: string; subtitle: string }> = {
  overview: { title: '行情总览', subtitle: '把每一次价格变化，尽收眼底。' },
  analysis: { title: '走势分析', subtitle: '从日内波动，看到更长的趋势。' },
  compare: { title: '银行对比', subtitle: '在同一视角下，比较六家银行的报价。' },
  calendar: { title: '涨跌日历', subtitle: '每一天的市场，都有迹可循。' },
  history: { title: '历史价格', subtitle: '查询、筛选与导出你的行情记录。' },
  alerts: { title: '提醒中心', subtitle: '设定关注的价格，把注意力留给工作。' },
  settings: { title: '偏好设置', subtitle: '打造适合你的行情工作台。' },
}

export function csvDownload(filename: string, rows: (string | number)[][]) {
  const text = '\uFEFF' + rows.map(row => row.map(cell => `"${String(cell).replaceAll('"', '""')}"`).join(',')).join('\r\n')
  const url = URL.createObjectURL(new Blob([text], { type: 'text/csv;charset=utf-8' }))
  const anchor = document.createElement('a')
  anchor.href = url; anchor.download = filename; anchor.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
