import assert from 'node:assert/strict'

const base = process.env.AURUM_API_URL
if (!base) throw Error('Set AURUM_API_URL to the deployed HTTPS service root')
assert.equal(new URL(base).protocol, 'https:')
const origin = process.env.AURUM_PAGE_ORIGIN || 'https://woniu101.github.io'
const routes = ['/health','/api/quotes','/api/trend?bank=cgb&side=buy','/api/five?bank=cgb','/api/history?bank=cgb']
const checks = await Promise.allSettled(routes.map(async path => {
  const response = await fetch(base + path, { headers: { Origin: origin }, signal: AbortSignal.timeout(45000) })
  const body = await response.json()
  assert.equal(response.status, 200, `${path}: ${JSON.stringify(body)}`)
  assert.equal(response.headers.get('access-control-allow-origin'), origin, `${path}: CORS`)
  if (path === '/health') assert.equal(body.ok, true)
  if (path === '/api/quotes') {
    assert.deepEqual(Object.keys(body.quotes).sort(), ['cgb','cib','cmbc','cncb','czb','icbc'])
    for (const [bank, q] of Object.entries(body.quotes)) {
      assert.equal(q.bankId, bank)
      for (const key of ['buy','sell','previous','sellPrevious']) assert.ok(Number.isFinite(q[key]) && q[key] > 0)
      assert.ok(Number.isFinite(q.timestamp) && q.timestamp <= Date.now()+30000)
    }
  }
  if (path.startsWith('/api/trend') || path.startsWith('/api/five')) assert.ok(body.points?.length > 0)
  if (path.startsWith('/api/history')) assert.ok(body.bars?.length > 0)
  return { path, status: response.status, count: body.quotes ? Object.keys(body.quotes).length : body.points?.length ?? body.bars?.length, version: body.version }
}))
for (let i=0; i<checks.length; i++) {
  const check=checks[i]
  if (check.status==='fulfilled') console.log(JSON.stringify(check.value))
  else { console.error(routes[i], check.reason?.cause?.message || String(check.reason)); process.exitCode=1 }
}
try {
  const denied=await fetch(base+'/api/quotes',{headers:{Origin:'https://unapproved.example'},signal:AbortSignal.timeout(15000)})
  assert.equal(denied.status,403)
  console.log('Unapproved browser origin rejected: 403')
} catch (error) { console.error(error.cause?.message || String(error)); process.exitCode=1 }
