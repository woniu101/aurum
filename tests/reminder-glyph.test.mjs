import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
test('notification geometry has closed body and open clapper, with badge counts capped',async()=>{
 const {unreadLabel,BELL_BODY,BELL_CLAPPER}=await import('../src/reminderGlyph.ts')
 assert.equal(unreadLabel(1),'1');assert.equal(unreadLabel(99),'99');assert.equal(unreadLabel(100),'99+')
 assert.ok(BELL_BODY.endsWith('Z'));assert.ok(!BELL_CLAPPER.endsWith('Z'))
 const geometry=JSON.parse(readFileSync(new URL('../src/assets/reminderBell.json',import.meta.url),'utf8'))
 assert.equal(geometry.body.closed,true);assert.equal(geometry.clapper.closed,false)
 for(const shape of Object.values(geometry))for(const curve of shape.curves){assert.equal(curve.length,6);assert.ok(curve.every(Number.isFinite))}
})
