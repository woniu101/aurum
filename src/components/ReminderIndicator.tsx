import { Bell, TriangleAlert } from 'lucide-react'
import type { ReminderSummary } from '../reminderState'

export function UnreadBadge({ count }: { count: number }) {
  return count > 0 ? <span className="unread-badge" aria-hidden="true">{count > 99 ? '99+' : count}</span> : null
}
export function ReminderIndicator({ summary, size = 18, showLabel = false }: { summary: ReminderSummary; size?: number; showLabel?: boolean }) {
  const Icon = summary.state === 'stale' ? TriangleAlert : Bell
  return <span className="reminder-indicator" data-state={summary.state}>
    <Icon size={size} strokeWidth={1.8}/>
    <UnreadBadge count={summary.unread}/>
    {showLabel && !summary.unread && summary.state !== 'idle' && <span>{summary.label}</span>}
  </span>
}
