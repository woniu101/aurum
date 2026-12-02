import { test } from 'node:test'
import assert from 'node:assert/strict'
import { checkRule, reconcileMemory, validateRules } from '../src/platform/webRules.ts'
const n=Date.now(), rule={id:'a',bankId:'cgb',side:'sell',direction:'below',value:770,enabled:true,immediate:true}
const quote=(price,time=n)=>({bankId:'cgb',buy:800,sell:price,previous:800,sellPrevious:790,timestamp:time,receivedAt:time})
test('web rules match inclusive integer-cent comparison, freshness and cooldown',()=>{
 const memory={};assert.equal(checkRule(rule,quote(770,n-130000),memory,n),false)
 assert.equal(checkRule(rule,quote(770),memory,n),true)
 assert.equal(checkRule(rule,quote(770),memory,n),false)
 assert.equal(checkRule(rule,quote(771,n+5000),memory,n+5000),false)
 assert.equal(checkRule(rule,quote(769,n+10000),memory,n+10000),false)
 assert.equal(checkRule(rule,quote(771,n+65000),memory,n+65000),false)
 assert.equal(checkRule(rule,quote(769,n+70000),memory,n+70000),true)
})
test('one-shot survives serialization and editing another rule does not rearm it',()=>{
 const r={...rule,oneShot:true},memory={};assert.equal(checkRule(r,quote(769),memory,n),true)
 const restored=JSON.parse(JSON.stringify(memory));reconcileMemory(restored,[r],[r,{...r,id:'b'}]);assert.equal(checkRule(r,quote(769,n+70000),restored,n+70000),false)
})
test('resuming a hidden page establishes a baseline without backdated notifications',()=>{
 const memory={};assert.equal(checkRule(rule,quote(771),memory,n),false)
 assert.equal(checkRule(rule,quote(769,n+10000),memory,n+10000,true),false)
 assert.equal(checkRule(rule,quote(769,n+20000),memory,n+20000),false)
})
test('web rejects duplicate IDs and invalid thresholds',()=>{
 assert.throws(()=>validateRules([rule,rule]));assert.throws(()=>validateRules([{...rule,value:NaN}]))
})
test('malformed quote timestamps and prices never arm a notification',()=>{
 assert.equal(checkRule(rule,quote(0),{},n),false)
 assert.equal(checkRule(rule,quote(769,NaN),{},n),false)
 assert.equal(checkRule({...rule,direction:'above'},quote(Infinity),{},n),false)
})
