import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createGateway } from '../service/worker.ts'
const env={ALLOWED_ORIGINS:'https://example.github.io'}
const request=path=>new Request('https://gateway.example'+path,{headers:{Origin:'https://example.github.io'}})
const envelope=data=>new Response(JSON.stringify({resultCode:0,success:true,resultData:{code:'00000000',data}}))
const quote=options=>({productSku:JSON.parse(options.body.get('reqData')).productSku,buyPrice:'780.12',sellPrice:'776.62',yesterdayPrice:'779.54',sellYesterdayPrice:'776.04',time:String(Date.now())})

test('gateway rejects unapproved origin and arbitrary proxy input without upstream requests',async()=>{
 let calls=0;const gateway=createGateway(async(_,options)=>{calls++;return envelope(quote(options))})
 assert.equal((await gateway.fetch(new Request('https://gateway.example/api/quotes',{headers:{Origin:'https://unapproved.example'}}),env)).status,403)
 assert.equal((await gateway.fetch(request('/api/trend?bank=toString'),env)).status,400)
 assert.equal((await gateway.fetch(request('/api/quotes?url=https://private.example'),env)).status,400)
 assert.equal(calls,0)
})
test('completed six-bank data is cached without sharing request-owned promises',async()=>{
 let calls=0
 const gateway=createGateway(async(_,options)=>{calls++;assert.equal(options.headers['Referer'],'https://m.jdjygold.com/');assert.equal(options.headers.Origin,undefined);return envelope(quote(options))})
 // Fetch mock inspects real outbound request options; no network is used.
 const responses=await Promise.all([gateway.fetch(request('/api/quotes'),env),gateway.fetch(request('/api/quotes'),env)])
 assert.equal(responses[0].status,200);assert.equal(Object.keys((await responses[0].json()).quotes).length,6)
 assert.equal(responses[0].headers.get('Access-Control-Allow-Origin'),'https://example.github.io')
 await gateway.fetch(request('/api/quotes'),env);assert.equal(calls,12)
})
test('a stalled caller cannot block a later caller in the same gateway instance',async()=>{
 let calls=0,release
 const gate=new Promise(resolve=>{release=resolve})
 const gateway=createGateway(async(_,options)=>{if(++calls<=6)await gate;return envelope(quote(options))})
 const first=gateway.fetch(request('/api/quotes'),env)
 await new Promise(resolve=>setImmediate(resolve))
 let timer
 try {
  const second=await Promise.race([gateway.fetch(request('/api/quotes'),env),new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('request-owned promise leaked')),500)})])
  assert.equal(second.status,200);assert.equal(Object.keys((await second.json()).quotes).length,6)
 } finally {clearTimeout(timer);release();await first}
})
test('a mismatched or missing product identifier cannot enter the bank cache', async()=>{
 const gateway=createGateway(async(_,options)=>{
   const d=quote(options)
   if(d.productSku==='2024345112')d.productSku='wrong'
   else if(d.productSku==='2045976593')delete d.productSku
   return envelope(d)
 })
 const data=await (await gateway.fetch(request('/api/quotes'),env)).json()
 assert.deepEqual(Object.keys(data.errors).sort(),['cgb','cncb'])
 assert.equal(Object.keys(data.quotes).length,4)
})
test('one invalid bank is reported without losing other valid bank quotes',async()=>{
 const gateway=createGateway(async(_,options)=>{const sku=JSON.parse(options.body.get('reqData')).productSku;return envelope(sku==='2024345112'?{...quote(options),buyPrice:0}:quote(options))})
 const response=await gateway.fetch(request('/api/quotes'),env), data=await response.json()
 assert.equal(response.status,200);assert.equal(Object.keys(data.quotes).length,5);assert.ok(data.errors.cgb)
})
test('history uses valid OHLC and recomputes change instead of trusting source percent',async()=>{
 const row={tradeDateTime:'2026-12-01T00:00:00',openPrice:780,closePrice:781,highPrice:782,lowPrice:779,preClose:780,raisePercent:99}
 const gateway=createGateway(async()=>envelope({dots:[row]}))
 const response=await gateway.fetch(request('/api/history?bank=cgb'),env), data=await response.json()
 assert.equal(response.status,200);assert.equal(data.bars.length,1);assert.ok(Math.abs(data.bars[0].change-(781/780-1)*100)<1e-9)
 const invalid=createGateway(async()=>envelope({dots:[{...row,highPrice:700}]}))
 assert.equal((await invalid.fetch(request('/api/history?bank=cgb'),env)).status,502)
})
test('trend preserves full timestamps and deduplicates identical source times',async()=>{
 const gateway=createGateway(async()=>envelope({dataList:[{goldPriceTime:'2026-12-02 09:00:02',goldPrice:'781'},{goldPriceTime:'2026-12-02 09:00:01',goldPrice:'780'},{goldPriceTime:'2026-12-02 09:00:02',goldPrice:'781.2'}]}))
 const result=await (await gateway.fetch(request('/api/trend?bank=cgb&side=sell'),env)).json()
 assert.deepEqual(result.points,[{time:'2026-12-02 09:00:01',price:780},{time:'2026-12-02 09:00:02',price:781.2}])
})

test('source calendar dates cannot silently roll into another day',async()=>{
 const gateway=createGateway(async()=>envelope({dataList:[{goldPriceTime:'2026-02-30 09:00:01',goldPrice:'780'}]}))
 assert.equal((await gateway.fetch(request('/api/trend?bank=cgb'),env)).status,502)
})
