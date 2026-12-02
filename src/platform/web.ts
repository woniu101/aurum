import type { AlertRule, BankId, HistoryRow } from '../data'
import type { MarketSnapshot, Quote, AlertEvent } from '../market'
import { load, save } from './storage'
import { checkRule, reconcileMemory, validateRules } from './webRules'
import type { RuleMemory } from './webRules'
import { requestServices } from './transport'
import { serviceBases,serviceOrigin } from './serviceEndpoints'

const banks = ['cgb','czb','cib','cmbc','cncb','icbc']
type Update = (patch: Partial<MarketSnapshot>) => void
export class WebRuntime {
  private memory: RuleMemory = {}
  private timer = 0
  private polling = false
  private again = false
  private baseline = false
  private lastCharts = new Map<string, number>()
  private pendingCharts = new Set<string>()
  private revision = 0
  private lastCache = 0
  private activeEndpoint = ''
  private queue: Promise<unknown> = Promise.resolve()
  constructor(private current: () => MarketSnapshot, private update: Update) {}
  async start() {
    try {
      const [preferences, cache, memory] = await Promise.all([load<Pick<MarketSnapshot,'settings'|'rules'|'events'>>('preferences'), load<Partial<MarketSnapshot>>('market'), load<RuleMemory>('rule-memory')])
      if (cache) this.update(cache)
      if (preferences) { validateRules(preferences.rules); this.update(preferences) }
      this.memory = memory ?? {}
    } catch { this.update({ errors: { ...this.current().errors, storage: '浏览器存储不可用，设置仅保留在当前页面' } }) }
    document.addEventListener('visibilitychange', () => {
      clearTimeout(this.timer)
      if (!document.hidden) { this.baseline = true; void this.refresh() }
    })
    window.addEventListener('online',()=>{this.baseline=true;void this.refresh()})
    void this.refresh()
  }
  private async persist() {
    const { settings, rules, events } = this.current()
    await save('preferences', { settings, rules, events })
    await save('rule-memory', this.memory)
  }
  async set(key: string, value: unknown) {
    this.queue = this.queue.catch(() => {}).then(async () => {
      if (key === 'alerts') {
        const next = value as AlertRule[]; validateRules(next)
        reconcileMemory(this.memory, this.current().rules, next)
        this.update({ rules: next })
        this.evaluate(this.current().quotes)
      } else {
        if (key === 'apiUrl') { serviceOrigin(String(value)); this.lastCharts.clear(); this.revision++;this.activeEndpoint='' }
        this.update({ settings: { ...this.current().settings, [key]: value } })
      }
      try { await this.persist() } catch { throw Error('浏览器未能保存设置，请检查存储权限') }
      if (['apiUrl','bank','side','interval'].includes(key)) void this.refresh()
    })
    return this.queue
  }
  private bases() {
    return serviceBases(String(import.meta.env.VITE_MARKET_API_URL??''),String(import.meta.env.VITE_MARKET_API_FALLBACKS??'').split(',').filter(Boolean),this.current().settings.apiUrl as string|undefined,this.activeEndpoint)
  }
  private async request<T>(path: string): Promise<T> {
    const revision=this.revision
    const result=await requestServices<T>(this.bases(),path,{timeoutMs:path.includes('/history')?25000:12000})
    if(revision===this.revision)this.activeEndpoint=result.endpoint
    return result.value
  }
  async diagnose() {
    const start=Date.now()
    const health=await requestServices<{ok:boolean}>(this.bases(),'/health',{timeoutMs:8000})
    if(!health.value.ok)throw Error('服务已响应，但健康检查未通过。')
    const quotes=await requestServices<{quotes:Record<string,Quote>}>([health.endpoint],'/api/quotes',{timeoutMs:12000})
    const count=Object.keys(quotes.value.quotes??{}).length
    if(!count)throw Error('服务可以连接，但报价暂不可用。')
    return `检测通过：${count} 家银行报价可用，耗时 ${(Date.now()-start)/1000} 秒。`
  }
  private evaluate(quotes: Record<string, Quote>) {
    const now = Date.now(), snapshot = this.current(), additions: AlertEvent[] = [], completed = new Set<string>()
    for (const rule of snapshot.rules) {
      const q = quotes[rule.bankId]
      if (!q || !checkRule(rule, q, this.memory, now, this.baseline)) continue
      const name = { cgb:'广发银行',czb:'浙商银行',cib:'兴业银行',cmbc:'民生银行',cncb:'中信银行',icbc:'工商银行' }[rule.bankId]
      const message = `${name}${rule.side === 'buy' ? '买入' : '赎回'}价 ¥${q[rule.side].toFixed(2)}，${rule.direction === 'below' ? '≤' : '≥'} ¥${rule.value.toFixed(2)}`
      const event: AlertEvent = { id: `${rule.id}:${q.timestamp}:${now}`, ruleId: rule.id, bankId: rule.bankId, side: rule.side, time: now, sourceTime: q.timestamp, price: q[rule.side], target: rule.value, message, read: false, delivery: '网页前台记录' }
      if (!snapshot.settings.silent) {
        if (rule.desktop !== false && snapshot.settings.notifyDesktop !== false && 'Notification' in window && Notification.permission === 'granted') {
          try { const notification = new Notification('Aurum 金价提醒', { body: message, tag: event.id }); notification.onclick = () => { window.focus(); notification.close() }; event.delivery = '浏览器通知已提交' } catch { event.delivery = '网页前台记录（当前浏览器不支持直接通知）' }
        }
        if (rule.sound !== false && snapshot.settings.notifySound === true) this.sound()
      }
      additions.push(event)
      if (rule.oneShot) completed.add(rule.id)
    }
    if (additions.length) {
      this.update({ events: [...snapshot.events, ...additions].slice(-200), rules: snapshot.rules.map(r => completed.has(r.id) ? { ...r, enabled: false, triggered: true } : r) })
      void this.persist().catch(() => {})
    }
    this.baseline = false
  }
  private sound() {
    try {
      const context = new AudioContext(), oscillator = context.createOscillator(), gain = context.createGain()
      oscillator.connect(gain); gain.connect(context.destination); gain.gain.value = .08; oscillator.frequency.value = 880
      oscillator.start(); oscillator.stop(context.currentTime + .18); oscillator.onended = () => void context.close()
    } catch { /* Browser autoplay policy may require a prior user gesture. */ }
  }
  async test(sound: boolean) {
    if (!('Notification' in window)) throw Error('当前浏览器不支持系统通知；页面内提醒仍可使用')
    const permission = await Notification.requestPermission()
    if (permission !== 'granted') throw Error('浏览器未授权系统通知，价格触发仍会保存在页面内')
    if (sound) this.sound()
    try { new Notification('Aurum 测试通知', { body: '这是一条测试通知，不代表价格触发。' }) } catch { throw Error('此浏览器需要 Service Worker 通知；当前仍支持页面内提醒') }
  }
  async acknowledge(id?: string) { this.update({ events: this.current().events.map(e => !id || e.id === id ? { ...e, read: true } : e) }); await this.persist() }
  async refresh() {
    clearTimeout(this.timer)
    if (document.hidden) return
    if (this.polling) { this.again = true; return }
    this.polling = true
    const revision = this.revision
    try {
      const result = await this.request<{ quotes: Record<string, Quote>; errors: Record<string,string> }>('/api/quotes')
      if (revision !== this.revision) return
      if (!result || !result.quotes || typeof result.quotes !== 'object') throw Error('行情服务响应格式无效')
      const valid: Record<string,Quote> = {}, issues: Record<string,string> = {}
      for (const bank of banks) {
        const q = result.quotes[bank]
        if (q && q.bankId === bank && [q.buy,q.sell,q.previous,q.sellPrevious].every(n => Number.isFinite(n) && n > 0 && n <= 1000000) && Number.isFinite(q.timestamp) && q.timestamp > 0 && q.timestamp <= Date.now()+30000) valid[bank] = q
        else issues[bank] = typeof result.errors?.[bank] === 'string' ? result.errors[bank] : '该银行未返回有效报价'
      }
      if (!Object.keys(valid).length) throw Error('行情服务未返回有效银行报价')
      const quotes = { ...this.current().quotes, ...valid }, errors = { ...this.current().errors }
      delete errors.gateway
      for (const bank of banks) { delete errors[bank]; if (issues[bank]) errors[bank] = issues[bank] }
      this.update({ quotes, errors, updatedAt: Date.now(),connection:{endpoint:this.activeEndpoint,lastSuccess:Date.now()} })
      if (!document.hidden) { this.evaluate(valid); void this.loadCharts() }
      else this.baseline = true
    } catch (error) { if (revision === this.revision) this.update({ errors: { ...this.current().errors, gateway: error instanceof Error ? error.message : '行情服务连接失败' } }) }
    finally {
      this.polling = false
      const seconds = Math.max(1, Number(this.current().settings.interval ?? '2'))
      if (!document.hidden) this.timer = window.setTimeout(() => void this.refresh(), this.again ? 0 : this.current().errors.gateway ? Math.max(5000, seconds * 1000) : seconds * 1000)
      this.again = false
    }
  }
  private async loadCharts() {
    const active = String(this.current().settings.bank ?? 'cgb') as BankId, side = String(this.current().settings.side ?? 'buy')
    const tasks = banks.map(bank => ({ key: `${bank}:${bank === active ? side : 'buy'}`, path: `/api/trend?bank=${bank}&side=${bank === active ? side : 'buy'}`, ttl: bank === active ? 10000 : 60000, kind: 'trend' }))
    tasks.push({ key: `${active}:history`, path: `/api/history?bank=${active}`, ttl: 900000, kind: 'history' }, { key: `${active}:five`, path: `/api/five?bank=${active}`, ttl: 60000, kind: 'trend' })
    await Promise.all(tasks.map(async task => {
      if (this.pendingCharts.has(task.key)) return
      if (Date.now() - (this.lastCharts.get(task.key) ?? 0) < task.ttl) return
      this.lastCharts.set(task.key, Date.now()); this.pendingCharts.add(task.key)
      const revision = this.revision
      try {
        const data = await this.request<any>(task.path)
        if (revision !== this.revision) return
        const errors = { ...this.current().errors }; delete errors[task.key]
        this.update(task.kind === 'history' ? { bars: { ...this.current().bars, [active]: data.bars as HistoryRow[] }, errors } : { trends: { ...this.current().trends, [task.key]: data.points }, errors })
      } catch (error) { if (revision === this.revision) { this.lastCharts.set(task.key, Date.now() - task.ttl + Math.min(task.ttl, 10000)); this.update({ errors: { ...this.current().errors, [task.key]: String(error) } }) } } finally { this.pendingCharts.delete(task.key) }
    }))
    if (Date.now() - this.lastCache > 30000) {
      this.lastCache = Date.now()
      const { quotes, trends, bars } = this.current(); void save('market', { quotes, trends, bars }).catch(() => {})
      void save('rule-memory', this.memory).catch(() => {})
    }
  }
}
