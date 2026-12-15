import { BANKS, money } from './data'
import type { AlertRule } from './data'
import type { AlertEvent } from './market'

export function alertState(rule: AlertRule, events: AlertEvent[], now: number) {
  if (!rule.enabled) return rule.oneShot && rule.triggered ? '已完成' : '已暂停'
  const bank = BANKS.find(b => b.id === rule.bankId)
  if (!bank?.timestamp || now - bank.timestamp > 120000 || bank.timestamp - now > 30000 || bank.error) return '等待有效行情'
  const recent = events.slice().reverse().find(e => e.ruleId === rule.id)
  if (recent && now - recent.time < 60000) return '冷却中'
  const price = Math.round(bank[rule.side]*100), target=Math.round(rule.value*100)
  const hit = rule.direction === 'below' ? price <= target : price >= target
  return hit ? '条件已满足' : '监控中'
}
export function alertDistance(rule: AlertRule) {
  const bank = BANKS.find(b => b.id === rule.bankId)
  if (!bank?.timestamp || bank.error || !Number.isFinite(bank[rule.side]) || Date.now()-bank.timestamp>120000 || bank.timestamp-Date.now()>30000) return '等待有效报价'
  const price = Math.round(bank[rule.side]*100)/100, hit = rule.direction === 'below' ? price <= rule.value : price >= rule.value
  return hit ? '当前已满足目标条件' : `距目标 ${money(Math.abs(price - rule.value))} 元/克`
}
