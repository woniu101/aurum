import { test } from 'node:test'
import assert from 'node:assert/strict'
import { attachCapsuleMotion } from '../src/capsuleMotion.ts'

function fixture(t, reduced = false) {
  t.mock.timers.enable({ apis: ['setTimeout'] })
  let warm = false
  const classes = new Set(), vars = new Map(), sizes = []
  const stage = Object.assign(new EventTarget(), {
    classList: { add: (...args) => args.forEach(k => classes.add(k)), remove: (...args) => args.forEach(k => classes.delete(k)) },
    style: {setProperty: (k,v) => vars.set(k,v)},
    getBoundingClientRect: () => ({width:340,height:242}),
    querySelector: () => warm
  })
  const pill = {getBoundingClientRect: () => ({width:108,height:34})}
  globalThis.window = {setTimeout, matchMedia: () => ({matches: reduced})}
  globalThis.document = new EventTarget()
  globalThis.ResizeObserver = class {observe() {} disconnect() {}}
  globalThis.requestAnimationFrame = cb => setTimeout(cb,16)
  globalThis.cancelAnimationFrame = clearTimeout
  const dispose = attachCapsuleMotion(stage,pill,v => {warm=v},async ({width,height,measureOnly}) => {
    if (!measureOnly) sizes.push([width,height])
    return width === 344 ? [232,208] : [-232,-208]
  })
  t.after(() => {
    dispose()
    for (const name of ['window','document','ResizeObserver','requestAnimationFrame','cancelAnimationFrame']) delete globalThis[name]
  })
  const tick = async ms => { t.mock.timers.tick(ms); await Promise.resolve(); await Promise.resolve() }
  return {sizes,classes,vars,tick,emit: type => stage.dispatchEvent(new Event(type)),warm: () => warm}
}

test('short hover and drag never expand or hold the chart open', async t => {
  const {tick, emit, sizes, warm} = fixture(t)
  emit('mouseenter'); await tick(80); emit('mouseleave'); await tick(800)
  emit('mouseenter'); await tick(160); assert.equal(warm(),true)
  emit('mousedown'); await tick(800)
  assert.equal(warm(),false)
  assert.deepEqual(sizes,[[112,38]])
})

test('resize keeps the old anchor, then folds before shrinking the native window', async t => {
  const {tick, emit, sizes, classes, vars} = fixture(t)
  emit('mouseenter'); await tick(400)
  assert.equal(vars.get('--offset-x'),'232px')
  emit('mouseleave'); emit('mouseenter')
  await tick(16); await tick(16)
  assert.ok(classes.has('is-open'))
  emit('mouseleave'); await tick(800)
  assert.ok(!classes.has('is-open'))
  assert.equal(sizes.length,2)
  emit('mouseenter'); await tick(250)
  assert.ok(classes.has('is-open'))
  emit('mouseleave'); await tick(800); await tick(220)
  assert.deepEqual(sizes,[[112,38],[344,246],[112,38]])
})

test('reduced motion skips the exit delay and hiding the window cancels scheduled hovers', async t => {
  const {tick,emit,sizes} = fixture(t,true)
  emit('mouseenter'); await tick(400); await tick(16); await tick(16)
  emit('mouseleave'); await tick(800)
  assert.deepEqual(sizes.at(-1),[112,38])
  emit('mouseenter'); document.dispatchEvent(new Event('visibilitychange')); await tick(700)
  assert.equal(sizes.length,3)
})
