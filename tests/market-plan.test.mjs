import { test } from 'node:test'
import assert from 'node:assert/strict'
import { acceptsQuote, chartPlan, sample, validQuote, validSeries } from '../src/platform/marketPlan.ts'

test('chart requests follow actual page, viewport, bank and price direction',()=>{
  const plan=(page,period='today')=>chartPlan({page,period,active:'cgb',side:'sell',visible:['czb','cgb'],compare:['cncb']}).map(t=>t.key)
  assert.deepEqual(plan('settings'),[])
  assert.deepEqual(plan('alerts'),[])
  assert.deepEqual(plan('overview'),['czb:sell','cgb:sell'])
  assert.deepEqual(plan('analysis','week'),['cgb:sell','cgb:five'])
  assert.deepEqual(plan('analysis','candles'),['cgb:sell','cgb:history'])
  assert.deepEqual(plan('compare'),['cncb:sell'])
  assert.deepEqual(plan('calendar'),['cgb:history'])
})
test('shared request sample respects TTL, service isolation and blocked storage',async()=>{
  let cached, calls=0
  const request=async (source,ttl=5000)=>sample(source,ttl,async()=>cached,async v=>{cached=v},async()=>++calls)
  assert.equal(await request('a'),1)
  assert.equal(await request('a'),1)
  assert.equal(await request('b'),2)
  assert.equal(await request('b',0),3)
  cached.at=Date.now()+5000
  assert.equal(await request('b'),4)
  const blocked=async()=>{throw Error('no storage')}
  assert.equal(await sample('a',5000,blocked,blocked,async()=>++calls),5)
})
test('source time only advances or reconfirms the same quote',()=>{
  const now=1800000000000
  const q={bankId:'cgb',buy:799,sell:796,previous:800,sellPrevious:797,timestamp:now}
  assert.ok(acceptsQuote('cgb',{...q,receivedAt:now+5000},now,q))
  for(const key of ['buy','sell','previous','sellPrevious'])
    assert.equal(acceptsQuote('cgb',{...q,[key]:q[key]+1},now,q),false)
  assert.equal(acceptsQuote('cgb',{...q,timestamp:now-1},now,q),false)
  assert.ok(acceptsQuote('cgb',{...q,buy:800,timestamp:now+1},now,q))
})
test('quote and series contracts reject mismatched banks, invalid time, prices and OHLC',()=>{
  const at=1800000000000
  const q={bankId:'cgb',buy:799,sell:796,previous:800,sellPrevious:797,timestamp:at}
  assert.ok(validQuote('cgb',q,at))
  for(const delta of [{bankId:'czb'},{timestamp:at+30001},{timestamp:at/1000},{buy:0},{sellPrevious:Infinity}]){
    assert.equal(validQuote('cgb',{...q,...delta},at),false)
  }
  const p={time:'2026-12-01 10:00:00',price:799}
  assert.ok(validSeries('trend',[p]))
  assert.equal(validSeries('trend',[p,p]),false)
  assert.equal(validSeries('trend',[{...p,time:'2026-02-31 10:00:00'}]),false)
  const b={date:'2026-12-01',open:799,high:802,low:798,close:800,change:1,weekend:false}
  assert.ok(validSeries('history',[b]))
  assert.equal(validSeries('history',[{...b,high:798}]),false)
})
