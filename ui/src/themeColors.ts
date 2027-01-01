import { tr } from './i18n'
import type { CSSProperties } from 'react'

export const labels = {
  signal: tr('Akzent'),
  blue: tr('Links'),
  tint: tr('Auswahl'),
  bg: tr('Hintergrund'),
  surface: tr('Karten'),
  field: tr('Felder'),
  ink: tr('Text'),
  muted: tr('Hinweise'),
  line: tr('Linien'),
  series2: tr('Reihe 2'),
  series3: tr('Reihe 3'),
  series4: tr('Reihe 4'),
  series5: tr('Reihe 5'),
}
export type Channel = keyof typeof labels
export const channels = Object.keys(labels) as Channel[]
export type Colors = Record<Channel, string>
export type Tone = 'light' | 'dark'
export type CustomTheme = { id: string; name: string; light: Colors; dark: Colors }
export const storageKey = 'customThemes.v1'
export const rgbPattern = /^#[0-9a-f]{6}$/i
function validColors(v: Colors) {
  return v && channels.every((k) => typeof v[k] === 'string' && rgbPattern.test(v[k]))
}
export function readThemes(): CustomTheme[] {
  try {
    const list = JSON.parse(localStorage.getItem(storageKey) || '[]')
    if (!Array.isArray(list)) return []
    const ids = new Set<string>()
    return list.filter((t) => {
      if (
        typeof t?.id !== 'string' ||
        !/^custom-[a-z0-9-]{1,60}$/i.test(t.id) ||
        ids.has(t.id) ||
        typeof t.name !== 'string' ||
        !t.name.trim() ||
        t.name.length > 32 ||
        !validColors(t.light) ||
        !validColors(t.dark)
      )
        return false
      ids.add(t.id)
      return true
    })
  } catch {
    return []
  }
}
export function variables(colors: Colors) {
  return Object.fromEntries(channels.map((k) => ['--' + k, colors[k]])) as CSSProperties
}

// Read the same CSS as the preset cards, including the inactive variant.
export function presetColors(id: string, tone: Tone) {
  const node = document.createElement('span')
  node.hidden = true
  node.dataset.palette = id
  node.dataset.tone = tone
  document.body.append(node)
  try {
    const css = getComputedStyle(node)
    return Object.fromEntries(
      channels.map((k) => {
        const raw = css.getPropertyValue('--' + k).trim()
        return [k, raw.replace(/^#(.)(.)(.)$/, '#$1$1$2$2$3$3')]
      }),
    ) as Colors
  } finally {
    node.remove()
  }
}

function rgb(value: string) {
  return [1, 3, 5].map((i) => parseInt(value.slice(i, i + 2), 16) / 255)
}
export function contrast(a: string, b: string) {
  function luminance(value: string) {
    const [r, g, b] = rgb(value).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
    return 0.05 + 0.2126 * r + 0.7152 * g + 0.0722 * b
  }
  const ratio = luminance(a) / luminance(b)
  return Math.max(ratio, 1 / ratio)
}

export function toHSV(value: string) {
  const [r, g, b] = rgb(value)
  const v = Math.max(r, g, b)
  const delta = v - Math.min(r, g, b)
  const h = delta === 0 ? 0 : v === r ? (g - b) / delta : v === g ? (b - r) / delta + 2 : (r - g) / delta + 4
  return { h: (h * 60 + 360) % 360, s: v ? delta / v : 0, v }
}
export function toHex({ h, s, v }: ReturnType<typeof toHSV>) {
  return (
    '#' +
    [5, 3, 1]
      .map((n) => {
        const k = (n + h / 60) % 6
        const c = v * (1 - s * Math.max(0, Math.min(k, 4 - k, 1)))
        return Math.round(c * 255)
          .toString(16)
          .padStart(2, '0')
      })
      .join('')
  )
}
