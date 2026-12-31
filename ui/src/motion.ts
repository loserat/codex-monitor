// The OS preference always wins. The local switch can also opt out on just this device.
const system = window.matchMedia('(prefers-reduced-motion: reduce)')
export const motionAllowed = () => !system.matches && document.documentElement.dataset.motion !== 'off'
export function setMotion(enabled: boolean) {
  document.documentElement.dataset.motion = enabled ? 'system' : 'off'
  localStorage.setItem('motion', enabled ? 'system' : 'off')
}
document.documentElement.dataset.motion = localStorage.getItem('motion') === 'off' ? 'off' : 'system'

// A stable React ref keeps refreshes, focus changes and countdown ticks from replaying a chart.
export function revealChart(node: Element | null) {
  if (!node || !motionAllowed() || !('IntersectionObserver' in window)) return
  const observer = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return
    node.setAttribute('data-reveal', 'ready')
    observer.disconnect()
  })
  node.setAttribute('data-reveal', 'waiting')
  observer.observe(node)
  return () => observer.disconnect()
}
