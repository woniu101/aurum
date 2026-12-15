export const closeDuration = 190
const showDelay = 400, hideDelay = 800

type Resize = (request: { width: number; height: number; measureOnly: boolean }) => Promise<[number, number]>

export function attachCapsuleMotion(stage: HTMLElement, pill: HTMLElement,
                                    setWarm: (value: boolean) => void, resize: Resize) {
  let phase: 'small' | 'opening' | 'open' | 'closing' = 'small'
  let revision = 0, delay = 0, frame = 0, finish = 0, warmup = 0
  let lastSize = ''
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)')
  function fit(box: HTMLElement, measureOnly = false) {
    const { width, height } = box.getBoundingClientRect()
    const dims = { width: Math.ceil(width) + 4, height: Math.ceil(height) + 4 }
    if (!measureOnly) lastSize = dims.width + ':' + dims.height
    return resize({ ...dims, measureOnly })
  }
  function position(x: number, y: number) {
    stage.style.setProperty('--offset-x', Math.max(0,x) + 'px')
    stage.style.setProperty('--offset-y', Math.max(0,y) + 'px')
  }
  function measure() {
    const rect = pill.getBoundingClientRect()
    stage.style.setProperty('--pill-w', rect.width + 'px')
    stage.style.setProperty('--pill-h', rect.height + 'px')
    if (phase !== 'small' && phase !== 'open') return
    const box = phase === 'open' ? stage : pill
    const {width,height} = box.getBoundingClientRect()
    if (lastSize !== (Math.ceil(width)+4) + ':' + (Math.ceil(height)+4)) {
      void fit(box).catch(error => { lastSize = ''; console.error('capsule sizing', error) })
    }
  }
  function stopTimers() {
    clearTimeout(delay)
    clearTimeout(warmup)
    clearTimeout(finish)
    cancelAnimationFrame(frame)
  }
  function reset() {
    revision++
    stopTimers()
    phase = 'small'
    stage.classList.remove('is-open', 'is-moving')
    setWarm(false)
    measure()
  }
  async function open() {
    if (phase !== 'small') return
    if (!stage.querySelector('.capsule-expanded')) {
      delay = window.setTimeout(open, 32)
      return
    }
    const id = ++revision
    phase = 'opening'
    try {
      // Pre-position the label before Windows changes the client rectangle.
      const [x,y] = await fit(stage,true)
      if (id !== revision) return
      position(x,y)
      const actual = await fit(stage)
      if (id !== revision) return
      position(...actual)
      frame = requestAnimationFrame(() => {
        frame = requestAnimationFrame(() => {
          if (id !== revision) return
          phase = 'open'
          stage.classList.add('is-moving','is-open')
          measure()
        })
      })
    } catch (error) {
      if (id === revision) reset()
      console.error('capsule expansion', error)
    }
  }
  async function close() {
    if (phase !== 'open' || reduced.matches) { reset(); return }
    const id = ++revision
    phase = 'closing'
    try {
      // Recalculate after dragging the expanded panel or changing monitors.
      const [x,y] = await fit(pill,true)
      if (id !== revision) return
      position(-x,-y)
      stage.classList.remove('is-open')
      finish = window.setTimeout(reset, closeDuration + 20)
    } catch (error) {
      if (id === revision) reset()
      console.error('capsule collapse', error)
    }
  }
  function enter() {
    // Resizing may briefly leave and re-enter the window. Preserve an in-flight reveal.
    if (phase === 'opening') { clearTimeout(delay); return }
    stopTimers()
    if (phase === 'closing') {
      revision++
      phase = 'open'
      stage.classList.add('is-open')
      measure()
    } else if (phase === 'small') {
      // Initialize ECharts during the dwell time, only for intentional hovers.
      warmup = window.setTimeout(() => setWarm(true), 120)
      delay = window.setTimeout(open, showDelay)
    }
  }
  function leave() {
    clearTimeout(warmup)
    clearTimeout(delay)
    if (phase === 'small') setWarm(false)
    else if (phase !== 'closing') delay = window.setTimeout(close, hideDelay)
  }
  function cancelDwell() {
    if (phase === 'small') { clearTimeout(delay); clearTimeout(warmup); setWarm(false) }
  }
  const observer = new ResizeObserver(measure)
  observer.observe(pill)
  observer.observe(stage)
  stage.addEventListener('mouseenter', enter)
  stage.addEventListener('mouseleave', leave)
  stage.addEventListener('mousedown', cancelDwell, true)
  document.addEventListener('visibilitychange', reset)
  measure()
  return () => {
    revision++
    stopTimers()
    observer.disconnect()
    stage.removeEventListener('mouseenter', enter)
    stage.removeEventListener('mouseleave', leave)
    stage.removeEventListener('mousedown', cancelDwell, true)
    document.removeEventListener('visibilitychange', reset)
  }
}
