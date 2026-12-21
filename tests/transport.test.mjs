import {test} from 'node:test'
import assert from 'node:assert/strict'
import {requestJSON,requestServices} from '../src/platform/transport.ts'
test('mobile-compatible deadline cancels a stalled fetch and gives a readable message',async()=>{
 const fetcher=async(_,options)=>new Promise((_,reject)=>options.signal.addEventListener('abort',()=>reject(Error('signal timed out'))))
 await assert.rejects(requestJSON('https://example.com','/api/quotes',{fetcher,timeoutMs:10}),/连接超时/)
})
test('official service fallback works and does not repeat identical URLs',async()=>{
 const calls=[]
 const result=await requestServices(['https://first.example','https://first.example','https://second.example'],'/health',{fetcher:async url=>{calls.push(url);if(url.startsWith('https://first.'))throw TypeError('Failed to fetch');return Response.json({ok:true})}})
 assert.equal(result.endpoint,'https://second.example');assert.equal(result.value.ok,true);assert.equal(calls.length,2)
})
test('an HTML 502 allows fallback while HTML 403 stops at the first endpoint',async()=>{
 for(const status of [502,403]){
  let calls=0
  const result=requestServices(['https://first.example','https://second.example'],'/api/quotes',
   {fetcher:async()=>++calls===1?new Response('<html>gateway</html>',{status}):Response.json({ok:true})})
  if(status===502)assert.equal((await result).value.ok,true)
  else await assert.rejects(result,/未允许/)
  assert.equal(calls,status===502?2:1)
 }
})
test('configuration and response format errors are not hidden by another endpoint',async()=>{
 let calls=0
 await assert.rejects(requestServices(['https://first.example','https://second.example'],'/health',{fetcher:async()=>{calls++;return Response.json({error:'denied'},{status:403})}}),/未允许/)
 assert.equal(calls,1)
 await assert.rejects(requestJSON('https://example.com','/health',{fetcher:async()=>new Response('<html>error</html>')}),/无法读取/)
})
