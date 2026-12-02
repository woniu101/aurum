import {test} from 'node:test'
import assert from 'node:assert/strict'
import {serviceBases,serviceOrigin,RETIRED_OFFICIAL_SERVICES} from '../src/platform/serviceEndpoints.ts'
test('official addresses follow the new default and remember a reachable fallback',()=>{
 const primary='https://aurum-api.pages.dev',old='https://old.workers.dev'
 assert.deepEqual(serviceBases(primary,[old],old),[primary,old])
 assert.deepEqual(serviceBases(primary,[old],undefined,old),[old,primary])
})
test('custom endpoints never silently fall back to a different provider',()=>{
 assert.deepEqual(serviceBases('https://official.example',['https://backup.example'],'https://my.example','https://backup.example'),['https://my.example'])
 assert.equal(serviceOrigin('http://127.0.0.1:8787/'),'http://127.0.0.1:8787')
 for(const url of ['http://remote.example','https://user:password@example.com','https://example.com/api','https://example.com?token=secret'])assert.throws(()=>serviceOrigin(url))
})
test('retired official addresses migrate to Pages and are never requested as fallback',()=>{
 const primary='https://aurum-api.pages.dev',retired=RETIRED_OFFICIAL_SERVICES[0]
 assert.deepEqual(serviceBases(primary,[retired],retired,retired),[primary])
})
