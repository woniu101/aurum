import type { AlertRule, HistoryRow } from '../data'
import type { MarketSnapshot, Quote, AlertEvent } from '../market'
import { load, save, saveAll } from './storage'
import { checkRule, reconcileMemory, validateRules } from './webRules'
import type { RuleMemory } from './webRules'
import { requestServices } from './transport'
import { serviceBases,serviceOrigin } from './serviceEndpoints'

import { bankIds as banks, chartPlan, acceptsQuote, validQuote, validSeries, sample } from './marketPlan'
import type { Demand, Sample } from './marketPlan'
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
  private demand?: Demand
  setDemand(demand:Demand) {
    this.demand=demand
    if (!document.hidden && this.activeEndpoint) void this.loadCharts()
  }
  private lastCache = 0
  private activeEndpoint = ''
  private queue: Promise<unknown> = Promise.resolve()
  constructor(private current: () => MarketSnapshot, private update: Update) {}
  private channel?: BroadcastChannel
  private async syncRules() {
    const [prefs, memory] = await Promise.all([load<Pick<MarketSnapshot,'settings'|'rules'|'events'>>('preferences'),load<RuleMemory>('rule-memory')])
    if (prefs) {
      validateRules(prefs.rules)
      const {settings,rules,events}=this.current()
      if (prefs.settings.apiUrl !== settings.apiUrl) {
        this.lastCharts.clear(); this.lastCache=0; this.baseline=true; this.revision++; this.activeEndpoint=''
        this.update({connection:undefined,updatedAt:0,quotes:{},trends:{},bars:{},errors:{}})
      }
      if (JSON.stringify({settings,rules,events})!==JSON.stringify(prefs)) this.update(prefs)
    }
    this.memory=memory??{}
  }
  private serial(task:()=>Promise<void>) {
    const run=async()=>{
      await this.syncRules().catch(()=>this.update({errors:{...this.current().errors,storage:'浏览器存储不可用，提醒仅在当前页面有效'}}))
      await task()
    }
    this.queue=this.queue.catch(()=>{}).then(async()=>{if (navigator.locks) await navigator.locks.request('aurum-alerts',run); else await run()})
    return this.queue
  }
  async start() {
    if (typeof window.BroadcastChannel!=='undefined') {
      this.channel = new BroadcastChannel('aurum-preferences')
      this.channel.onmessage=()=>{void this.serial(async()=>{})}
    }
    try {
      const [preferences, cache, memory] = await Promise.all([load<Pick<MarketSnapshot,'settings'|'rules'|'events'>>('preferences'), load<Partial<MarketSnapshot>>('market'), load<RuleMemory>('rule-memory')])
      if (preferences) { validateRules(preferences.rules); this.update(preferences) }
      this.memory = memory ?? {}
      if (cache && cache.connection?.endpoint) {
        const base=serviceBases(String(import.meta.env.VITE_MARKET_API_URL??''),String(import.meta.env.VITE_MARKET_API_FALLBACKS??'').split(',').filter(Boolean),preferences?.settings.apiUrl as string|undefined)
        if(base.includes(cache.connection.endpoint)) {
          const quotes=Object.fromEntries(Object.entries(cache.quotes??{}).filter(([id,q])=>validQuote(id,q,Date.now())))
          this.update({quotes,trends:cache.trends??{},bars:cache.bars??{},connection:cache.connection,
            errors:Object.fromEntries(Object.keys(quotes).map(id=>[id,'本地缓存，等待联网核验']))})
        }
      }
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
    await saveAll({preferences:{ settings, rules, events },'rule-memory':this.memory})
    this.channel?.postMessage('sync')
  }
  async set(key: string, value: unknown) {
    return this.serial(async () => {
      if (key === 'alerts') {
        const next = value as AlertRule[]; validateRules(next)
        reconcileMemory(this.memory, this.current().rules, next)
        this.update({ rules: next })
        if (!document.hidden) {
          const {quotes, errors}=this.current()
          if(!errors.gateway) this.evaluate(Object.fromEntries(Object.entries(quotes).filter(([bank])=>!errors[bank])))
        }
      } else {
        if (key === 'apiUrl') { serviceOrigin(String(value)); this.lastCharts.clear(); this.lastCache=0; this.baseline=true; this.revision++;this.activeEndpoint=''
          this.update({connection:undefined,updatedAt:0,quotes:{},trends:{},bars:{},errors:{}}) }
        this.update({ settings: { ...this.current().settings, [key]: value } })
      }
      try { await this.persist() } catch { throw Error('浏览器未能保存设置，请检查存储权限') }
      if (['apiUrl','bank','side','interval'].includes(key)) void this.refresh()
    })
  }
  private bases() {
    return serviceBases(String(import.meta.env.VITE_MARKET_API_URL??''),String(import.meta.env.VITE_MARKET_API_FALLBACKS??'').split(',').filter(Boolean),this.current().settings.apiUrl as string|undefined,this.activeEndpoint)
  }
  private async request<T>(path: string, ttl:number): Promise<T> {
    const revision=this.revision
    const bases=this.bases()
    const get=()=>requestServices<T>(bases,path,{timeoutMs:path.includes('/history')?25000:12000})
    const key='aurum:request:'+path
    type Response = Awaited<ReturnType<typeof get>>
    const result = navigator.locks && ttl>0 ? await navigator.locks.request(key,()=>{
      if (document.hidden || revision!==this.revision) throw Error('页面已暂停刷新')
      return sample<Response>(JSON.stringify(bases),ttl,()=>load<Sample<Response>>(key),v=>save(key,v),get)
    }) : await get()
    if(revision===this.revision)this.activeEndpoint=result.endpoint
    return result.value
  }
  async diagnose() {
    const start=Date.now()
    const health=await requestServices<{ok:boolean}>(this.bases(),'/health',{timeoutMs:8000})
    if(!health.value.ok)throw Error('服务已响应，但健康检查未通过。')
    const quotes=await requestServices<{quotes:Record<string,Quote>}>([health.endpoint],'/api/quotes',{timeoutMs:12000})
    const count=banks.filter(id=>validQuote(id,quotes.value.quotes?.[id],Date.now())).length
    if(!count)throw Error('服务可以连接，但报价暂不可用。')
    return `检测通过：${count} 家银行报价可用，耗时 ${(Date.now()-start)/1000} 秒。`
  }
  private evaluate(quotes: Record<string, Quote>) {
    const now = Date.now(), snapshot = this.current(), additions: AlertEvent[] = [], completed = new Set<string>()
    for (const rule of snapshot.rules) {
      const q = quotes[rule.bankId]
      if (!q || !checkRule(rule, q, this.memory, now, this.baseline)) continue
      const name = { cgb:'广发银行',czb:'浙商银行',cib:'兴业银行',cmbc:'民生银行',cncb:'中信银行',icbc:'工商银行' }[rule.bankId]
      const message = `${name}${rule.side === 'buy' ? '买入' : '卖出'}价 ¥${q[rule.side].toFixed(2)}，${rule.direction === 'below' ? '≤' : '≥'} ¥${rule.value.toFixed(2)}`
      const event: AlertEvent = { id: `${rule.id}:${q.timestamp}`, ruleId: rule.id, bankId: rule.bankId, side: rule.side, time: now, sourceTime: q.timestamp, price: q[rule.side], target: rule.value, message, read: false, delivery: '网页前台记录' }
      const hour=new Date(now).getHours()
      if (snapshot.settings.silent || (snapshot.settings.quietNight && (hour>=22 || hour<8))) event.delivery='静默 · 仅记录'
      else {
        if (rule.desktop !== false && snapshot.settings.notifyDesktop !== false && 'Notification' in window && Notification.permission === 'granted') {
          try { const notification = new Notification('Aurum 金价提醒', { body: message, tag: event.id }); notification.onclick = () => {
            window.focus()
            window.dispatchEvent(new CustomEvent('aurum-navigate',{detail:{page:'alerts'}}))
            void this.acknowledge(event.id)
            notification.close()
          }; event.delivery = '浏览器通知已提交' } catch { event.delivery = '网页前台记录（当前浏览器不支持直接通知）' }
        }
        if (rule.sound !== false && snapshot.settings.notifySound === true) this.sound()
      }
      additions.push(event)
      if (rule.oneShot) completed.add(rule.id)
    }
    if (additions.length) {
      this.update({ events: [...snapshot.events, ...additions].slice(-200), rules: snapshot.rules.map(r => completed.has(r.id) ? { ...r, enabled: false, triggered: true } : r) })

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
  async removeEvents(id?: string) {
    await this.serial(async()=>{this.update({events:id ? this.current().events.filter(e=>e.id!==id) : []}); await this.persist()})
  }
  async acknowledge(id?: string) { await this.serial(async()=>{this.update({ events: this.current().events.map(e => !id || e.id === id ? { ...e, read: true } : e) }); await this.persist() }) }
  async refresh(force=false) {
    clearTimeout(this.timer)
    if (document.hidden) return
    if (this.polling) { this.again = true; return }
    this.polling = true
    const revision = this.revision
    try {
      const result = await this.request<{ quotes: Record<string, Quote>; errors: Record<string,string> }>('/api/quotes',force?0:Number(this.current().settings.interval??5)*1000)
      if (revision !== this.revision) return
      if (!result || !result.quotes || typeof result.quotes !== 'object') throw Error('行情服务响应格式无效')
      const valid: Record<string,Quote> = {}, issues: Record<string,string> = {}
      for (const bank of banks) {
        const q = result.quotes[bank]
        const old=this.current().quotes[bank]
        if (acceptsQuote(bank,q,Date.now(),old)) valid[bank] = q
        else issues[bank] = typeof result.errors?.[bank] === 'string' ? result.errors[bank] : '该银行未返回有效报价'
      }
      if (!Object.keys(valid).length) throw Error('行情服务未返回有效银行报价')
      const quotes = { ...this.current().quotes, ...valid }, errors = { ...this.current().errors }
      delete errors.gateway
      for (const bank of banks) { delete errors[bank]; if (issues[bank]) errors[bank] = issues[bank] }
      this.update({ quotes, errors, updatedAt: Date.now(),connection:{endpoint:this.activeEndpoint,lastSuccess:Date.now()} })
      if (!document.hidden) {
        const revision=this.revision
        await this.serial(async()=>{
          if (document.hidden || revision!==this.revision) return
          const previous=this.current().events, memory=JSON.stringify(this.memory)
          this.evaluate(valid)
          if(previous!==this.current().events) await this.persist()
          else if(memory!==JSON.stringify(this.memory)) await save('rule-memory',this.memory)
        }).catch(()=>this.update({errors:{...this.current().errors,storage:'无法保存提醒记录'}}))
        void this.loadCharts()
      }
      else this.baseline = true
    } catch (error) { if (!document.hidden && revision === this.revision) this.update({ errors: { ...this.current().errors, gateway: error instanceof Error ? error.message : '行情服务连接失败' } }) }
    finally {
      this.polling = false
      const seconds = Math.max(1, Number(this.current().settings.interval ?? '5'))
      if (!document.hidden) this.timer = window.setTimeout(() => void this.refresh(), this.again ? 0 : this.current().errors.gateway ? Math.max(5000, seconds * 1000) : seconds * 1000)
      this.again = false
    }
  }
  private async loadCharts() {
    if (!this.demand || document.hidden) return
    const {active}=this.demand
    const tasks=chartPlan(this.demand)
    await Promise.all(tasks.map(async task => {
      if (this.pendingCharts.has(task.key)) return
      if (Date.now() - (this.lastCharts.get(task.key) ?? 0) < task.ttl) return
      this.lastCharts.set(task.key, Date.now()); this.pendingCharts.add(task.key)
      const revision = this.revision
      try {
        const data = await this.request<any>(task.path,task.ttl)
        if (revision !== this.revision) return
        if(!validSeries(task.kind,task.kind==='history'?data.bars:data.points)) throw Error('行情图表数据异常')
        const errors = { ...this.current().errors }; delete errors[task.key]
        this.update(task.kind === 'history' ? { bars: { ...this.current().bars, [active]: data.bars as HistoryRow[] }, errors } : { trends: { ...this.current().trends, [task.key]: data.points }, errors })
      } catch (error) { if (revision === this.revision && !document.hidden) { this.lastCharts.set(task.key, Date.now() - task.ttl + Math.min(task.ttl, 10000)); this.update({ errors: { ...this.current().errors, [task.key]: String(error) } }) } } finally { this.pendingCharts.delete(task.key) }
    }))
    if (Date.now() - this.lastCache > 30000) {
      this.lastCache = Date.now()
      const { quotes, trends, bars, connection } = this.current(); void save('market', { quotes, trends, bars, connection }).catch(() => {})

    }
  }
}
