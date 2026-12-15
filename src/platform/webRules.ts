import type { AlertRule } from '../data'
import type { Quote } from '../market'
export type RuleMemory = Record<string, { inside: boolean; source: number; fired: number; completed: boolean }>
export function validateRules(rules: AlertRule[]) {
  const banks = ['cgb','czb','cib','cmbc','cncb','icbc'], ids = new Set<string>()
  if (!Array.isArray(rules) || rules.length > 200) throw Error('最多支持 200 条提醒')
  for (const r of rules) {
    if (!r.id || r.id.length > 100 || ids.has(r.id) || !banks.includes(r.bankId) || !['buy','sell'].includes(r.side) || !['above','below'].includes(r.direction) || !Number.isFinite(r.value) || r.value < .01 || r.value > 100000) throw Error('提醒规则参数无效')
    ids.add(r.id)
  }
}
export function reconcileMemory(memory: RuleMemory, old: AlertRule[], next: AlertRule[]) {
  for (const id of Object.keys(memory)) if (!next.some(r => r.id === id && old.some(p => p.id === r.id && p.bankId === r.bankId && p.side === r.side && p.direction === r.direction && p.value === r.value && p.enabled === r.enabled))) delete memory[id]
}
export function checkRule(rule: AlertRule, quote: Quote, memory: RuleMemory, now: number, baseline = false) {
  if (!Number.isFinite(quote.timestamp) || !Number.isFinite(quote[rule.side]) || quote[rule.side] <= 0) return false
  if (!rule.enabled || rule.bankId !== quote.bankId || now - quote.timestamp > 120000 || quote.timestamp - now > 30000) return false
  const inside = rule.direction === 'below' ? Math.round(quote[rule.side] * 100) <= Math.round(rule.value * 100) : Math.round(quote[rule.side] * 100) >= Math.round(rule.value * 100)
  const previous = memory[rule.id]
  if (previous?.completed || (previous && quote.timestamp <= previous.source)) return false
  const fire = !baseline && inside && (!previous ? rule.immediate === true : !previous.inside) && (!previous?.fired || now - previous.fired >= 60000)
  memory[rule.id] = { inside, source: quote.timestamp, fired: fire ? now : previous?.fired ?? 0, completed: fire && rule.oneShot === true }
  return fire
}
