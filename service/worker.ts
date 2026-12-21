import packageInfo from '../package.json' with { type: 'json' }
const version = packageInfo.version
export interface Env { ALLOWED_ORIGINS?: string }
const BANKS: Record<string, [string,string]> = { cgb:['2024345112','CGB-JCJ0'], czb:['1961543816','CZB-JCJ'], cib:['2039007297','CIB-JCJ0'], cmbc:['21001001000001','CMBC-JCJ'], cncb:['2045976593','CNCB-JCJ'], icbc:['2005453243','ICBC-JCJ'] }
const money = (value: unknown) => { const n = Number(value); if (!['string','number'].includes(typeof value) || !Number.isFinite(n) || n <= 0 || n > 1000000) throw Error('来源价格无效'); return n }
function time(value: unknown) { const n = Number(value); if (!Number.isSafeInteger(n) || n < 1500000000000 || n > Date.now()+30000) throw Error('来源时间无效'); return n }
function sourceTime(value: unknown) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}$/.test(value) || !Number.isFinite(Date.parse(value.replace(' ','T')+'+08:00'))) throw Error('来源日期无效')
  const canonical = new Date(Date.parse(value.replace(' ','T')+'+08:00')+28800000).toISOString().slice(0,19).replace('T',' ')
  if (canonical !== value.replace('T',' ')) throw Error('来源日期无效')
  return value.replace('T',' ')
}
function json(value: unknown, status = 200) { return new Response(JSON.stringify(value), { status, headers: { 'Content-Type':'application/json; charset=utf-8', 'Cache-Control':'no-store' } }) }

export function createGateway(fetcher: typeof fetch = fetch) {
  // Share completed JSON values only. Workers I/O promises belong to the request
  // that created them; retaining them can poison later requests after cancellation.
  const memory = new Map<string, { expires: number; value: unknown }>()
  const edgeCache = (globalThis as unknown as { caches?: { default?: Cache } }).caches?.default
  async function cached<T>(origin: string, key: string, ttl: number, producer: () => Promise<T>): Promise<T> {
    const entry = memory.get(key)
    if (entry && entry.expires > Date.now()) return entry.value as T
      const cacheKey = new Request(origin+'/__aurum_cache/v1/'+encodeURIComponent(key))
      if (edgeCache) try {
        const hit = await edgeCache.match(cacheKey)
        if (hit) { const entry = await hit.json() as {expires:number;value:T}; if (entry.expires > Date.now()) { memory.set(key, entry); return entry.value } }
      } catch { /* Memory cache remains usable when edge storage is unavailable. */ }
      const value = await producer(), completed = { expires:Date.now()+ttl, value }
      memory.set(key, completed)
      if (edgeCache) try { await edgeCache.put(cacheKey,new Response(JSON.stringify(completed),{headers:{'Cache-Control':`public, max-age=${Math.ceil(ttl/1000)}`,'Content-Type':'application/json'}})) } catch { /* A cache write must not discard a valid source response. */ }
      return value
  }
  async function call(method: string, payload: unknown, five = false) {
    const path = five ? 'quotegate/h5/m/getTimeSharingInfo5Day' : `hj/h5/m/${method}`
    const response = await fetcher(`https://api.jdjygold.com/gw2/generic/${path}?_=${Date.now()}`, {
      method:'POST', headers:{ 'Referer':'https://m.jdjygold.com/', 'User-Agent':`Mozilla/5.0 Aurum/${version}`, 'Content-Type':'application/x-www-form-urlencoded' },
      body: new URLSearchParams({ reqData:JSON.stringify(payload) }), signal:AbortSignal.timeout(10000)
    })
    if (!response.ok) throw Error(`来源 HTTP ${response.status}`)
    const value = await response.json() as any
    if (five) { if (value.resultData?.code !== 1) throw Error('五日来源返回失败'); return value.resultData.data }
    if (value.resultCode !== 0 || value.success !== true || value.resultData?.code !== '00000000') throw Error('来源返回失败')
    return value.resultData.data
  }
  return {
    async fetch(request: Request, env: Env = {}): Promise<Response> {
      const origin = request.headers.get('Origin'), allowed = (env.ALLOWED_ORIGINS ?? 'http://localhost:1420,http://127.0.0.1:1420,http://localhost:4173,http://127.0.0.1:4173').split(',').map(s => s.trim()).filter(Boolean)
      if (origin && !allowed.includes(origin)) return json({error:'此网页来源未获允许，请配置 ALLOWED_ORIGINS'},403)
      const cors = (response: Response) => { const headers = new Headers(response.headers); headers.set('Vary','Origin'); if(origin) headers.set('Access-Control-Allow-Origin',origin); headers.set('Access-Control-Allow-Methods','GET, OPTIONS'); headers.set('Access-Control-Allow-Headers','Accept'); return new Response(response.body,{status:response.status,headers}) }
      if (request.method === 'OPTIONS') return cors(new Response(null,{status:204}))
      if (request.method !== 'GET') return cors(json({error:'仅支持 GET'},405))
      const url = new URL(request.url), bank = url.searchParams.get('bank') ?? 'cgb', side = url.searchParams.get('side') ?? 'buy'
      if (url.pathname === '/health') return cors(json({ok:true,version}))
      if (!['/api/quotes','/api/trend','/api/history','/api/five'].includes(url.pathname)) return cors(json({error:'接口不存在'},404))
      if (!Object.hasOwn(BANKS,bank) || !['buy','sell'].includes(side)) return cors(json({error:'银行或报价方向无效'},400))
      if ([...url.searchParams.keys()].some(key => !['bank','side'].includes(key))) return cors(json({error:'不支持该参数'},400))
      try {
        const [sku,code] = BANKS[bank]
        let result: unknown
        if (url.pathname === '/api/quotes') result = await cached(url.origin,'quotes',2000,async () => {
          const quotes: Record<string,unknown> = {}, errors: Record<string,string> = {}
          await Promise.all(Object.entries(BANKS).map(async ([id,[productSku]]) => {
            try { const d = await call('cfGetLatestPriceInfo',{productSku}); if (d.productSku !== productSku) throw Error('报价商品编号不匹配'); quotes[id] = {bankId:id,buy:money(d.buyPrice),sell:money(d.sellPrice),previous:money(d.yesterdayPrice),sellPrevious:money(d.sellYesterdayPrice),timestamp:time(d.time),receivedAt:Date.now()} }
            catch (error) { errors[id] = error instanceof Error ? error.message : '来源不可用' }
          }))
          if (!Object.keys(quotes).length) throw Error('六家银行行情暂不可用，请稍后重试')
          return {quotes,errors,servedAt:Date.now()}
        })
        else if (url.pathname === '/api/trend') result = await cached(url.origin,`trend:${bank}:${side}`,10000,async () => {
          const d = await call('cfGetPriceTrendChart',{productSku:sku,appChannel:'11',beginTime:'',priceType:side})
          if (!Array.isArray(d.dataList)) throw Error('缺少分时数据')
          const points = new Map<string,number>()
          for (const row of d.dataList) points.set(sourceTime(row.goldPriceTime),money(row.goldPrice))
          return {points:[...points].sort(([a],[b])=>a.localeCompare(b)).map(([time,price])=>({time,price}))}
        })
        else if (url.pathname === '/api/five') result = await cached(url.origin,`five:${bank}`,60000,async () => {
          const d = await call('',{appChannel:'1',uCode:code},true)
          if (!Array.isArray(d.data)) throw Error('缺少五日分时')
          const points = new Map<string,number>()
          for (const day of d.data) {
            if (!/^\d{8}$/.test(day.date) || !Array.isArray(day.data)) throw Error('五日数据格式异常')
            const date = `${day.date.slice(0,4)}-${day.date.slice(4,6)}-${day.date.slice(6,8)}`
            for (const row of day.data) { if(!/^\d{4}$/.test(row[0]))throw Error('五日时间异常'); points.set(sourceTime(`${date} ${row[0].slice(0,2)}:${row[0].slice(2)}:00`),money(row[1])) }
          }
          return {points:[...points].sort(([a],[b])=>a.localeCompare(b)).map(([time,price])=>({time,price}))}
        })
        else result = await cached(url.origin,`history:${bank}`,900000,async () => {
          const bars = new Map<string,unknown>(); let from = new Date(Date.now()+28800000).toISOString().slice(0,19)
          for (let page=0;page<4;page++) {
            const d = await call('getKlineAndIndicators',{productSku:sku,barCount:260,from,kType:'day',indicators:[],withHistory:true,source:'gold-chart'})
            if (!Array.isArray(d.dots)) throw Error('缺少日 K 数据')
            const before = bars.size; let earliest = from
            for (const row of d.dots) {
              const stamp=sourceTime(row.tradeDateTime), date=stamp.slice(0,10), open=money(row.openPrice),close=money(row.closePrice),high=money(row.highPrice),low=money(row.lowPrice),previous=money(row.preClose)
              if (low>Math.min(open,close)||high<Math.max(open,close)||low>high) throw Error('日 K 价格范围异常')
              bars.set(date,{date,open,close,high,low,change:(close/previous-1)*100,weekend:false})
              if (row.tradeDateTime<earliest) earliest=row.tradeDateTime
            }
            if (bars.size===before||bars.size>=370) break
            from=earliest
          }
          return {bars:[...bars].sort(([a],[b])=>a.localeCompare(b)).map(([,bar])=>bar)}
        })
        return cors(json(result))
      } catch (error) { return cors(json({error:error instanceof Error ? error.message : '行情服务暂不可用'},502)) }
    }
  }
}
export default createGateway()
