import type { MarketSnapshot } from './market'

export function reminderSummary(snapshot: Pick<MarketSnapshot,'rules'|'events'|'quotes'|'errors'>, now: number, bankId?: string) {
  const unread = snapshot.events.filter(e => !e.read && (!bankId || !e.bankId || e.bankId === bankId)).length
  const rules = snapshot.rules.filter(r => r.enabled && (!bankId || r.bankId === bankId))
  const monitoring = rules.length > 0
  const stale = rules.some(r => {
    const q = snapshot.quotes[r.bankId]
    return !q || !Number.isFinite(q.timestamp) || now-q.timestamp > 120000 || q.timestamp-now > 30000 || Boolean(snapshot.errors[r.bankId] || snapshot.errors.gateway)
  })
  const state = unread ? 'unread' : stale ? 'stale' : monitoring ? 'monitoring' : 'idle'
  const label = unread ? `${unread} 条未读提醒` : stale ? '等待有效行情' : monitoring ? '监控中' : '未设置监控'
  return { unread, monitoring, stale, state, label }
}
export type ReminderSummary = ReturnType<typeof reminderSummary>
