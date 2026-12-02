import { useEffect } from 'react'

export function useScrollHints() {
  useEffect(() => {
    let timer = 0
    const root = document.documentElement
    const scroll = () => { root.classList.add('scroll-active'); clearTimeout(timer); timer = window.setTimeout(() => root.classList.remove('scroll-active'), 900) }
    const pointer = (event: PointerEvent) => root.classList.toggle('scroll-edge', event.clientX >= window.innerWidth - 14)
    document.addEventListener('scroll', scroll, true)
    document.addEventListener('pointermove', pointer, { passive: true })
    return () => { clearTimeout(timer); document.removeEventListener('scroll', scroll, true); document.removeEventListener('pointermove', pointer); root.classList.remove('scroll-active', 'scroll-edge') }
  }, [])
}
