import { useEffect, useLayoutEffect, useMemo, useState } from 'react'
import type { CSSProperties, ReactNode } from 'react'
import * as Tooltip from '@radix-ui/react-tooltip'
import { Activity, ArrowDownLeft, ArrowUpRight, Bell, BellRing, CalendarDays, ChartCandlestick, ChartNoAxesCombined, Check, ChevronDown, ChevronLeft, ChevronRight, CircleHelp, Download, Expand, FlaskConical, History, LayoutDashboard, LayoutPanelTop, Maximize2, Monitor, Moon, PanelBottom, Plus, Radio, RefreshCw, Search, Settings2, ShieldCheck, SlidersHorizontal, Sparkles, Sun } from 'lucide-react'
import { BANKS, INITIAL_ALERTS, PAGE_INFO, csvDownload, history, intraday, money, sideLabel, signed, changeFor, shanghaiDate, quoteClock } from './data'
import type { AlertRule, Bank, BankId, Page, Period, PriceSide } from './data'
import { Chart, Sparkline, comparisonOption, priceOption } from './components/Chart'
import { Button, Hint, Modal, Switch, Select, cn } from './components/ui'
import { desktop, setChartDemand, useMarket, usePreference, refreshQuotes, showMain, taskbarStatus } from './market'
import { Desk } from './components/Desk'
import { CapsuleSettings } from './components/Capsule'
import type { FloatMode } from './floatModes'
import { FloatingCard, FloatModes } from './components/Floating'
import { MarketSource } from './components/MarketSource'
import { WebConnection } from './components/WebConnection'
import { DateRangePicker } from './components/DateRangePicker'
import { Alerts } from './components/Alerts'
import { alertState, alertDistance } from './alertState'
import { useScrollHints } from './useScrollHints'
import { reminderSummary } from './reminderState'
import { ReminderIndicator } from './components/ReminderIndicator'
import { NotificationTest } from './components/NotificationTest'
import { Toast } from './components/Toast'
import type { Notice } from './components/Toast'
import { VERSION } from './version'
import { ServiceStatus } from './components/ServiceStatus'
import { useCompactViewport } from './useCompactViewport'
import { Updates, WebUpdate } from './components/Updates'
import { WindowBehavior, WindowBehaviorSetting } from './components/WindowBehavior'

const NAV: { id: Page; label: string; icon: typeof Activity }[] = [
  { id: 'overview', label: '行情总览', icon: LayoutDashboard },
  { id: 'analysis', label: '走势分析', icon: ChartCandlestick },
  { id: 'compare', label: '银行对比', icon: ChartNoAxesCombined },
  { id: 'calendar', label: '涨跌日历', icon: CalendarDays },
  { id: 'history', label: '历史价格', icon: History },
  { id: 'alerts', label: '提醒中心', icon: Bell },
]
const PERIODS: { id: Period; label: string }[] = [{ id: 'today', label: '分时' }, { id: 'week', label: '五日分时' }, { id: 'month', label: '近一月' }, { id: 'year', label: '近一年' }, { id: 'candles', label: '日 K' }]

const useSaved = usePreference

function BankMark({ bank, small = false }: { bank: Bank; small?: boolean }) {
  return <span className={cn('bank-mark', small && 'bank-mark-small')} style={{ '--bank-tint': bank.tint } as CSSProperties} aria-hidden="true">{bank.mark}</span>
}

function Change({ value, icon = false }: { value: number; icon?: boolean }) {
  return <span className={cn('change', !Number.isFinite(value) || value === 0 ? '' : value > 0 ? 'up' : 'down')}>{icon && Number.isFinite(value) && value !== 0 && (value > 0 ? <ArrowUpRight size={14} /> : <ArrowDownLeft size={14} />)}{Number.isFinite(value)?signed(value)+'%':'—'}</span>
}

function BankSelect({ value, onChange, all = false }: { value: string; onChange: (id: string) => void; all?: boolean }) {
  return <Select label="选择银行" value={value} onChange={onChange} options={[...(all ? [{ value: 'all', label: '全部银行' }] : []), ...BANKS.map(b => ({ value: b.id, label: b.name, mark: b.mark }))]} />
}

function SideToggle({ side, onChange }: { side: PriceSide; onChange: (value: PriceSide) => void }) {
  return <div className="segmented" role="group" aria-label="报价方向"><button type="button" className={cn(side === 'buy' && 'active')} aria-pressed={side === 'buy'} onClick={() => onChange('buy')}>买入价</button><button type="button" className={cn(side === 'sell' && 'active')} aria-pressed={side === 'sell'} onClick={() => onChange('sell')}>卖出价</button></div>
}

function Panel({ className, children }: { className?: string; children: ReactNode }) {
  return <section className={cn('panel', className)}>{children}</section>
}

export default function App() {
  useScrollHints()
  const compactViewport = useCompactViewport(), mobile = !desktop && compactViewport
  const [periodPicker, setPeriodPicker] = useState(false), [chartTools, setChartTools] = useState(false)
  const market = useMarket()
  const nativeFloating = new URLSearchParams(location.search).get("window") === "floating"
  const [clock, setClock] = useState(Date.now())
  const [taskStatus, setTaskStatus] = useState("尚未开启任务栏显示")
  const [page, setPage] = useState<Page>(() => { const route = location.hash.slice(1); return route in PAGE_INFO ? route as Page : 'overview' })
  const [theme, setTheme] = useSaved<'dark' | 'light'>('theme', 'dark')
  const [bankId, setBankId] = useSaved<BankId>('bank', 'cgb')
  const bank = BANKS.find(b => b.id === bankId) ?? BANKS[0]
  const [side, setSide] = useSaved<PriceSide>('side', 'buy')
  const [period, setPeriod] = useState<Period>('today')
  const [rules, setRules] = useSaved<AlertRule[]>('alerts', INITIAL_ALERTS)
  const [compact, setCompact] = useSaved('compact', false)
  const [redUp, setRedUp] = useSaved('redUp', true)
  const [focusedChart, setFocusedChart] = useState(false), [showMore, setShowMore] = useState(false)
  const [interaction, setInteraction] = useSaved<'standard'|'mouse'>('chartInteraction', 'standard')
  const [showMA, setShowMA] = useState(true)
  
  const stale = !bank.timestamp || clock - bank.timestamp > 120000 || Boolean(bank.error) || (!desktop && Boolean(market.errors.gateway))
  const [toast, setToast] = useState<Notice | null>(null)
  const [showAlert, setShowAlert] = useState(false)
  const [editingRule, setEditingRule] = useState<AlertRule | null>(null)
  const [displayTarget, setDisplayTarget] = useState<'floating' | 'taskbar' | null>(null)
  const showDisplay = displayTarget !== null
  const [showHelp, setShowHelp] = useState(false)
  const [showSearch, setShowSearch] = useState(false)
  const [query, setQuery] = useState('')
  const [floating, setFloating] = useSaved('floating', false)
  const [taskbar, setTaskbar] = useSaved('taskbar', false)
  const [floatMode, setFloatMode] = useSaved<FloatMode>('floatMode', 'chart')
  const [taskbarAlign, setTaskbarAlign] = useSaved<'right' | 'left'>('taskbarAlign', 'right')
  const [taskbarInset, setTaskbarInset] = useSaved('taskbarInset', 0)
  const [taskbarWidth, setTaskbarWidth] = useSaved('taskbarWidth', 240)
  const [taskbarLayout, setTaskbarLayout] = useSaved<'compact' | 'standard'>('taskbarLayout', 'compact')
  const [taskbarTheme, setTaskbarTheme] = useSaved('taskbarTheme', 'auto')
  const [notifyDesktop, setNotifyDesktop] = useSaved('notifyDesktop', true)
  const [notifySound, setNotifySound] = useSaved('notifySound', false)
  const [opacity, setOpacity] = useSaved('opacity', 96)
  const [quietNight,setQuietNight] = useSaved('quietNight',false)
  const [silent, setSilent] = useSaved('silent', false)
  const [interval, setIntervalValue] = useSaved('interval', desktop ? '2' : '5')
  const offset = 0
  const quoteTime = quoteClock(bank.timestamp)
  const reminders = reminderSummary(market, clock)
  const bankReminders = reminderSummary(market, clock, bank.id)
  const [compareIds, setCompareIds] = useState<string[]>(['cgb', 'czb', 'cib'])
  const [relative, setRelative] = useState(false)

  useEffect(() => { if (!desktop) historyReplace(page) }, [page])
  useEffect(() => { const listener=()=>{const route=location.hash.slice(1);if(route in PAGE_INFO)setPage(route as Page)};window.addEventListener('hashchange',listener);return()=>window.removeEventListener('hashchange',listener) },[])
  useEffect(() => { if (!focusedChart) return; const old=document.body.style.overflow;document.body.style.overflow='hidden';const close=(e:KeyboardEvent)=>{if(e.key==='Escape'&&!e.defaultPrevented)setFocusedChart(false)};window.addEventListener('keydown',close);return()=>{document.body.style.overflow=old;window.removeEventListener('keydown',close)} },[focusedChart])
  useEffect(() => { setFocusedChart(false) },[page])
  useEffect(() => { document.documentElement.dataset.theme = theme; document.documentElement.dataset.redUp = String(redUp) }, [theme, redUp])
  useLayoutEffect(() => { window.scrollTo({top:0,left:0,behavior:'instant'});const frame=requestAnimationFrame(()=>window.scrollTo({top:0,left:0,behavior:'instant'}));return()=>cancelAnimationFrame(frame) }, [page])
  useEffect(() => { if (!toast) return; const timer = window.setTimeout(() => setToast(null), 4200); return () => window.clearTimeout(timer) }, [toast])
  useEffect(() => { const timer = window.setInterval(() => setClock(Date.now()), 5000); return () => window.clearInterval(timer) }, [])
  useEffect(() => { const listener = (e: Event) => setToast({message:(e as CustomEvent<string>).detail,kind:'error'}); window.addEventListener('aurum-error', listener); return () => window.removeEventListener('aurum-error', listener) }, [])
  useEffect(() => { if (!showDisplay && page !== 'settings') return; const read = () => void taskbarStatus().then(s => setTaskStatus(s.message)); read(); const timer = window.setInterval(read, 2000); return () => window.clearInterval(timer) }, [showDisplay, page])
  useEffect(() => {
    const navigate = (event: Event) => { const { page: target, panel } = (event as CustomEvent<{ page: Page; panel?: 'floating' | 'taskbar' }>).detail; if (target in PAGE_INFO) setPage(target); if (panel === 'floating' || panel === 'taskbar') setDisplayTarget(panel); else setDisplayTarget(null) }
    window.addEventListener('aurum-navigate', navigate); return () => window.removeEventListener('aurum-navigate', navigate)
  }, [])
  useEffect(() => { const last = market.events.at(-1); if (last && Date.now() - last.time < 15000) setToast({message:last.message,kind:'price'}) }, [market.events.at(-1)?.id ?? market.events.at(-1)?.time])
  useEffect(() => {
    const listener = (e: KeyboardEvent) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); setShowSearch(s => !s) } }
    window.addEventListener('keydown', listener)
    return () => window.removeEventListener('keydown', listener)
  }, [])

  const option = useMemo(() => !nativeFloating && (page === 'overview' || page === 'analysis') ? priceOption(bank, side, period, theme, rules, offset, showMA, redUp) : {}, [nativeFloating, page, bank.id, bank.previous, bank.sellPrevious, side, period, theme, rules, offset, showMA, redUp, market.trends[`${bank.id}:${side}`], market.trends[`${bank.id}:five`], market.bars[bank.id], shanghaiDate(clock)])
  useEffect(() => {
    if (desktop) return
    const visible = new Set<string>()
    const update = () => setChartDemand({ page,period,active:bankId,side,visible:[...visible],compare:compareIds })
    update()
    if (page !== 'overview') return
    if (!window.IntersectionObserver) { BANKS.forEach(b=>visible.add(b.id)); update(); return }
    const observer=new IntersectionObserver(entries=>{
      for (const entry of entries) {
        const id=(entry.target as HTMLElement).dataset.bank!
        if(entry.isIntersecting) visible.add(id)
        else visible.delete(id)
      }
      update()
    })
    document.querySelectorAll('.bank-card[data-bank]').forEach(el=>observer.observe(el))
    return ()=>observer.disconnect()
  },[page,period,bankId,side,compareIds])
  const comparison = useMemo(() => page === 'compare' ? comparisonOption(compareIds, side, theme, relative) : {}, [page, compareIds, side, theme, relative, market.trends])
  const notify = (message: string) => setToast({message,kind:'info'})
  const newAlert = () => { setEditingRule(null); setShowAlert(true) }
  const editAlert = (rule: AlertRule) => { setEditingRule(rule); setShowAlert(true) }
  const changeBank = (id: string) => setBankId(id as BankId)
  const refresh = () => { void refreshQuotes().then(() => notify('已请求后台刷新行情。')).catch(e => notify(String(e))) }
  if (nativeFloating) return <Tooltip.Provider><FloatingCard native onClose={() => setFloating(false)} onExpand={() => void showMain('analysis')} onSettings={() => void showMain('settings', 'floating')} /></Tooltip.Provider>

  function chartPanel(large = false) {
    return <Panel className={cn('price-panel', large && 'price-panel-large', focusedChart && 'is-focused')}>
      <div className="panel-heading"><div className="heading-with-icon"><BankMark bank={bank} small /><h2>{bank.name}积存金</h2><span className="subtle-tag">京东</span></div><div className="heading-actions"><SideToggle side={side} onChange={setSide} /><Hint text={focusedChart ? "退出专注看图" : "专注看图"}><button className="icon-button" aria-label={focusedChart ? "退出专注看图" : "专注看图"} onClick={() => setFocusedChart(v => !v)}><Expand size={17} /></button></Hint></div></div>
      <div className="quote-overview">{(['buy','sell'] as const).map(direction=><button key={direction} className={cn('quote-cell',side===direction&&'selected')} onClick={()=>setSide(direction)} aria-pressed={side===direction}><span>{sideLabel(direction)} <small>元/克</small></span><strong>{money(bank[direction])}</strong></button>)}</div><div className="quote-detail-bar"><span>{side==='buy'?'买入昨收':'卖出昨收'} <b>{money(side==='buy'?bank.previous:bank.sellPrevious)}</b></span><span>日内涨跌 <Change value={changeFor(bank,side)}/></span><span>来源 {quoteTime}</span></div>
      <div className="chart-toolbar desktop-chart-toolbar"><div className="chart-tabs" role="group" aria-label="走势周期">{PERIODS.map(p => <button key={p.id} className={cn(period === p.id && 'active')} aria-pressed={period === p.id} onClick={() => { setPeriod(p.id) }}>{p.label}</button>)}<Select label="其他周期：近半年、周 K、月 K" placeholder="其他周期" value={['halfyear','weekly','monthly'].includes(period) ? period : ''} onChange={value => { setPeriod(value as Period) }} options={[{value:'halfyear',label:'近半年'},{value:'weekly',label:'周 K'},{value:'monthly',label:'月 K'}]} /></div><div className="chart-options"><button className={cn('text-action', showMA && 'gold-text')} onClick={() => setShowMA(m => !m)} aria-pressed={showMA}><Activity size={14} />{['candles', 'weekly', 'monthly'].includes(period) ? 'MA5' : '均线'}</button><Hint text={period==='today'?'在所选报价方向新增阈值线':'为当前报价方向创建提醒，参考图不叠加阈值'}><button className="icon-button" aria-label={period==='today'?'添加价格阈值线':'为当前报价方向创建提醒'} onClick={newAlert}><SlidersHorizontal size={16} /></button></Hint></div></div>
      {mobile && <div className="mobile-chart-toolbar"><div className="mobile-periods">{PERIODS.slice(0,3).map(p=><button key={p.id} className={cn(period===p.id&&'active')} onClick={()=>{setPeriod(p.id)}}>{p.id==='week'?'五日':p.label}</button>)}<button className={cn(!['today','week','month'].includes(period)&&'active')} aria-label="选择图表周期" onClick={()=>setPeriodPicker(true)}>{({year:'近一年',candles:'日K',halfyear:'近半年',weekly:'周K',monthly:'月K'} as Record<string,string>)[period]||'更多'}<ChevronDown size={14}/></button></div><button className="icon-button" aria-label="图表设置" onClick={()=>setChartTools(true)}><SlidersHorizontal size={17}/></button></div>}
      {period === 'today' && intraday(bank, side).gaps.length > 0 && <details className="session-note"><summary><CircleHelp size={14}/><span>交易时段说明</span><ChevronDown size={13}/></summary><p>{intraday(bank, side).gaps.map(g => `${g.from}–${g.to}`).join('、')} 来源无报价，保留断点。</p></details>}
      {mobile && <Modal open={periodPicker} onOpenChange={setPeriodPicker} title="走势周期" description="选择查看范围与图表类型"><div className="period-picker-grid">{[...PERIODS,{id:'halfyear' as Period,label:'近半年'},{id:'weekly' as Period,label:'周 K'},{id:'monthly' as Period,label:'月 K'}].map(p=><button key={p.id} className={cn(period===p.id&&'active')} aria-pressed={period===p.id} onClick={()=>{setPeriod(p.id);setPeriodPicker(false)}}>{p.label}{period===p.id&&<Check size={16}/>}</button>)}</div></Modal>}
      {mobile && <Modal open={chartTools} onOpenChange={setChartTools} title="图表设置" description="查看清晰的走势与价格点位"><SettingRow title="显示均线" description="分时使用 5 点均线，K 线使用 MA5"><Switch label="显示均线" checked={showMA} onChange={setShowMA}/></SettingRow><Button onClick={()=>{setChartTools(false);newAlert()}}><Bell size={16}/>添加价格提醒</Button><p className="chart-touch-help">点击或长按查看点位，左右滑动选择。上下滑动页面；进入全屏后可使用放大、缩小和重置。</p></Modal>}
      <Chart fit={!focusedChart} interaction={interaction} onInteractionChange={setInteraction} viewKey={`${bank.id}:${side}:${period}`} option={option} className="price-chart" label={`${bank.name}${sideLabel(side)}${period === 'candles' ? '日K' : '走势'}，来源为京东公开行情；可悬停查看及缩放历史曲线`} />
      <div className="chart-footnote"><div className="legend-inline"><span><i className="line-key gold-key" />{period==='today'?sideLabel(side):'银行参考金价'}</span>{showMA && <span><i className="line-key dashed-key" />{['candles', 'weekly', 'monthly'].includes(period) ? 'MA5' : '5 点均线'}</span>}{period==='today'?<span><i className="line-key reference-key" />昨收参考</span>:<span>不区分买入与卖出</span>}</div><span>{stale ? '最后报价较旧' : `报价时间 ${quoteTime}`} · GMT+8</span></div>
    </Panel>
  }

  function reminderPanel() {
    const selected = rules.filter(r => r.bankId === bank.id)
    return <Panel className="reminder-panel"><div className="panel-heading"><h2>价格提醒</h2><button className="icon-button gold-text" aria-label="新增价格提醒" onClick={newAlert}><Plus size={18} /></button></div><div className="reminder-intro"><BellRing size={18} /><span>关注价格，安心工作</span></div><div className="mini-rules">{selected.slice(0, 3).map(rule => <button className={cn('mini-rule', !rule.enabled && 'muted-rule')} key={rule.id} onClick={() => editAlert(rule)}><div className="mini-rule-icon">{rule.direction === 'below' ? <ArrowDownLeft size={17} /> : <ArrowUpRight size={17} />}</div><div><span>{sideLabel(rule.side)}{rule.direction === 'below' ? '≤' : '≥'}</span><strong>¥ {money(rule.value)}</strong><small>{stale ? '等待有效行情' : alertDistance(rule)}</small></div><span className={cn('mini-rule-state', rule.triggered && 'gold-text')}>{alertState(rule, market.events, clock)}</span></button>)}{selected.length === 0 && <div className="small-empty">尚未添加该银行的提醒</div>}</div><Button className="full-width" variant="ghost" onClick={() => setPage('alerts')}>管理全部提醒 <span className="count-label">{rules.length}</span></Button><div className="micro-note"><ShieldCheck size={13} />{desktop?'关闭主窗口后仍在后台监控':'网页仅在前台打开时监控'}</div></Panel>
  }

  return <Tooltip.Provider><div className={cn('app-shell', compact && 'compact')}>
    <aside className="sidebar"><a className="brand" href="#" onClick={e => { e.preventDefault(); setPage('overview') }} aria-label="Aurum 首页"><div className="brand-symbol"><span>A</span><i /></div><div><strong>AURUM</strong><span className="brand-caption">积存金工作台</span></div></a>
      <button className="quick-search" aria-label="搜索功能" onClick={() => setShowSearch(true)}><Search size={16} /><span>搜索功能</span><kbd>⌃ K</kbd></button>
      <div className="nav-caption">工作空间</div><nav aria-label="主导航">{NAV.map(({ id, label, icon: Icon }) => <Hint key={id} text={label}><button aria-label={label} className={cn('nav-item', page === id && 'active')} aria-current={page === id ? 'page' : undefined} onClick={() => setPage(id)}><>{id==='alerts'?<ReminderIndicator summary={reminders} size={19}/>:<Icon size={19} strokeWidth={1.7}/>}</><span>{label}</span></button></Hint>)}</nav>
      {desktop && <div className="sidebar-desktop"><div className="nav-caption">随时关注</div>{[{ id: 'floating' as const, label: '桌面悬浮窗', icon: LayoutPanelTop, enabled: floating, toggle: setFloating }, { id: 'taskbar' as const, label: '任务栏显示', icon: PanelBottom, enabled: taskbar, toggle: setTaskbar }].map(({ id, label, icon: Icon, enabled, toggle }) => <div key={id} className="desktop-control"><Hint text={`打开${label}设置`}><button aria-label={`${label}设置`} className={cn('nav-item', enabled && 'desktop-enabled')} onClick={() => setDisplayTarget(id)}><Icon size={19} strokeWidth={1.7} /><span>{label}</span><span className="tiny-state">{enabled ? '开' : '关'}</span></button></Hint><Switch checked={enabled} onChange={toggle} label={`${label}开关`} /></div>)}</div>}
      <div className="sidebar-bottom"><div className="demo-card"><FlaskConical size={17} /><div><strong>真实行情</strong><span title={desktop?"京东公开报价 · 本机 SQLite 存储":"京东公开报价 · 浏览器缓存"}>京东报价 · 本地存储</span></div></div><button aria-label="偏好设置" className={cn('nav-item', page === 'settings' && 'active')} onClick={() => setPage('settings')}><Settings2 size={18} /><span>偏好设置</span></button><div className="sidebar-footer"><span>{desktop?'AURUM DESKTOP':'AURUM WEB'}</span><span>v{VERSION}</span></div></div>
    </aside>

    <div className="workspace"><header className="topbar"><button className="web-mobile-brand" onClick={()=>setPage('overview')} aria-label="Aurum 首页"><img src="./favicon.svg" width="25" height="25" alt=""/><strong>AURUM</strong></button><div className="breadcrumb">工作空间 <span>/</span> <strong>{PAGE_INFO[page].title}</strong></div><div className="topbar-actions"><span className="demo-badge"><Radio size={13} />{desktop ? market.remote ? (market.settings.marketSource as {mode?:string})?.mode==='auto'?'备用行情服务':'自定义行情服务' : '京东公开行情' : '网页实时行情'}</span><Hint text="切换浅色／深色主题"><button className="icon-button" aria-label={theme === 'dark' ? '切换浅色主题' : '切换深色主题'} onClick={() => setTheme(t => t === 'dark' ? 'light' : 'dark')}>{theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}</button></Hint><button className="icon-button notification-button" title={"全部银行 · "+reminders.label} aria-label={"全部银行 · "+reminders.label} onClick={() => setPage('alerts')}><ReminderIndicator summary={reminders}/></button><button className="avatar" aria-label="查看使用说明" onClick={() => setShowHelp(true)}>A</button></div></header>

      <main className="main-content" data-page={page}><div className="page-heading"><div><div className="eyebrow"><span className="eyebrow-line" />YOUR PERSONAL GOLD WORKSPACE</div><h1>{PAGE_INFO[page].title}</h1><p>{PAGE_INFO[page].subtitle}</p></div><div className="page-actions"><span className="date-label"><CalendarDays size={15} /><span className="date-long">{new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', dateStyle: 'full' }).format(clock)}</span><span className="date-short">{new Intl.DateTimeFormat('zh-CN', {timeZone:'Asia/Shanghai',month:'numeric',day:'numeric',weekday:'short'}).format(clock)}</span></span>{page !== 'settings' && <Button variant="primary" onClick={newAlert}><Plus size={16} /><span className="add-alert-label">添加提醒</span><span className="add-alert-short">提醒</span></Button>}</div></div>

      {!desktop && market.errors.gateway && <ServiceStatus error={market.errors.gateway} onRetry={refresh} onSettings={()=>setPage('settings')}/>}

      {bank.error && <div className="info-strip" role="status"><CircleHelp size={16} /><span>{bank.name}采集异常：{bank.error}。保留最后报价，等待后台重试。</span></div>}
      {(market.errors[`${bank.id}:${side}`] || market.errors[`${bank.id}:history`]) && <div className="info-strip"><CircleHelp size={16} /><span>部分图表暂不可用：{market.errors[`${bank.id}:${side}`] ?? market.errors[`${bank.id}:history`]}</span></div>}
      {page === 'overview' && <>
        <div className="market-status"><div><Activity className={cn('market-state-icon', stale && 'is-stale')} size={17} aria-hidden="true" /><strong>{stale ? (market.errors.gateway&&!desktop?'服务暂不可达':bank.timestamp ? '最后报价较旧 · 暂停阈值判断' : '正在连接行情') : '实时行情采集中'}</strong><span className="market-meta"><span className="status-divider" />人民币 / 克<span className="status-divider" />京东金融 · 六家银行</span></div><div><span className="muted-text">{interval} 秒采集 · {quoteTime}</span><button className="icon-button" aria-label="刷新实时报价" onClick={refresh}><RefreshCw size={14} /></button></div></div>
        <div className="bank-grid">{BANKS.map(b => <button key={b.id} data-bank={b.id} className={cn('bank-card', bank.id === b.id && 'selected')} onClick={() => changeBank(b.id)} aria-pressed={bank.id === b.id}><div className="bank-card-heading"><BankMark bank={b} small /><span>{b.name}</span>{bank.id === b.id && <Check className="selected-check" size={17} strokeWidth={2.5} aria-hidden="true" />}</div><div className="bank-card-value">{money(b[side] + offset)}</div><div className="bank-card-footer"><Change value={changeFor(b, side)} /><Sparkline bank={b} side={side} /></div><div className="quote-source-time">{b.timestamp ? `${clock - b.timestamp > 120000 || b.error ? "旧报价 · " : ""}${quoteClock(b.timestamp)}` : "等待报价"}</div></button>)}</div>
        <div className="overview-columns"><div className="overview-main">{chartPanel()}<Panel className="bank-table-panel"><div className="panel-heading"><div className="heading-with-icon"><h2>银行报价速览</h2><span className="muted-text">六家银行 · 买入口径</span></div><button className="text-action" onClick={() => setPage('compare')}>详细对比 <Maximize2 size={13} /></button></div><div className="table-scroll"><table className="quote-table"><thead><tr><th>银行</th><th>买入价</th><th>卖出价</th><th>报价价差 <Hint text="报价价差不包含可能单独收取的手续费；报价时间可能不同步。"><CircleHelp size={12} /></Hint></th><th>今日涨跌</th><th>走势</th></tr></thead><tbody>{BANKS.map(b => <tr key={b.id} onClick={() => { changeBank(b.id); setPage('analysis') }} tabIndex={0} onKeyDown={e => { if (e.key === 'Enter') { changeBank(b.id); setPage('analysis') } }} aria-label={`查看${b.name}走势`}><td><BankMark bank={b} small /><span>{b.name}</span>{b.id === 'cgb' && <span className="favorite-label">关注</span>}</td><td>{money(b.buy + offset)}</td><td>{money(b.sell + offset)}</td><td className="muted-text">{money(b.buy - b.sell)}</td><td><Change value={b.change} /></td><td><Sparkline bank={b} /></td></tr>)}</tbody></table></div></Panel></div>
          <div className="overview-aside"><Panel className="day-panel"><div className="panel-heading"><h2>日内表现</h2><span className="subtle-tag">{bank.short}</span></div><div className="range-head"><span>今日价格区间</span><strong>{money(bank.high - bank.low)} <small>元</small></strong></div><div className="range-track"><span style={{ left: `${(bank.buy - bank.low) / (bank.high - bank.low) * 100}%` }} /><i /></div><div className="range-labels"><span><small>最低</small><b>{money(bank.low)}</b></span><span><small>最高</small><b>{money(bank.high)}</b></span></div><div className="stat-grid"><div><span>今日首笔</span><strong>{money(bank.open)}</strong></div><div><span>昨日收盘</span><strong>{money(bank.previous)}</strong></div><div><span>日内振幅</span><strong>{money((bank.high - bank.low) / bank.previous * 100)}<small>%</small></strong></div><div><span>报价价差</span><strong>{money(bank.buy - bank.sell)}<small>元</small></strong></div></div><div className="panel-note">基于当天买入分时统计；报价时间以来源为准</div></Panel>
          {reminderPanel()}{desktop && <button className="desktop-promo" onClick={() => setDisplayTarget('floating')}><div className="promo-illustration"><PanelBottom size={29} strokeWidth={1.3} /><span>{money(bank[side])}</span></div><h3>让金价留在视线里</h3><p>悬浮窗与任务栏，两种轻盈的关注方式。</p><span className="promo-action">设置显示方式 <Settings2 size={13} /></span></button>}</div></div>
      </>}

      {page === 'analysis' && <><div className="section-toolbar"><BankSelect value={bank.id} onChange={changeBank} /><div className="toolbar-spacer" /><span className="muted-text">Ctrl＋滚轮缩放 · 拖拽平移 · 方向键查看</span><Button hidden={!desktop} variant="ghost" onClick={() => { setFloating(true); notify('已打开独立置顶悬浮窗。') }}><LayoutPanelTop size={16} />打开悬浮窗</Button></div>{chartPanel(true)}<div className="analysis-stats">{[{ name: '当前报价', value: money(bank[side] + offset), note: sideLabel(side) }, { name: '日内最高', value: money(Math.max(...intraday(bank, side).prices.filter((p): p is number => p !== null))), note: sideLabel(side)+'高点' }, { name: '日内最低', value: money(Math.min(...intraday(bank, side).prices.filter((p): p is number => p !== null))), note: sideLabel(side)+'低点' }, { name: '当前状态', value: stale ? '较旧报价' : '更新中', note: `来源 ${quoteTime}` }].map(stat => <Panel key={stat.name}><span>{stat.name}</span><strong>{stat.value}</strong><small>{stat.note}</small></Panel>)}</div><div className="info-strip"><CircleHelp size={16} /><span>分时区分买入与卖出；五日为来源分时参考报价；长期走势为买入口径。周K、月K由可用日K聚合，当前周期未收盘，不提供成交量。</span></div></>}

      {page === 'compare' && <><div className="section-toolbar"><SideToggle side={side} onChange={setSide} /><div className="toolbar-spacer" /><div className="segmented"><button className={cn(!relative && 'active')} onClick={() => setRelative(false)}>绝对价格</button><button className={cn(relative && 'active')} onClick={() => setRelative(true)}>相对涨跌</button></div></div><Panel><div className="panel-heading"><h2>同一视角，看见报价差异</h2><span className="subtle-tag">当天走势 · {sideLabel(side)}</span></div><div className="compare-legend">{BANKS.map(b => <button key={b.id} className={cn('compare-bank', compareIds.includes(b.id) && 'selected')} aria-pressed={compareIds.includes(b.id)} onClick={() => setCompareIds(prev => prev.includes(b.id) ? prev.length > 1 ? prev.filter(id => id !== b.id) : prev : [...prev, b.id])}><BankMark bank={b} small />{b.short}{compareIds.includes(b.id) && <Check size={13} />}</button>)}</div><Chart interaction={interaction} onInteractionChange={setInteraction} viewKey={`${side}:${relative}:${compareIds.join(',')}`} option={comparison} className="compare-chart" label="所选银行的公开报价对比，可切换绝对价格或相对涨跌" /></Panel><Panel className="comparison-table"><div className="panel-heading"><h2>六家银行报价明细</h2><span className="muted-text">报价价差不等于完整交易成本</span></div><div className="table-scroll"><table className="quote-table"><thead><tr><th>银行</th><th>买入价</th><th>卖出价</th><th>报价价差</th><th>手续费</th><th>今日涨跌</th><th>详情</th></tr></thead><tbody>{BANKS.map(b => <tr key={b.id}><td><BankMark bank={b} small />{b.name}</td><td>{money(b.buy)}</td><td>{money(b.sell)}</td><td>{money(b.buy - b.sell)}</td><td className="muted-text">未配置</td><td><Change value={b.change} /></td><td><button className="text-action" onClick={() => { changeBank(b.id); setPage('analysis') }}>查看走势</button></td></tr>)}</tbody></table></div><div className="panel-note">公开报价可能存在更新延迟。未配置手续费时，不提供“综合成本最低”的排序结论。</div></Panel></>}

      {page === 'calendar' && <CalendarPage bank={bank} side={side} onBankChange={changeBank} onSideChange={setSide} onAnalyze={() => { setPage('analysis'); setPeriod('month') }} />}
      {page === 'history' && <HistoryPage bank={bank} side={side} onBankChange={changeBank} onSideChange={setSide} notify={notify} />}

      {page === 'alerts' && <Alerts onQuote={(id,side)=>{changeBank(id);setSide(side==='sell'?'sell':'buy');setPeriod('today');setPage('overview')}} rules={rules} onChange={setRules} onEdit={editAlert} onAdd={newAlert} now={clock} />}

      {page === 'settings' && <div className="settings-grid"><Panel><div className="panel-heading"><h2>外观与显示</h2><Sparkles size={17} /></div><SettingRow title="显示主题" description="主界面、图表与悬浮窗使用同一主题"><div className="segmented"><button className={cn(theme === 'light' && 'active')} onClick={() => setTheme('light')}><Sun size={14} />浅色</button><button className={cn(theme === 'dark' && 'active')} onClick={() => setTheme('dark')}><Moon size={14} />深色</button></div></SettingRow><SettingRow title="紧凑布局" description="缩短控件间距，展示更多行情信息"><Switch checked={compact} onChange={setCompact} label="紧凑布局" /></SettingRow><SettingRow title="红涨绿跌" description="关闭后使用绿涨红跌"><Switch checked={redUp} onChange={setRedUp} label="红涨绿跌" /></SettingRow>{!mobile && <SettingRow title="图表操作配置" description="标准保留页面滚动；纯鼠标点击图表后滚轮缩放"><Select label="默认图表操作配置" value={interaction} onChange={v=>setInteraction(v as 'standard'|'mouse')} options={[{value:'standard',label:'鼠标＋键盘'},{value:'mouse',label:'纯鼠标'}]}/></SettingRow>}<SettingRow title="默认关注银行" description="同步到行情页、独立悬浮窗与任务栏"><BankSelect value={bank.id} onChange={changeBank} /></SettingRow></Panel>{desktop && <Panel><div className="panel-heading"><h2>桌面显示</h2><Monitor size={17} /></div><SettingRow title="桌面悬浮窗" description="金价速览，极简、简洁、双价、走势和胶囊五种模式"><div className="surface-controls"><Button aria-label="悬浮窗设置" className="surface-settings" onClick={() => setDisplayTarget('floating')}><Settings2 size={16} />设置</Button><Switch checked={floating} onChange={setFloating} label="桌面悬浮窗开关" /></div></SettingRow><SettingRow title="任务栏显示" description="透明背景，独立调整位置和宽度"><div className="surface-controls"><Button aria-label="任务栏设置" className="surface-settings" onClick={() => setDisplayTarget('taskbar')}><Settings2 size={16} />设置</Button><Switch checked={taskbar} onChange={setTaskbar} label="任务栏显示开关" /></div></SettingRow><WindowBehaviorSetting/></Panel>}{!desktop && <WebConnection/>}<Panel><div className="panel-heading"><h2>采集与提醒</h2><FlaskConical size={17} /></div>{desktop&&<MarketSource/>}<SettingRow title="行情采集间隔" description={desktop?"关注及提醒银行按此采集，其他银行至少 5 秒；失败自动退避":"前台合并请求六家报价；服务缓存 2 秒，后台暂停采集"}><Select label="行情采集间隔" value={interval} onChange={setIntervalValue} options={[1,2,5,10,30].map(n => ({value:String(n),label:n + ' 秒'}))} /></SettingRow><SettingRow title="静默模式" description={desktop?"暂停桌面提醒及额外提示音，仍保存触发记录":"暂停浏览器通知及额外提示音，仍保存触发记录"}><Switch checked={silent} onChange={setSilent} label="静默模式" /></SettingRow><SettingRow title="夜间免打扰" description="本地时间 22:00 至次日 08:00 仅保留提醒记录"><Switch checked={quietNight} onChange={setQuietNight} label="夜间免打扰" /></SettingRow><SettingRow title={desktop?"桌面提醒":"浏览器通知"} description={desktop?"Aurum 风格桌面弹窗，便携版与安装版均支持":"需浏览器授权与支持；页面关闭后停止监控"}><Switch checked={notifyDesktop} onChange={setNotifyDesktop} label={desktop?"桌面提醒":"浏览器通知"} /></SettingRow><SettingRow title="额外提示音" description="仍受每条规则的声音选项及静默模式控制"><Switch checked={notifySound} onChange={setNotifySound} label="额外提示音" /></SettingRow><NotificationTest sound={notifySound}/></Panel><Panel className="about-panel"><div className="about-brand"><div className="brand-symbol"><span>A</span><i /></div><div><h2>Aurum</h2><span>积存金工作台 · {desktop?'Desktop':'Web'} {VERSION}</span></div></div><p>{desktop?'六家银行公开行情、本地 SQLite、独立悬浮窗与后台提醒。':'六家银行行情、浏览器历史缓存与前台提醒。无需登录银行账户。'}</p><div className="about-features"><span><Check size={14} />京东公开行情</span><span><Check size={14} />行情和偏好保存在本机</span><span><Check size={14} />不连接金融账户</span></div><Button variant="ghost" onClick={() => setShowHelp(true)}><CircleHelp size={16} />使用说明</Button>{desktop && <><Desk bank={bank.id} side={side}/><div id="update-settings-slot"/></>}</Panel></div>}

      <footer className="workspace-footer"><div><Activity className={cn('market-state-icon', stale && 'is-stale')} size={17} aria-hidden="true" />{stale ? '最后报价较旧' : '京东公开行情'}<span className="status-divider" />{bank.name}<span className="status-divider" />{sideLabel(side)}</div><div><span>{desktop?'本地行情工具':'网页行情工作台'}</span><span className="status-divider" /><button onClick={() => setShowHelp(true)}><CircleHelp size={13} />使用说明</button></div></footer>
      </main>
    </div>


    {!desktop&&<nav className="mobile-navigation" aria-label="手机导航">{NAV.filter(n=>['overview','analysis','compare','alerts'].includes(n.id)).map(({id,label,icon:Icon})=><button key={id} className={cn(page===id&&'active')} onClick={()=>setPage(id)}><>{id==='alerts'?<ReminderIndicator summary={reminders} size={20}/>:<Icon size={20}/>}</><span>{label.replace('行情总览','行情').replace('走势分析','走势').replace('银行对比','对比').replace('提醒中心','提醒')}</span></button>)}<button onClick={()=>setShowMore(true)}><Settings2 size={20}/><span>更多</span></button></nav>}
    <Modal open={showMore} onOpenChange={setShowMore} title="更多功能" description="查询、记录与偏好"><div className="command-results">{[...NAV.filter(n=>['calendar','history'].includes(n.id)),{id:'settings' as const,label:'偏好设置',icon:Settings2}].map(({id,label,icon:Icon})=><button key={id} onClick={()=>{setPage(id);setShowMore(false)}}><Icon size={19}/>{label}</button>)}</div></Modal>
    {toast && <Toast notice={toast} onClose={()=>setToast(null)}/>}

    {desktop ? <><Updates visible={page==='settings'}/><WindowBehavior/></> : <WebUpdate/>}
    <AlertModal open={showAlert} onOpenChange={setShowAlert} editing={editingRule} defaultBank={bank.id} defaultSide={side} onSave={rule => { setRules(prev => prev.some(r => r.id === rule.id) ? prev.map(r => r.id === rule.id ? rule : r) : [...prev, rule]); setShowAlert(false); notify('提醒规则已提交后台保存。') }} />
    <Modal open={showDisplay} onOpenChange={open => { if (!open) setDisplayTarget(null) }} title={displayTarget === 'floating' ? '悬浮窗设置' : '任务栏设置'} description={displayTarget === 'floating' ? '金价速览 · 修改即时生效，按内容自动收起空白' : '独立任务栏报价 · 背景透明，位置可调'}>
      {displayTarget === 'floating' ? <div className="surface-settings"><div className="surface-preview"><FloatingCard onSettings={() => document.querySelector<HTMLButtonElement>(".modal .surface-shared [role=combobox]")?.focus()} onExpand={() => { setDisplayTarget(null); setPage('analysis') }} /></div><SettingRow title="显示金价速览" description="独立置顶，拖动标题可移动位置"><Switch checked={floating} onChange={setFloating} label="显示金价速览" /></SettingRow><SettingRow title="显示模式" description="极简仅显示买入价；右键可切换模式与设置"><FloatModes mode={floatMode} onChange={setFloatMode} /></SettingRow>{floatMode === 'capsule' && <CapsuleSettings />}<SettingRow title="背景不透明度" description="只调整背景，保持文字清晰"><div className="range-control"><input type="range" min="70" max="100" value={opacity} aria-label="金价速览背景不透明度" onChange={e => setOpacity(Number(e.target.value))} /><span>{opacity}%</span></div></SettingRow><div className="surface-shared"><label className="field-label">关注银行</label><BankSelect value={bank.id} onChange={changeBank} /><label className="field-label">报价方向</label><SideToggle side={side} onChange={setSide} /><p>银行和报价方向同步到主界面与任务栏。</p></div></div> : <div className="surface-settings"><div className={cn('taskbar-design-preview',taskbarLayout==='compact'&&'stacked')}><span className="taskbar-bank-badge"><b>{bank.short}</b><small>{side==='buy'?'买入':'卖出'}</small></span><div className="taskbar-values"><Change value={changeFor(bank,side)} icon/><strong>{money(bank[side])}</strong></div>{(bankReminders.monitoring||bankReminders.unread>0)&&<ReminderIndicator summary={bankReminders} size={21}/>} </div><SettingRow title="任务栏显示" description="仅控制 Windows 任务栏中的金价"><Switch checked={taskbar} onChange={setTaskbar} label="开启任务栏报价" /></SettingRow><div className="taskbar-diagnostic" role="status">{taskStatus}</div><SettingRow title="显示内容" description="紧凑为银行标识、上下两行涨跌与价格；完整为单行"><div className="segmented"><button className={cn(taskbarLayout === 'compact' && 'active')} onClick={() => setTaskbarLayout('compact')}>紧凑</button><button className={cn(taskbarLayout === 'standard' && 'active')} onClick={() => setTaskbarLayout('standard')}>完整</button></div></SettingRow><SettingRow title="任务栏背景配色" description="独立于主程序主题，自动匹配 Windows 任务栏"><Select className="taskbar-theme-select" label="任务栏背景配色" value={taskbarTheme} onChange={setTaskbarTheme} options={[{value:'auto',label:'跟随系统'},{value:'dark',label:'深色背景'},{value:'light',label:'浅色背景'}]} /></SettingRow><SettingRow title="停靠位置" description="靠近右侧控件，或放在任务按钮左端"><div className="segmented"><button className={cn(taskbarAlign === 'right' && 'active')} onClick={() => setTaskbarAlign('right')}>靠右</button><button className={cn(taskbarAlign === 'left' && 'active')} onClick={() => setTaskbarAlign('left')}>靠左</button></div></SettingRow><SettingRow title="边距" description="0 为贴近可用区域边界，不遮挡系统控件"><div className="range-control"><input type="range" min="0" max="120" step="2" value={taskbarInset} aria-label="任务栏报价边距" onChange={e => setTaskbarInset(Number(e.target.value))} /><span>{taskbarInset} px</span></div></SettingRow>{taskbarLayout==='compact'?<SettingRow title="自动宽度" description="按数字位数和铃铛状态收拢，靠右时自动向右移动"><span className="subtle-tag">自动</span></SettingRow>:<SettingRow title="显示宽度" description="完整单行样式的占用宽度"><div className="range-control"><input type="range" min="224" max="280" step="4" value={taskbarWidth} aria-label="任务栏报价宽度" onChange={e=>setTaskbarWidth(Number(e.target.value))}/><span>{taskbarWidth} px</span></div></SettingRow>}<div className="surface-shared"><label className="field-label">关注银行</label><BankSelect value={bank.id} onChange={changeBank} /><label className="field-label">报价方向</label><SideToggle side={side} onChange={setSide} /><p>银行和报价方向同步到主界面与悬浮窗。</p></div></div>}
      <div className="modal-footer"><Button variant="primary" onClick={() => setDisplayTarget(null)}><Check size={15} />完成</Button></div>
    </Modal>
    <Modal open={showHelp} onOpenChange={setShowHelp} title="欢迎体验 Aurum" description="积存金桌面行情工作台"><div className="help-content"><div className="info-strip"><FlaskConical size={18} /><span>数据来自京东公开行情；以界面显示的来源时间为准。</span></div><ul><li>点击银行卡片切换主行情，选择买入价或卖出价。</li><li>图表支持吸附与单击固定；Ctrl＋滚轮缩放，拖拽平移，左右键逐点查看，R重置，Esc取消固定。</li><li>涨跌日历可切换月份、选中日期查看买入报价统计。</li><li>历史价格支持筛选、排序、分页和 CSV 导出。</li><li>提醒支持新增、编辑、启停和删除，后台自动监控。</li><li>桌面悬浮窗独立置顶；Windows 10 主任务栏支持原生嵌入。</li><li>使用 Ctrl + K 搜索页面，偏好、提醒与历史数据保存在本机 SQLite。</li></ul></div></Modal>
    <Modal open={showSearch} onOpenChange={setShowSearch} title="快速前往" description="搜索功能或银行 · Ctrl + K"><div className="command-input"><Search size={18} /><input autoFocus aria-label="搜索页面或银行" value={query} onChange={e => setQuery(e.target.value)} placeholder="输入银行或功能名称…" /></div><div className="command-results">{NAV.filter(n => n.label.includes(query)).map(({ id, label, icon: Icon }) => <button key={id} onClick={() => { setPage(id); setShowSearch(false); setQuery('') }}><Icon size={17} /><span>{label}</span><kbd>页面</kbd></button>)}{BANKS.filter(b => b.name.includes(query)).map(b => <button key={b.id} onClick={() => { changeBank(b.id); setPage('analysis'); setShowSearch(false); setQuery('') }}><BankMark bank={b} small /><span>{b.name}积存金</span><kbd>行情</kbd></button>)}{!NAV.some(n => n.label.includes(query)) && !BANKS.some(b => b.name.includes(query)) && <div className="small-empty">未找到匹配项</div>}</div></Modal>
  </div></Tooltip.Provider>
}

function historyReplace(page: Page) { if (location.hash.slice(1)!==page) window.history.replaceState(null,'',`#${page}`) }

function SettingRow({ title, description, children }: { title: string; description: string; children: ReactNode }) {
  return <div className="setting-row"><div><strong>{title}</strong><p>{description}</p></div>{children}</div>
}

function AlertModal({ open, onOpenChange, editing, defaultBank, defaultSide, onSave }: { open: boolean; onOpenChange: (open: boolean) => void; editing: AlertRule | null; defaultBank: BankId; defaultSide: PriceSide; onSave: (rule: AlertRule) => void }) {
  const [bankId, setBankId] = useState<BankId>(defaultBank)
  const [side, setSide] = useState<PriceSide>(defaultSide)
  const [direction, setDirection] = useState<'below' | 'above'>('below')
  const [value, setValue] = useState('')
  const [error, setError] = useState('')
  const [immediate, setImmediate] = useState(true), [oneShot, setOneShot] = useState(true)
  const [channelDesktop, setChannelDesktop] = useState(true), [channelSound, setChannelSound] = useState(true)
  useEffect(() => { if (open) { setBankId(editing?.bankId ?? defaultBank); setSide(editing?.side ?? defaultSide); setDirection(editing?.direction ?? 'below'); setValue(editing ? money(editing.value) : Number.isFinite(BANKS.find(b => b.id === defaultBank)?.[defaultSide]) ? money(BANKS.find(b => b.id === defaultBank)![defaultSide]) : ''); setError(''); setImmediate(editing?.immediate ?? true); setOneShot(editing ? editing.oneShot ?? false : true); setChannelDesktop(editing?.desktop ?? true); setChannelSound(editing?.sound ?? true) } }, [open, editing, defaultBank, defaultSide])
  return <Modal open={open} onOpenChange={onOpenChange} title={editing ? '编辑价格提醒' : '添加价格提醒'} description={desktop?"在价格达到关注区间时提醒你 · 后台规则":"在价格达到关注区间时提醒你 · 仅网页前台运行"}><form onSubmit={e => { e.preventDefault(); const number = Number(value); if (!Number.isFinite(number) || number <= 0 || number > 100000) { setError('请输入 0.01–100000 之间的有效价格。'); return }; onSave({ id: editing?.id ?? `local-${Date.now()}`, bankId, side, direction, value: +number.toFixed(2), enabled: editing?.enabled ?? true, triggered: editing?.triggered && editing.bankId===bankId && editing.side===side && editing.direction===direction && editing.value===+number.toFixed(2), immediate, oneShot, desktop: channelDesktop, sound: channelSound }) }}><label className="field-label">银行</label><BankSelect value={bankId} onChange={id => setBankId(id as BankId)} /><label className="field-label">报价方向</label><SideToggle side={side} onChange={setSide} /><label className="field-label">提醒条件</label><div className="segmented full-width"><button type="button" className={cn(direction === 'below' && 'active')} onClick={() => setDirection('below')}><ArrowDownLeft size={15} />低于或等于</button><button type="button" className={cn(direction === 'above' && 'active')} onClick={() => setDirection('above')}><ArrowUpRight size={15} />高于或等于</button></div><label className="field-label" htmlFor="alert-price">目标价格</label><div className="price-input"><span>¥</span><input id="alert-price" type="number" min="0.01" max="100000" step="0.01" value={value} onChange={e => setValue(e.target.value)} required /><span>元/克</span></div>{error && <p className="error-text" role="alert">{error}</p>}<div className="alert-current">当前{sideLabel(side)} <strong>{money(BANKS.find(b => b.id === bankId)?.[side] ?? NaN)}</strong>{Number(value) > 0 && (direction === 'below' ? BANKS.find(b => b.id === bankId)![side] <= Number(value) : BANKS.find(b => b.id === bankId)![side] >= Number(value)) && <span>已满足目标条件</span>}</div><SettingRow title="已满足时立即提醒" description="关闭后只在后续离开并重新穿越阈值时提醒；过期行情等待更新"><Switch checked={immediate} onChange={setImmediate} label="已满足时立即提醒" /></SettingRow><SettingRow title="仅提醒一次" description="触发后自动完成；关闭则离开区间后重新监控，冷却 60 秒"><Switch checked={oneShot} onChange={setOneShot} label="仅提醒一次" /></SettingRow><label className="field-label">通知渠道</label><div className="alert-channels"><label><input type="checkbox" checked={channelDesktop} onChange={e => setChannelDesktop(e.target.checked)} />{desktop?'桌面提醒':'浏览器通知'}</label><label><input type="checkbox" checked={channelSound} onChange={e => setChannelSound(e.target.checked)} />额外提示音</label></div><p className="micro-note">渠道同时受全局通知设置控制。声音默认关闭，可在偏好设置中开启。</p><div className="modal-footer"><Button type="button" onClick={() => onOpenChange(false)}>取消</Button><Button type="submit" variant="primary"><Bell size={15} />保存提醒</Button></div></form></Modal>
}

function CalendarPage({ bank, side, onBankChange, onSideChange, onAnalyze }: { bank: Bank; side: PriceSide; onBankChange: (id: string) => void; onSideChange: (side: PriceSide) => void; onAnalyze: () => void }) {
  const [month, setMonth] = useState(shanghaiDate().slice(0, 7))
  const [selected, setSelected] = useState(shanghaiDate())
  const rows = useMemo(() => history(bank, side), [bank, side])
  const monthRows = rows.filter(r => r.date.startsWith(month))
  const selectedRow = rows.find(r => r.date === selected)
  const [year, monthNum] = month.split('-').map(Number)
  const firstDay = (new Date(Date.UTC(year, monthNum - 1, 1)).getUTCDay() + 6) % 7
  const days = new Date(Date.UTC(year, monthNum, 0)).getUTCDate()
  const tradingRows = monthRows.filter(r => !r.weekend)
  const upDays = tradingRows.filter(r => r.change > 0).length
  const downDays = tradingRows.filter(r => r.change < 0).length
  const moveMonth = (delta: number) => { const date = new Date(Date.UTC(year, monthNum - 1 + delta, 1)); const next = date.toISOString().slice(0, 7); setMonth(next); setSelected(`${next}-01`) }
  return <><div className="section-toolbar"><BankSelect value={bank.id} onChange={onBankChange} /><SideToggle side={side} onChange={onSideChange} /><div className="toolbar-spacer" /><span className="subtle-tag">京东月历</span></div><div className="calendar-layout"><Panel className="calendar-panel"><div className="panel-heading"><div className="month-picker"><button className="icon-button" aria-label="上个月" onClick={() => moveMonth(-1)} disabled={month <= '2020-01'}><ChevronLeft size={18} /></button><h2>{year} 年 {monthNum} 月</h2><button className="icon-button" aria-label="下个月" onClick={() => moveMonth(1)} disabled={month >= shanghaiDate().slice(0, 7)}><ChevronRight size={18} /></button></div><Button variant="ghost" onClick={() => { setMonth(shanghaiDate().slice(0, 7)); setSelected(shanghaiDate()) }}>回到今日</Button></div><div className="calendar-weekdays">{['周一', '周二', '周三', '周四', '周五', '周六', '周日'].map(day => <span key={day}>{day}</span>)}</div><div className="calendar-grid">{Array.from({ length: firstDay }, (_, i) => <div className="calendar-empty" key={`blank-${i}`} />)}{Array.from({ length: days }, (_, i) => { const date = `${month}-${String(i + 1).padStart(2, '0')}`; const row = monthRows.find(r => r.date === date); const future = date > shanghaiDate(); return <button key={date} className={cn('calendar-day', row?.weekend && 'weekend', selected === date && 'selected', row && !row.weekend && row.change !== 0 && (row.change > 0 ? 'positive-day' : 'negative-day'))} onClick={() => setSelected(date)} aria-pressed={selected === date} aria-label={`${date} ${future ? '暂无来源数据' : row?.weekend ? '无数据' : `京东涨跌${row?.change}%`}`}><span className="calendar-date">{i + 1}{date === shanghaiDate() && <small>暂值</small>}</span>{future || !row ? <span className="calendar-no-data">—</span> : row.weekend ? <span className="calendar-no-data">休市</span> : <><strong className={row.change >= 0 ? 'up' : 'down'}>{signed(row.change)}%</strong><span className="calendar-price">{money(row.close)}</span></>}</button> })}</div><div className="calendar-key"><span><i className="positive-square" />上涨</span><span><i className="negative-square" />下跌</span><span><i className="neutral-square" />休市 / 无数据</span><span>按来源自然日期归档</span></div></Panel><div className="calendar-aside"><Panel><div className="panel-heading"><h2>月度概览</h2><span className="subtle-tag">京东</span></div><div className="month-balance"><div><strong className="up">{upDays}<small>天</small></strong><span>上涨</span></div><div><strong className="down">{downDays}<small>天</small></strong><span>下跌</span></div></div><div className="month-distribution"><i style={{ width: `${tradingRows.length ? upDays / tradingRows.length * 100 : 0}%` }} /><span /></div><div className="calendar-stats"><div><span>已记录日期</span><strong>{tradingRows.length} 天</strong></div><div><span>月内最高</span><strong>{tradingRows.length ? money(Math.max(...tradingRows.map(r => r.high))) : '—'}</strong></div><div><span>月内最低</span><strong>{tradingRows.length ? money(Math.min(...tradingRows.map(r => r.low))) : '—'}</strong></div></div></Panel><Panel><div className="panel-heading"><h2>日期详情</h2><CalendarDays size={16} /></div><div className="selected-date">{selected.replaceAll('-', ' / ')}</div>{selectedRow && !selectedRow.weekend ? <><div className="selected-date-value">{money(selectedRow.close)}<Change value={selectedRow.change} /></div><div className="calendar-stats"><div><span>开盘</span><strong>{money(selectedRow.open)}</strong></div><div><span>最高</span><strong>{money(selectedRow.high)}</strong></div><div><span>最低</span><strong>{money(selectedRow.low)}</strong></div></div><Button variant="ghost" className="full-width" onClick={onAnalyze}>打开该银行走势分析</Button></> : <div className="small-empty">{selectedRow?.weekend ? '该日期暂无报价' : '该日期暂无来源数据'}</div>}</Panel></div></div></>
}

function HistoryPage({ bank, side, onBankChange, onSideChange, notify }: { bank: Bank; side: PriceSide; onBankChange: (id: string) => void; onSideChange: (side: PriceSide) => void; notify: (message: string) => void }) {
  const [start, setStart] = useState(shanghaiDate(Date.now() - 30 * 86400000))
  const [end, setEnd] = useState(shanghaiDate())
  const [descending, setDescending] = useState(true)
  const [page, setPage] = useState(1)
  const rows = useMemo(() => history(bank, side).filter(r => !r.weekend && r.date >= start && r.date <= end).sort((a, b) => descending ? b.date.localeCompare(a.date) : a.date.localeCompare(b.date)), [bank, side, start, end, descending])
  useEffect(() => setPage(1), [bank, side, start, end, descending])
  const totalPages = Math.max(1, Math.ceil(rows.length / 12))
  const safePage = Math.min(page, totalPages)
  const exportRows = () => { if (!rows.length) { notify('当前筛选下没有可导出的来源数据。'); return }; csvDownload(`Aurum-${bank.short}-来源历史价格.csv`, [['来源：京东公开日K，买入报价；元/克；Asia/Shanghai'], ['日期', '银行', '方向', '开盘', '收盘', '最高', '最低', '涨跌幅(%)'], ...rows.map(r => [r.date, bank.name, sideLabel(side), r.open, r.close, r.high, r.low, r.change])]); notify(`已导出 ${rows.length} 条行情记录。`) }
  return <><div className="section-toolbar history-toolbar"><BankSelect value={bank.id} onChange={onBankChange} /><SideToggle side={side} onChange={onSideChange} /><div className="toolbar-spacer" /><Button onClick={exportRows}><Download size={16} />导出 CSV</Button></div><Panel><div className="history-filters"><DateRangePicker start={start} end={end} min={history(bank,side)[0]?.date??'2020-01-01'} onChange={(from,to)=>{setStart(from);setEnd(to)}}/><div className="toolbar-spacer" /><span className="muted-text">{start > end ? '开始日期晚于结束日期，请调整' : `共 ${rows.length} 条行情记录`}</span></div><div className="table-scroll"><table className="quote-table history-table"><thead><tr><th><button className="sort-button" onClick={() => setDescending(d => !d)}>日期 {descending ? <ChevronDown size={14} /> : <ChevronUpIcon />}</button></th><th>开盘价</th><th>收盘价</th><th>最高价</th><th>最低价</th><th>日涨跌幅</th><th>数据状态</th></tr></thead><tbody>{rows.slice((safePage - 1) * 12, safePage * 12).map(r => <tr key={r.date}><td>{r.date}</td><td>{money(r.open)}</td><td className="strong-cell">{money(r.close)}</td><td>{money(r.high)}</td><td>{money(r.low)}</td><td><Change value={r.change} /></td><td><span className="subtle-tag">{r.date === shanghaiDate() ? '今日 · 暂值' : '来源数据'}</span></td></tr>)}</tbody></table>{rows.length === 0 && <div className="empty-state"><Search size={28} /><h3>没有符合条件的记录</h3><p>调整日期范围后查看来源历史。</p><Button onClick={() => { setStart(shanghaiDate(Date.now() - 30 * 86400000)); setEnd(shanghaiDate()) }}>重置日期</Button></div>}</div><div className="pagination"><span>第 {rows.length ? (safePage - 1) * 12 + 1 : 0}–{Math.min(safePage * 12, rows.length)} 条，共 {rows.length} 条</span><div><Button variant="ghost" disabled={safePage <= 1} onClick={() => setPage(p => p - 1)} aria-label="上一页"><ChevronLeft size={16} /></Button><span>{safePage} / {totalPages}</span><Button variant="ghost" disabled={safePage >= totalPages} onClick={() => setPage(p => p + 1)} aria-label="下一页"><ChevronRight size={16} /></Button></div></div></Panel><div className="info-strip"><History size={16} /><span>历史按京东日 K 买入口径入库；卖出日 K 暂无可靠来源。缺失日期保留为空，今日记录可能尚未收盘。</span></div></>
}

function ChevronUpIcon() { return <ChevronDown size={14} style={{ transform: 'rotate(180deg)' }} /> }
