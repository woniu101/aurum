import { memo, useEffect, useMemo, useRef, useState } from 'react'
import * as echarts from 'echarts/core'
import { LineChart, CandlestickChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, MarkLineComponent, MarkPointComponent, MarkAreaComponent, DataZoomComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { CircleHelp, Minus, Plus, RotateCcw, Radio } from 'lucide-react'
import type { EChartsCoreOption } from 'echarts/core'
import { Select } from './ui'
import { useCompactViewport } from '../useCompactViewport'
import { extremaMarks } from '../chartGeometry'
import { BANKS, history, intraday, fiveDay, aggregateBars, money } from '../data'
import type { Bank, PriceSide, Period, AlertRule } from '../data'

echarts.use([LineChart, CandlestickChart, GridComponent, TooltipComponent, MarkLineComponent, MarkPointComponent, MarkAreaComponent, DataZoomComponent, CanvasRenderer])
type Option = EChartsCoreOption & { xAxis?: any; series?: any; dataZoom?: any }
export const Chart = memo(function Chart({ option, className = '', label, viewKey = '', compact = false, interaction = 'standard', onInteractionChange, fit = false }: { interaction?: 'standard'|'mouse'; onInteractionChange?: (value: 'standard'|'mouse') => void; fit?: boolean; option: EChartsCoreOption; className?: string; label: string; viewKey?: string; compact?: boolean }) {
  const container = useRef<HTMLDivElement>(null), active = useRef(false), profile = useRef(interaction), ticksRef = useRef<() => void>(() => {})
  const small = useCompactViewport(), mobile = small && !compact && document.documentElement.dataset.platform === 'web'
  const mobileRef = useRef(mobile); mobileRef.current = mobile
  const [point, setPoint] = useState<{time:string;value:string} | null>(null)
  const [height, setHeight] = useState<number>()
  profile.current = interaction
  const element = useRef<HTMLDivElement>(null), instance = useRef<echarts.ECharts | null>(null)
  const latest = useRef<Option>(option), previousKey = useRef(viewKey)
  const pinned = useRef<string | null>(null), selected = useRef(-1), browsing = useRef(false)
  const [inspecting, setInspecting] = useState(false), [help, setHelp] = useState(false)
  const resetRef = useRef<() => void>(() => {}), zoomRef = useRef<(factor: number) => void>(() => {})
  useEffect(() => {
    if (!element.current) return
    const chart = echarts.init(element.current, undefined, { renderer: 'canvas' })
    instance.current = chart
    const updateTicks = () => {
      const labels = latest.current.xAxis?.data ?? []
      if (!labels.length || !latest.current.dataZoom?.length) return
      const zoom = (chart.getOption().dataZoom as any[])?.[0], range = zoom ? zoom.endValue - zoom.startValue + 1 : labels.length
      const visible = Number.isFinite(range) ? range : labels.length
      chart.setOption({ xAxis: { axisLabel: { interval: Math.max(0, Math.ceil(visible / Math.max(3, Math.floor((element.current?.clientWidth ?? 600) / 100))) - 1), showMinLabel: true, showMaxLabel: true } } })
    }
    ticksRef.current = updateTicks
    const applyInteraction = () => {
      if (latest.current.dataZoom?.length) chart.setOption({ dataZoom: [{ zoomOnMouseWheel: profile.current === 'mouse' ? active.current : 'ctrl', moveOnMouseWheel: profile.current === 'mouse' ? false : 'shift' }] })
    }
    const labels = () => (latest.current.xAxis?.data ?? []) as string[]
    const seriesAt = (index: number) => latest.current.series?.findIndex((s: any) => s.data?.[index] !== null && s.data?.[index] !== undefined) ?? -1
    const valid = (index: number) => seriesAt(index) >= 0
    const show = (index: number) => {
      if (!valid(index)) return
      selected.current = index
      const seriesIndex = seriesAt(index)
      const raw = latest.current.series?.[seriesIndex]?.data?.[index]
      const value = Array.isArray(raw) ? raw[1] : raw
      const pixel = chart.convertToPixel({ xAxisIndex: 0, yAxisIndex: 0 }, [index, value]) as number[]
      if (pixel?.every(Number.isFinite)) chart.dispatchAction({ type: 'updateAxisPointer', x: pixel[0], y: pixel[1] })
      if (mobileRef.current) { setPoint({time: labels()[index], value: Array.isArray(raw) ? `开 ${money(raw[0])} · 收 ${money(raw[1])} · 低 ${money(raw[2])} · 高 ${money(raw[3])}` : `${money(Number(raw))} 元/克`}); chart.dispatchAction({type:'hideTip'}) }
      else chart.dispatchAction({ type: 'showTip', seriesIndex, dataIndex: index })
    }
    const zoom = (factor: number) => {
      const z = (chart.getOption().dataZoom as any[])?.[0]
      if (!z) return
      const start = z.start ?? 0, end = z.end ?? 100, span = Math.min(100, Math.max(1, (end - start) * factor)), center = (start + end) / 2
      const next = Math.max(0, Math.min(100 - span, center - span / 2))
      chart.dispatchAction({ type: 'dataZoom', start: next, end: next + span })
    }
    zoomRef.current = zoom
    resetRef.current = () => {
      pinned.current = null; selected.current = -1; browsing.current = false; setInspecting(false); setPoint(null)
      chart.setOption({ tooltip: { triggerOn: 'none' } })
      chart.dispatchAction({ type: 'dataZoom', start: 0, end: 100 }, { silent: true }); updateTicks()
      browsing.current = false; setInspecting(false); chart.dispatchAction({ type: 'hideTip' })
    }
    let frame = 0, width = 0, height = 0, down: [number, number] | null = null
    chart.on('datazoom', () => { browsing.current = true; setInspecting(true); updateTicks() })
    const zr = chart.getZr()
    zr.on('mousedown', e => { if (chart.containPixel('grid', [e.offsetX, e.offsetY])) { element.current?.focus({ preventScroll: true }); active.current = true; applyInteraction() }; down = [e.offsetX, e.offsetY] })
    zr.on('mouseup', e => {
      if (!down || Math.hypot(down[0] - e.offsetX, down[1] - e.offsetY) > 5 || !chart.containPixel('grid', [e.offsetX, e.offsetY])) { down = null; return }
      down = null
      const index = Math.round(chart.convertFromPixel({ xAxisIndex: 0 }, e.offsetX) as number)
      if (!valid(index)) return
      pinned.current = labels()[index]; setInspecting(true)
      chart.setOption({ tooltip: { triggerOn: 'none' } }); show(index)
    })
    zr.on('dblclick', () => { if (profile.current === 'mouse') resetRef.current() })
    zr.on('globalout', () => { if (!pinned.current) chart.dispatchAction({ type: 'hideTip' }) })
    zr.on('mousemove', e => {
      if (pinned.current || down || !chart.containPixel('grid', [e.offsetX, e.offsetY])) return
      const index = Math.round(chart.convertFromPixel({ xAxisIndex: 0 }, e.offsetX) as number)
      show(index)
    })
    const keydown = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('button,input,select,textarea,[role="combobox"]')) return
      if (e.key === 'Escape' && pinned.current) { pinned.current = null; chart.setOption({ tooltip: { triggerOn: 'none' } }); chart.dispatchAction({ type: 'hideTip' }); setInspecting(browsing.current); e.preventDefault(); return }
      if (e.key.toLowerCase() === 'r') { resetRef.current(); e.preventDefault(); return }
      if (e.key === '+' || e.key === '=') { zoom(.7); e.preventDefault(); return }
      if (e.key === '-') { zoom(1.4); e.preventDefault(); return }
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault()
        const step = e.key === 'ArrowLeft' ? -1 : 1
        let index = selected.current < 0 ? labels().length - 1 : selected.current + step
        while (index >= 0 && index < labels().length && !valid(index)) index += step
        if (index < 0 || index >= labels().length) return
        const z = (chart.getOption().dataZoom as any[])?.[0]
        if (z && labels().length > 1) {
          const percent = index / (labels().length - 1) * 100, span = z.end - z.start
          if (percent < z.start || percent > z.end) {
            const start = Math.max(0, Math.min(100 - span, percent - span / 2))
            chart.dispatchAction({ type: 'dataZoom', start, end: start + span })
          }
        }
        pinned.current = labels()[index]; setInspecting(true); chart.setOption({ tooltip: { triggerOn: 'none' } }); show(index)
      }
    }
    // Consume only modified wheel events within this chart; ordinary wheel still scrolls the page.
    const wheel = (e: WheelEvent) => { if (((profile.current === 'mouse' && active.current) || e.ctrlKey || e.shiftKey) && latest.current.dataZoom?.length) e.preventDefault() }
    const node = element.current
    const blur = (e: FocusEvent) => { if (!container.current?.contains(e.relatedTarget as Node)) { active.current = false; applyInteraction() } }
    let touch: {x:number;y:number;inspect:boolean} | null = null, hold: ReturnType<typeof setTimeout> | undefined
    const touchShow = (event: PointerEvent) => {
      const rect=node.getBoundingClientRect(), x=event.clientX-rect.left, y=event.clientY-rect.top
      if (!chart.containPixel('grid',[x,y])) return
      const index=Math.round(chart.convertFromPixel({xAxisIndex:0},x) as number)
      if (valid(index)) { pinned.current=labels()[index]; setInspecting(true); show(index) }
    }
    const pointerDown = (event:PointerEvent) => { if (!mobileRef.current || event.pointerType==='mouse') return; touch={x:event.clientX,y:event.clientY,inspect:false};hold=setTimeout(()=>{if(touch){touch.inspect=true;touchShow(event)}},300) }
    const pointerMove = (event:PointerEvent) => { if(!touch)return; const dx=Math.abs(event.clientX-touch.x),dy=Math.abs(event.clientY-touch.y);if(dy>dx&&dy>6){clearTimeout(hold);touch=null;return}if(dx>6){clearTimeout(hold);touch.inspect=true;touchShow(event)} }
    const pointerUp = (event:PointerEvent) => {clearTimeout(hold);if(touch)touchShow(event);touch=null}
    const pointerCancel = () => {clearTimeout(hold);touch=null}
    node.addEventListener('pointerdown',pointerDown);node.addEventListener('pointermove',pointerMove);node.addEventListener('pointerup',pointerUp);node.addEventListener('pointercancel',pointerCancel)
    node.addEventListener('blur', blur)
    node.addEventListener('keydown', keydown); node.addEventListener('wheel', wheel, { passive: false })
    const observer = new ResizeObserver(() => {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(() => {
        const w = node.clientWidth, h = node.clientHeight
        if (w && h && (width !== w || height !== h)) { width = w; height = h; chart.resize(); updateTicks() }
      })
    })
    observer.observe(node)
    return () => { pointerCancel();node.removeEventListener('pointerdown',pointerDown);node.removeEventListener('pointermove',pointerMove);node.removeEventListener('pointerup',pointerUp);node.removeEventListener('pointercancel',pointerCancel);node.removeEventListener('blur', blur); node.removeEventListener('keydown', keydown); node.removeEventListener('wheel', wheel); cancelAnimationFrame(frame); observer.disconnect(); chart.dispose(); instance.current = null }
  }, [])
  useEffect(() => {
    const chart = instance.current
    if (!chart) return
    const oldLabels = latest.current.xAxis?.data ?? [], next = option as Option
    const same = previousKey.current === viewKey
    const oldZoom = same && browsing.current ? (chart.getOption().dataZoom as any[])?.[0] : null
    const newLabels = next.xAxis?.data ?? []
    let zooms = next.dataZoom?.map((z: any) => z.type === 'inside' ? { ...z, zoomOnMouseWheel: interaction === 'mouse' ? active.current : 'ctrl', moveOnMouseWheel: interaction === 'mouse' ? false : 'shift', ...(mobile ? {disabled:true} : {}) } : mobile ? {...z,show:false} : z)
    if (oldZoom && zooms?.length) {
      const first = newLabels.indexOf(oldLabels[oldZoom.startValue]), last = newLabels.indexOf(oldLabels[oldZoom.endValue])
      zooms = zooms.map((z: any) => first >= 0 && last >= first ? { ...z, startValue: first, endValue: last, start: undefined, end: undefined } : { ...z, start: oldZoom.start, end: oldZoom.end })
    }
    if (!same) { setPoint(null); pinned.current = null; browsing.current = false; selected.current = -1; setInspecting(false) }
    latest.current = next; previousKey.current = viewKey
    chart.setOption({ ...next, ...(mobile ? {grid:{left:12,right:55,top:34,bottom:38}, yAxis:{...(next.yAxis as object),axisLabel:{...((next.yAxis as any)?.axisLabel||{}),fontSize:12,margin:8}}, xAxis:{...next.xAxis,axisLabel:{...next.xAxis?.axisLabel,fontSize:12,margin:12}}} : {}), dataZoom: zooms, axisPointer: { triggerOn: 'none' }, tooltip: { ...(next.tooltip as object), show: !mobile, triggerOn: 'none' } }, { notMerge: true, lazyUpdate: false })
    ticksRef.current()
    if (pinned.current) {
      const index = newLabels.indexOf(pinned.current)
      if (index >= 0) { selected.current = index; const seriesIndex = next.series?.findIndex((s: any) => s.data?.[index] != null) ?? -1; if (seriesIndex >= 0 && !mobile) chart.dispatchAction({ type: 'showTip', seriesIndex, dataIndex: index }) }
      else { pinned.current = null; setInspecting(browsing.current); chart.setOption({ tooltip: { triggerOn: 'none' } }) }
    }
  }, [option, viewKey, interaction, mobile])
  useEffect(() => {
    if (!fit) { setHeight(undefined); return }
    let frame = 0
    const measure = () => { cancelAnimationFrame(frame); frame = requestAnimationFrame(() => { if (container.current) setHeight(window.innerWidth < 768 ? 300 : Math.max(260, Math.min(620, window.innerHeight - container.current.getBoundingClientRect().top - 44))) }) }
    const observer = new ResizeObserver(measure)
    container.current?.closest('.price-panel')?.querySelectorAll('.quote-overview,.chart-toolbar,.panel-heading').forEach(node => observer.observe(node))
    window.addEventListener('resize', measure); measure()
    return () => { observer.disconnect(); cancelAnimationFrame(frame); window.removeEventListener('resize', measure) }
  }, [fit])
  const series = (option.series ?? []) as { data?: unknown[] }[]
  const empty = !series.some(s => s.data?.some(value => value !== null && value !== undefined))
  return <div ref={container} className={'chart ' + className} role="region" aria-label={label} style={{ position: 'relative', height }}>
    {mobile && <div className="chart-point-readout" aria-live="polite"><span>{point?.time || '点击曲线查看点位'}</span>{point && <strong>{point.value}</strong>}{inspecting && <button onClick={()=>resetRef.current()}>实时</button>}</div>}
    {!compact && <div className="chart-navigation">{onInteractionChange && <Select label="图表操作配置" value={interaction} onChange={v => onInteractionChange(v as 'standard'|'mouse')} options={[{value:'standard',label:'鼠标＋键盘'},{value:'mouse',label:'纯鼠标'}]} />}<span className="chart-navigation-spacer"/><button title="缩小（－）" aria-label="缩小图表" onClick={() => zoomRef.current(1.4)}><Minus size={15} /></button><button title="放大（＋）" aria-label="放大图表" onClick={() => zoomRef.current(.7)}><Plus size={15} /></button><button title="重置视图（R）" aria-label="重置图表" onClick={() => resetRef.current()}><RotateCcw size={14} /></button><button title="操作说明" aria-label="图表操作说明" aria-expanded={help} onClick={() => setHelp(v => !v)}><CircleHelp size={15} /></button>{inspecting && <button className="chart-live" onClick={() => resetRef.current()}><Radio size={12} />返回实时</button>}</div>}
    <div className="chart-stage"><div ref={element} className="chart-canvas" tabIndex={0} aria-label={label + '；左右键查看数据，R重置，Esc取消固定'} style={{ width: '100%', height: '100%', touchAction: 'pan-y' }} />
    {compact && inspecting && <button className="chart-live" onClick={() => resetRef.current()}>返回实时</button>}
    {help && <div className="chart-help">{interaction === 'mouse' ? '点击绘图区激活后滚轮缩放 · 拖拽平移 · 双击重置' : 'Ctrl＋滚轮缩放 · 拖拽平移 · Shift＋滚轮横移'}<br />单击固定 · ← → 逐点查看 · Esc 取消固定 · R 重置</div>}
    {empty && <div className="chart-empty">暂无该口径数据</div>}</div>
  </div>
})


export function priceTooltip(input: any, unit = '元/克') {
  const escape = (value: unknown) => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!))
  const rows = (Array.isArray(input) ? input : [input]).filter(p => p.value !== null && p.value !== undefined)
  if (!rows.length) return '该时段无报价'
  return '<div class="price-tooltip"><div>' + escape(rows[0].axisValueLabel) + '</div>' + rows.map(p => {
    if (p.seriesType === 'candlestick') { const v = p.value.length === 5 ? p.value.slice(1) : p.value; return '<div>' + escape(p.seriesName) + '（日K聚合）</div><div>开 ' + money(v[0]) + '　收 ' + money(v[1]) + '</div><div>低 ' + money(v[2]) + '　高 ' + money(v[3]) + '</div>' }
    return '<div>' + p.marker + escape(p.seriesName) + '　<b>' + money(Number(p.value)) + ' ' + escape(unit) + '</b></div>'
  }).join('') + '</div>'
}

export function chartColors(theme: string) {
  return theme === 'dark'
    ? { text: '#8d96a6', line: '#2a303b', gold: '#d6b478', green: '#62bda3', red: '#f08080', surface: '#1a1e26', tooltip: '#e9edf5' }
    : { text: '#718095', line: '#e6e9ef', gold: '#a57732', green: '#25876c', red: '#c94b59', surface: '#ffffff', tooltip: '#202938' }
}

export function priceOption(bank: Bank, side: PriceSide, period: Period, theme: string, rules: AlertRule[], offset = 0, showMA = true, redUp = true): EChartsCoreOption {
  const c = chartColors(theme)
  if (!redUp) [c.red, c.green] = [c.green, c.red]
  const isToday = period === 'today', isFive = period === 'week', isCandles = ['candles', 'weekly', 'monthly'].includes(period)
  const hist = history(bank, side).filter(r => !r.weekend)
  const count = period === 'month' ? 31 : period === 'halfyear' ? 184 : period === 'year' ? 366 : 60
  const daily = period === 'weekly' ? aggregateBars(hist, 'week').slice(-60) : period === 'monthly' ? aggregateBars(hist, 'month').slice(-24) : hist.slice(-count)
  const today = isFive ? fiveDay(bank) : intraday(bank, side, offset)
  const labels = isToday || isFive ? today.times : daily.map(r => r.date)
  const prices = isToday || isFive ? today.prices : daily.map(r => r.close)
  const average = prices.map((_, i) => {
    if (i < 4) return null
    const points = prices.slice(i - 4, i + 1).filter((v): v is number => v !== null)
    return points.length === 5 ? +(points.reduce((sum, v) => sum + v, 0) / points.length).toFixed(2) : null
  })
  const reference = !isToday ? NaN : side === 'sell' ? bank.sellPrevious : bank.previous
  const alertLines = (isToday ? rules : []).filter(r => r.enabled && r.bankId === bank.id && r.side === side).map(r => ({ yAxis: r.value, name: '提醒', lineStyle: { color: c.gold, type: 'dashed' }, label: { formatter: `提醒 ${money(r.value)}`, color: c.gold, position: 'insideEndTop' } }))
  const series = isCandles
    ? [{ name: period === 'weekly' ? '周 K' : period === 'monthly' ? '月 K' : '日 K', type: 'candlestick', data: daily.map(r => [r.open, r.close, r.low, r.high]), itemStyle: { color: c.red, color0: c.green, borderColor: c.red, borderColor0: c.green }, barMaxWidth: 16, markLine: { symbol: 'none', data: alertLines } }]
    : [{ name: !isToday ? '银行参考金价' : side === 'buy' ? '买入价' : '卖出价', type: 'line', data: prices, smooth: false, symbol: 'circle', symbolSize: 6, showSymbol: false, connectNulls: false, lineStyle: { color: c.gold, width: 2 }, itemStyle: { color: c.gold }, areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: theme === 'dark' ? 'rgba(214,180,120,.17)' : 'rgba(165,119,50,.13)' }, { offset: 1, color: 'rgba(214,180,120,0)' }]) }, markPoint: { symbol: 'circle', symbolSize: 7, data: extremaMarks(prices), itemStyle: { color: c.gold }, label: { color: c.tooltip, fontSize: 14, fontWeight: 600, backgroundColor: c.surface, borderColor: c.gold, borderWidth: 1, borderRadius: 5, padding: [5, 8], position: 'top', formatter: (p: { name: string; value: number }) => `${p.name} ${money(p.value)}`, distance: 13 } }, markLine: { silent: true, symbol: 'none', lineStyle: { color: c.text, width: 1, opacity: 0.45, type: 'dashed' }, label: { show: false }, data: [...(Number.isFinite(reference) ? [{ yAxis: reference }] : []), ...alertLines] }, markArea: { silent: true, itemStyle: { color: theme === 'dark' ? '#8d96a615' : '#71809512' }, label: { color: c.text, fontSize: 13, position: 'insideTop' }, data: isToday ? today.gaps.map(g => [{ name: '时段间隔', xAxis: Math.max(0, g.index - 1) }, { xAxis: g.index + 1 }]) : [] } }]
  if (showMA) series.push({ name: isCandles ? 'MA5' : '均线', type: 'line', data: average, smooth: true, symbol: 'none', lineStyle: { color: theme === 'dark' ? '#8e9cab' : '#8795a5', width: 1, type: 'dashed' }, itemStyle: { color: c.text } } as never)
  return {
    animation: false,
    textStyle: { fontFamily: 'Segoe UI, Microsoft YaHei, sans-serif' },
    grid: { left: 28, right: 92, top: 36, bottom: 64 },
    tooltip: { trigger: 'axis', formatter: (params: any) => priceTooltip(params), confine: true, backgroundColor: c.surface, borderColor: c.line, textStyle: { color: c.tooltip, fontSize: 14 }, extraCssText: 'box-shadow:0 8px 32px #0002;border-radius:10px;', axisPointer: { type: 'cross', snap: true, label: { backgroundColor: theme === 'dark' ? '#373e4b' : '#526172' } }, valueFormatter: (value: unknown) => typeof value === 'number' ? `${money(value)} 元/克` : '暂无数据' },
    xAxis: { type: 'category', data: labels, boundaryGap: isCandles, axisLine: { lineStyle: { color: c.line } }, axisTick: { show: false }, axisLabel: { color: c.text, fontSize: 14, margin: 16, hideOverlap: true, interval: 'auto', formatter: (v: string) => v === '无报价时段' ? '' : v.length > 10 ? (isFive ? v.slice(5, 16) : v.slice(11, 16)) : v.slice(5).replace('-', '/') }, axisPointer: { snap: true, label: { formatter: (p: { value: string }) => p.value } } },
    yAxis: { type: 'value', axisPointer: { snap: true }, position: 'right', scale: true, min: (extent: { min: number; max: number }) => extent.min - Math.max((extent.max - extent.min) * .15, .5), max: (extent: { min: number; max: number }) => extent.max + Math.max((extent.max - extent.min) * .15, .5), splitNumber: 4, axisLabel: { color: c.text, fontSize: 14, margin: 13, formatter: (v: number) => v.toFixed(2) }, splitLine: { lineStyle: { color: c.line, type: 'dashed', opacity: 0.65 } } },
    dataZoom: [{ type: 'inside', start: 0, end: 100, zoomOnMouseWheel: 'ctrl', moveOnMouseWheel: 'shift', moveOnMouseMove: true, filterMode: 'filter' }, { type: 'slider', height: 18, bottom: 1, borderColor: 'transparent', fillerColor: theme === 'dark' ? '#d6b47814' : '#a5773212', handleStyle: { color: c.gold }, dataBackground: { lineStyle: { color: c.text }, areaStyle: { color: c.line } }, textStyle: { color: c.text } }],
    series,
  }
}

export function comparisonOption(ids: string[], side: PriceSide, theme: string, relative: boolean): EChartsCoreOption {
  const c = chartColors(theme)
  const labels = [...new Set(BANKS.filter(b => ids.includes(b.id)).flatMap(b => intraday(b, side).times))].filter(v => v !== '无报价时段').sort()
  const palette = [c.gold, '#7fa7d3', '#a695ce', c.green, '#d68c8c', '#809598']
  return {
    animation: false, grid: { left: 22, right: 83, top: 30, bottom: 64 },
    tooltip: { trigger: 'axis', formatter: (p: any) => priceTooltip(p, relative ? '%' : '元/克'), confine: true, backgroundColor: c.surface, borderColor: c.line, textStyle: { color: c.tooltip, fontSize: 14 }, axisPointer: { type: 'cross', snap: true } },
    dataZoom: [{ type: 'inside', zoomOnMouseWheel: 'ctrl', moveOnMouseWheel: 'shift', filterMode: 'filter' }, { type: 'slider', height: 18, bottom: 0 }],
    xAxis: { type: 'category', data: labels, axisPointer: { snap: true }, axisLabel: { color: c.text, fontSize: 14, interval: 'auto', formatter: (v: string) => v.slice(11, 16), margin: 16, hideOverlap: true }, axisTick: { show: false }, axisLine: { lineStyle: { color: c.line } } },
    yAxis: { type: 'value', axisPointer: { snap: true }, scale: true, position: 'right', splitNumber: 4, axisLabel: { color: c.text, fontSize: 14, formatter: (v: number) => `${v.toFixed(1)}${relative ? '%' : ''}` }, splitLine: { lineStyle: { color: c.line, type: 'dashed' } } },
    series: BANKS.filter(b => ids.includes(b.id)).map(b => {
      const points = intraday(b, side)
      const byTime = new Map(points.times.map((time, i) => [time, points.prices[i]]))
      const data = labels.map(time => byTime.get(time) ?? null)
      const first = data.find((v): v is number => v !== null)!
      return { name: b.name, type: 'line', data: relative ? data.map(v => v === null ? null : +((v / first - 1) * 100).toFixed(3)) : data, symbol: 'none', lineStyle: { width: b.id === 'cgb' ? 2.5 : 1.5, color: palette[BANKS.indexOf(b)] }, itemStyle: { color: palette[BANKS.indexOf(b)] } }
    }),
  }
}

export function Sparkline({ bank, side = 'buy', className = '' }: { bank: Bank; side?: PriceSide; className?: string }) {
  const trend = intraday(bank, side)
  const points = useMemo(() => {
    const data = trend.prices.filter((v): v is number => v !== null)
    const min = Math.min(...data), max = Math.max(...data)
    return data.map((v, i) => `${(i / Math.max(1, data.length - 1) * 140).toFixed(1)},${(36 - (v - min) / Math.max(0.01, max - min) * 29).toFixed(1)}`).join(' ')
  }, [trend])
  const change = (bank[side] / (side === 'buy' ? bank.previous : bank.sellPrevious) - 1) * 100
  return <svg className={`sparkline ${className}`} style={{ color: !Number.isFinite(change) || change === 0 ? 'var(--muted)' : change > 0 ? 'var(--positive)' : 'var(--negative)' }} viewBox="0 0 140 44" preserveAspectRatio="none" role="img" aria-label={`${bank.name}当天走势`}><polyline points={points} fill="none" stroke="currentColor" strokeWidth="1.8" vectorEffect="non-scaling-stroke" /></svg>
}
