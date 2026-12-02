import { useEffect, useMemo, useRef, useState } from 'react'
import type { CSSProperties, MouseEvent } from 'react'
import { ArrowDownLeft, ArrowUpRight, LockKeyhole, LockKeyholeOpen, Settings2, X, Check, MoreHorizontal, Clock3, TriangleAlert, Minus } from 'lucide-react'
import { invoke } from '@tauri-apps/api/core'
import { BANKS, changeFor, intraday, money, quoteClock, signed, sideLabel, shanghaiDate } from '../data'
import type { BankId, PriceSide } from '../data'
import { desktop, useMarket, usePreference, showMain, acknowledgeAlert } from '../market'
import { alertDistance } from '../alertState'
import { Chart, chartColors, priceTooltip } from './Chart'
import { cn } from './ui'
import { reminderSummary } from '../reminderState'
import { ReminderIndicator, ReminderBell } from './ReminderIndicator'

export type FloatMode = 'micro' | 'price' | 'dual' | 'chart'
export const FLOAT_WIDTH = { micro: 136, price: 240, dual: 290, chart: 340 }
export function FloatModes({ mode, onChange }: { mode: FloatMode; onChange: (mode: FloatMode) => void }) {
  return <div className="float-modes" role="group" aria-label="金价速览显示模式">{([{ id: 'micro', label: '极简' }, { id: 'price', label: '简洁' }, { id: 'dual', label: '双价' }, { id: 'chart', label: '走势' }] as const).map(item => <button key={item.id} aria-label={item.label + '模式'} aria-pressed={mode === item.id} className={cn(mode === item.id && 'active')} onClick={() => onChange(item.id)}>{item.label}</button>)}</div>
}
export function FloatingCard({ native = false, onClose, onSettings, onExpand }: { native?: boolean; onClose?: () => void; onSettings: () => void; onExpand: () => void }) {
  const market = useMarket()
  const [bankId] = usePreference<BankId>('bank', 'cgb'), [side] = usePreference<PriceSide>('side', 'buy')
  const [theme] = usePreference('theme', 'dark'), [mode] = usePreference<FloatMode>('floatMode', 'chart')
  const [opacity] = usePreference('opacity', 96), [locked, setLocked] = usePreference('floatLocked', false)
  const bank = BANKS.find(b => b.id === bankId) ?? BANKS[0]
  const width = mode === 'micro' ? Math.max(128, 46 + money(bank.buy).length * 15) : FLOAT_WIDTH[mode]
  const [clock, setClock] = useState(Date.now()), [dragError,setDragError]=useState('')
  useEffect(() => { const timer = window.setInterval(() => setClock(Date.now()), 5000); return () => clearInterval(timer) }, [])
  const stale = !bank.timestamp || clock - bank.timestamp > 120000 || Boolean(bank.error)
  const day = shanghaiDate(clock), trend = intraday(bank, side), c = chartColors(theme)
  const option = useMemo(() => ({
    animation: false, grid: { left: 3, right: 3, top: 7, bottom: 7 },
    tooltip: { trigger: 'axis', confine: true, formatter: (params: any) => priceTooltip(params), backgroundColor: c.surface, borderColor: c.line, textStyle: { color: c.tooltip, fontSize: 13 }, axisPointer: { type: 'cross', snap: true, label: { show: false } } },
    xAxis: { type: 'category', data: trend.times, show: false, boundaryGap: false, axisPointer: { snap: true } },
    yAxis: { type: 'value', scale: true, show: false, axisPointer: { snap: true } },
    series: [{ name: sideLabel(side), type: 'line', data: trend.prices, symbol: 'circle', symbolSize: 5, showSymbol: false, connectNulls: false, lineStyle: { color: c.gold, width: 2 }, itemStyle: { color: c.gold }, areaStyle: { color: theme === 'dark' ? '#dfbd8114' : '#986d2810' } }]
  }), [trend, side, theme, day])
  const card = useRef<HTMLElement>(null), lastPress = useRef({ time: 0, x: 0, y: 0 })
  useEffect(() => {
    if (!native || !desktop || !card.current) return
    let timer = 0, last = ''
    const fit = () => {
      clearTimeout(timer)
      timer = window.setTimeout(() => {
        if (!card.current) return
        const height = Math.ceil(card.current.getBoundingClientRect().height), size = width + ':' + height
        if (size !== last) { last = size; void invoke('fit_floating', { width: width+4, height: height+4 }).catch(error => console.error('floating sizing', error)) }
      }, 35)
    }
    const observer = new ResizeObserver(fit); observer.observe(card.current); fit()
    return () => { clearTimeout(timer); observer.disconnect() }
  }, [native, mode, width])
  const summary = reminderSummary(market, clock, bank.id)
  const drag = (e: MouseEvent<HTMLElement>) => {
    if (!native || locked || e.button !== 0 || (e.target as HTMLElement).closest('button,a,input,select,[role=combobox]')) return
    e.preventDefault();setDragError('')
    void invoke('begin_floating_drag').catch(error => setDragError(String(error)))
  }
  const rules = market.rules.filter(r => r.enabled && r.bankId === bank.id)
  const unread = market.events.filter(e => !e.read && (e.bankId === bank.id || !e.bankId)), last = unread.at(-1)
  const nearest = [...rules].filter(r => r.side === side).sort((a, b) => Math.abs(bank[side] - a.value) - Math.abs(bank[side] - b.value))[0]
  const change = changeFor(bank, side)
  const buyChange = changeFor(bank, 'buy')
  const prices = trend.prices.filter((p): p is number => p !== null)
  const menu = async () => {
    if (!native || !desktop) { onSettings(); return }
    await invoke('open_menu', { source: 'floating' })
  }
  if (mode === 'micro') return <section ref={card} className={cn('gold-peek', 'peek-mode-micro', stale && 'is-stale', unread.length > 0 && 'has-unread', !native && 'peek-preview', locked ? 'is-locked':'is-unlocked')} style={{ width, '--peek-opacity': opacity / 100 } as CSSProperties} aria-label={bank.name + '买入价 ' + money(bank.buy) + (stale ? '，行情过期' : '') + '，' + unread.length + '条未读提醒'} title={bank.name + ' · 买入价（元/克）\n来源 ' + quoteClock(bank.timestamp) + (stale ? ' · 行情过期' : '') + (last ? '\n' + last.message : '') + '\n拖动移动，双击打开走势，右键切换模式' + (dragError ? '\n拖动失败：'+dragError : '')} onMouseDown={e => { if (!native || e.button !== 0) return; const previous = lastPress.current, time = Date.now(); if (time - previous.time < 350 && Math.hypot(e.screenX - previous.x, e.screenY - previous.y) < 5) { lastPress.current.time = 0; onExpand(); return }; lastPress.current = { time, x: e.screenX, y: e.screenY }; drag(e) }} onDoubleClick={onExpand} onContextMenu={e => { e.preventDefault(); void menu() }}><span className={cn('micro-direction', Number.isFinite(buyChange) && buyChange !== 0 && (buyChange > 0 ? 'up' : 'down'))} title={'买入价较昨收 ' + signed(buyChange) + '%'} aria-label={Number.isFinite(buyChange) ? buyChange > 0 ? '较昨收上涨' : buyChange < 0 ? '较昨收下跌' : '较昨收持平' : '等待有效报价'}>{!Number.isFinite(buyChange) || buyChange === 0 ? <Minus size={22}/> : buyChange > 0 ? <ArrowUpRight size={22} strokeWidth={2.5}/> : <ArrowDownLeft size={22} strokeWidth={2.5}/>}</span><strong>{money(bank.buy)}</strong></section>
  return <section ref={card} className={cn('gold-peek', 'peek-mode-' + mode, !native && 'peek-preview', unread.length > 0 && 'has-unread', locked ? 'is-locked':'is-unlocked')} style={{ width, '--peek-opacity': opacity / 100 } as CSSProperties} aria-label="金价速览" onContextMenu={e => { e.preventDefault(); void menu() }}>
    <header className={cn('peek-header', locked && 'is-locked')} onMouseDown={drag} title={locked ? '位置已锁定' : '拖动名称或空白区域移动'}>
      <span className="peek-bank">{mode === 'price' ? bank.short : bank.name}<span>{mode === 'dual' ? '积存金' : side === 'buy' ? '买入' : '赎回'}</span></span>
      <div className="peek-tools">
        <button title={locked ? '位置已锁定，点击解锁' : '允许拖动，点击锁定'} className="peek-icon" aria-label={locked ? '解锁位置' : '锁定位置'} aria-pressed={locked} onClick={() => setLocked(v => !v)}>{locked ? <LockKeyhole size={14} /> : <LockKeyholeOpen size={14} />}</button>
        <button className="peek-icon" title="更多操作" aria-label="速览更多操作" onClick={() => void menu()}><MoreHorizontal size={16} /></button>
        {onClose && <button className="peek-icon" title="关闭" aria-label="关闭金价速览" onClick={onClose}><X size={15} /></button>}
      </div>
    </header>
    <div className="peek-content">
      {mode === 'dual' ? <div className="peek-dual peek-movable" onMouseDown={drag}><div><span>买入价</span><strong>{money(bank.buy)}</strong></div><div><span>赎回价</span><strong>{money(bank.sell)}</strong></div></div> : <div className="peek-quote peek-movable" onMouseDown={drag}><strong>{money(bank[side])}</strong><span className={cn('peek-change', change >= 0 ? 'up' : 'down')}>{change >= 0 ? <ArrowUpRight size={13} /> : <ArrowDownLeft size={13} />}{signed(change)}%</span></div>}
      {mode === 'chart' && <><Chart compact viewKey={bank.id + ':' + side} option={option} className="peek-chart" label={bank.name + '当天分时走势'} /><div className="peek-range"><span>低 {money(prices.length ? Math.min(...prices) : NaN)}</span><span>高 {money(prices.length ? Math.max(...prices) : NaN)}</span></div></>}
      {mode === 'dual' && <div className="peek-spread"><span>价差 {money(bank.buy - bank.sell)} 元/克</span><span className={change >= 0 ? 'up' : 'down'}>{signed(change)}%</span></div>}
      {mode !== 'price' && (last || nearest) && <div className={cn('peek-alert', last && 'triggered')}><button onClick={() => void showMain('alerts')}><ReminderBell size={13} unread={Boolean(last)}/><span>{last ? last.message : (nearest!.side === 'buy' ? '买' : '赎') + (nearest!.direction === 'below' ? '≤' : '≥') + money(nearest!.value) + ' · ' + (stale ? '等待有效行情' : alertDistance(nearest!))}</span></button>{last && <button title="标记该条已读" aria-label="标记提醒已读" onClick={() => void acknowledgeAlert(last.id)}><Check size={14} /></button>}</div>}
    </div>
    {dragError && <div className="peek-drag-error" role="alert">拖动失败，请重试或重新打开速览。</div>}
    <footer className="peek-footer"><span className={cn('peek-time', stale && 'stale')} title={'来源报价时间 ' + quoteClock(bank.timestamp)}>{stale ? <TriangleAlert size={13} /> : <Clock3 size={13} />}{stale ? '行情过期' : quoteClock(bank.timestamp)}</span>
      {mode === 'price' ? (summary.monitoring || summary.unread > 0) && <button className={cn('peek-mini-alert', unread.length > 0 && 'triggered')} aria-label={bank.name+' · '+summary.label} title={bank.name+' · '+summary.label+(last ? '\n'+last.message : '')} onClick={() => void showMain('alerts')}><ReminderIndicator summary={summary} size={18}/></button> : <div><button className="peek-icon" title="设置" aria-label="打开悬浮窗设置" onClick={onSettings}><Settings2 size={15} /></button><button className="peek-icon" title="打开完整走势" aria-label="打开完整走势" onClick={onExpand}><ArrowUpRight size={17} /></button></div>}
    </footer>
  </section>
}

