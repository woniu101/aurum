import { test } from 'node:test'
import assert from 'node:assert/strict'
import { reminderSummary } from '../src/reminderState.ts'
const now=Date.now()
const snapshot={rules:[],events:[],quotes:{cgb:{timestamp:now},cib:{timestamp:now}},errors:{}}
const rule={bankId:'cgb',enabled:true}
test('global unread and focused-bank unread use explicit scopes, including legacy events',()=>{
 const state={...snapshot,events:[{bankId:'cgb',read:false},{bankId:'cib',read:false},{read:false},{bankId:'cgb',read:true}]}
 assert.equal(reminderSummary(state,now).unread,3)
 assert.equal(reminderSummary(state,now,'cgb').unread,2)
 assert.equal(reminderSummary(state,now,'cib').unread,2)
})
test('idle, monitoring, stale and unread states follow the same priority',()=>{
 assert.equal(reminderSummary(snapshot,now).state,'idle')
 const active={...snapshot,rules:[rule]}
 assert.equal(reminderSummary(active,now).state,'monitoring')
 const stale={...active,quotes:{cgb:{timestamp:now-121000}}}
 assert.equal(reminderSummary(stale,now).state,'stale')
 assert.equal(reminderSummary({...stale,events:[{bankId:'cgb',read:false}]},now).state,'unread')
 assert.equal(reminderSummary({...active,errors:{gateway:'offline'}},now).state,'stale')
 assert.equal(reminderSummary(active,now,'cib').state,'idle')
})
