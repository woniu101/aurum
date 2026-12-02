import {test} from 'node:test'
import assert from 'node:assert/strict'
import {extremaMarks} from '../src/chartGeometry.ts'
test('extrema keep original time indices across missing quotes and turn inward at plot edges',()=>{
 const marks=extremaMarks([3,null,2,4,null,1])
 assert.deepEqual(marks.map(m=>m.coord),[[3,4],[5,1]])
 assert.equal(marks[0].label.position,'top')
 assert.equal(marks[1].label.position,'bottom')
 assert.equal(marks[1].label.align,'right')
 assert.equal(extremaMarks([8,2,3,4,5])[0].label.align,'left')
 assert.deepEqual(extremaMarks([null,NaN]),[])
})
