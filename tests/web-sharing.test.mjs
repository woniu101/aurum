import { test } from 'node:test'
import assert from 'node:assert/strict'
import { build } from 'esbuild'
import vm from 'node:vm'

// Give two isolated runtimes one origin, one lock manager and one shared store.
test('two foreground tabs reuse one request, manual refresh bypasses it and hidden tabs pause',async()=>{
  const result=await build({entryPoints:['src/platform/web.ts'],bundle:true,write:false,format:'iife',globalName:'runtime',
    define:{'import.meta.env.VITE_MARKET_API_URL':'"https://prices.example.org"','import.meta.env.VITE_MARKET_API_FALLBACKS':'""'},
    plugins:[{name:'shared-store',setup(b){
      b.onResolve({filter:/^\.\/storage$/},()=>({path:'storage',namespace:'test'}))
      b.onLoad({filter:/.*/,namespace:'test'},()=>({contents:'export const load=async key=>store.get(key),save=async (key,value)=>store.set(key,value),saveAll=async entries=>Object.entries(entries).forEach(([k,v])=>store.set(k,v))'}))
    }}]})
  let calls=0, lock=Promise.resolve()
  const store=new Map()
  const locks={request:(_key,fn)=>{const current=lock.then(fn);lock=current.catch(()=>{});return current}}
  const tab=()=>{
    const document={hidden:false}
    let delay
    const ctx={document,store,URL,AbortController,navigator:{locks},setTimeout,clearTimeout,window:{setTimeout:(_,ms)=>{delay=ms}},
      fetch:async url=>{
        calls++
        assert.equal(url,'https://prices.example.org/api/quotes')
        const q={bankId:'cgb',buy:780,sell:776,previous:779,sellPrevious:775,timestamp:Date.now()}
        return Response.json({quotes:{cgb:q},errors:{}})
      }}
    vm.runInNewContext(result.outputFiles[0].text,ctx)
    const state={settings:{},quotes:{},errors:{},rules:[],events:[]}
    const app=new ctx.runtime.WebRuntime(()=>state,patch=>Object.assign(state,patch))
    return {app,state,document,delay:()=>delay}
  }
  const a=tab(), b=tab()
  await Promise.all([a.app.refresh(),b.app.refresh()])
  assert.equal(calls,1)
  assert.equal(a.state.quotes.cgb.buy,780)
  assert.equal(b.state.quotes.cgb.buy,780)
  assert.equal(a.delay(),5000)
  await b.app.refresh(true)
  assert.equal(calls,2)
  const rule={id:'first',bankId:'cgb',side:'buy',direction:'above',value:779,enabled:true,immediate:true}
  store.set('preferences',{settings:{},rules:[rule],events:[]})
  await Promise.all([a.app.refresh(true),b.app.refresh(true)])
  assert.equal(store.get('preferences').events.length,1)
  await a.app.acknowledge()
  await b.app.refresh(true)
  assert.equal(b.state.events[0].read,true)
  await b.app.removeEvents()
  assert.equal(store.get('preferences').events.length,0)
  const beforeHide=calls
  a.document.hidden=true
  await a.app.refresh(true)
  assert.equal(calls,beforeHide)
})
