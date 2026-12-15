import { useLayoutEffect, useRef, useState, type ReactNode, type CSSProperties } from 'react'
import { invoke } from '@tauri-apps/api/core'

import { attachCapsuleMotion, closeDuration } from '../capsuleMotion'

// Only the two endpoints resize the native window. The chart stays at its final
// dimensions while the background, outline and content animate inside the webview.
export function CapsuleStage({ compact, children, tone, opacity }: {
  compact: ReactNode; children: ReactNode; tone: string; opacity: number
}) {
  const root = useRef<HTMLDivElement>(null)
  const label = useRef<HTMLDivElement>(null)
  const [warm, setWarm] = useState(false)

  useLayoutEffect(() => attachCapsuleMotion(root.current!, label.current!, setWarm,
    request => invoke('fit_floating', request)), [])

  return <div className="capsule-stage" ref={root}
    style={{ '--peek-opacity': opacity / 100, '--fold-time': closeDuration + 'ms' } as CSSProperties}>
    <div className="gold-peek capsule-surface" aria-hidden="true" data-tone={tone} />
    <div className="capsule-label" ref={label}>{compact}</div>
    {warm && children}
  </div>
}
