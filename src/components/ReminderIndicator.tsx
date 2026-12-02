import type { CSSProperties } from 'react'
import type { ReminderSummary } from '../reminderState'
import { BELL_BODY, BELL_CLAPPER, unreadLabel } from '../reminderGlyph'

export function ReminderBell({unread=false,size=22}:{unread?:boolean;size?:number}) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={BELL_BODY} fill={unread?'currentColor':'none'}/><path d={BELL_CLAPPER}/></svg>
}
export function ReminderIndicator({ summary, size = 22, showLabel = false }: { summary: ReminderSummary; size?: number; showLabel?: boolean }) {
  return <span className="reminder-indicator" data-state={summary.unread ? 'unread' : summary.monitoring ? 'monitoring' : 'idle'}>
    <span className="reminder-symbol" style={{'--bell-size':`${size}px`} as CSSProperties} aria-hidden="true">
      <ReminderBell size={size} unread={summary.unread>0}/>
      {summary.unread>0&&<span className="reminder-counter" data-wide={summary.unread>9}>{unreadLabel(summary.unread)}</span>}
    </span>
    {showLabel && !summary.unread && summary.state !== 'idle' && <span>{summary.label}</span>}
  </span>
}
