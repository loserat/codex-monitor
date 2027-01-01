import { tr, locale } from './i18n'
import { useRef, useCallback, useEffect, useLayoutEffect, useState, type KeyboardEvent } from 'react'
import { Check, Pencil, Plus, Monitor, Moon, Sun } from 'lucide-react'
import { Choices } from './Choices'

import {
  channels,
  readThemes,
  storageKey,
  variables,
  type CustomTheme,
  type Tone,
  type Colors,
} from './themeColors'

const palettes = {
  classic: tr('Klassik'),
  cobalt: tr('Kobalt'),
  iris: tr('Iris'),
  copper: tr('Kupfer'),
  forest: tr('Wald'),
  graphite: tr('Graphit'),
}
type Palette = keyof typeof palettes
const ids = Object.keys(palettes) as Palette[]
const system = window.matchMedia('(prefers-color-scheme: dark)')
function readMode() {
  const value = localStorage.getItem('theme')
  return value === 'light' || value === 'dark' ? value : 'system'
}
type Paint = { tone: Tone; colors?: Colors }
function paint({ tone, colors }: Paint) {
  const root = document.documentElement
  root.dataset.tone = tone
  for (const key of channels) {
    if (colors) root.style.setProperty('--' + key, colors[key])
    else root.style.removeProperty('--' + key)
  }
  const meta = document.querySelector<HTMLMetaElement>('meta[name=theme-color]')
  if (meta) meta.content = getComputedStyle(root).getPropertyValue('--bg').trim()
}

export function useAppearance(editTheme: (id?: string) => void) {
  const [mode, setMode] = useState<string>(readMode)
  const [custom, setCustom] = useState(readThemes)
  const [selected, setSelected] = useState(() => localStorage.getItem('palette') || 'classic')
  const current = custom.find((t) => t.id === selected)
  const palette = current?.id ?? (ids.includes(selected as Palette) ? selected : 'classic')
  const [systemDark, setSystemDark] = useState(system.matches)
  const tone: Tone = mode === 'system' ? (systemDark ? 'dark' : 'light') : mode === 'dark' ? 'dark' : 'light'
  const colors = current?.[tone]
  const saved = useRef<Paint>({ tone, colors })
  const previewing = useRef(false)
  // Keep dragging local to the editor. The dashboard only needs its CSS variables.
  const preview = useCallback((draft?: Paint) => {
    previewing.current = !!draft
    paint(draft ?? saved.current)
  }, [])
  useEffect(() => {
    const onMode = () => setSystemDark(system.matches)
    const sync = (e: StorageEvent) => {
      if (e.key === 'theme' || e.key === null) setMode(readMode())
      if (e.key === 'palette' || e.key === null) setSelected(localStorage.getItem('palette') || 'classic')
      if (e.key === storageKey || e.key === null) setCustom(readThemes())
    }
    system.addEventListener('change', onMode)
    window.addEventListener('storage', sync)
    return () => {
      system.removeEventListener('change', onMode)
      window.removeEventListener('storage', sync)
    }
  }, [])
  useLayoutEffect(() => {
    const root = document.documentElement
    root.dataset.theme = mode
    root.dataset.palette = palette
    saved.current = { tone, colors }
    if (!previewing.current) paint(saved.current)
  }, [mode, palette, tone, colors])

  function changePalette(next: string) {
    localStorage.setItem('palette', next)
    setSelected(next)
  }
  function commit(original: CustomTheme | undefined, next: CustomTheme | null) {
    const latest = readThemes()
    if (original && JSON.stringify(original) !== JSON.stringify(latest.find((t) => t.id === original.id)))
      return tr('In einem anderen Tab geändert. Öffne das Theme erneut.')
    const others = latest.filter((t) => t.id !== original?.id)
    if (
      next &&
      [...Object.values(palettes), ...others.map((t) => t.name)].some(
        (n) => n.toLocaleLowerCase(locale) === next.name.toLocaleLowerCase(locale),
      )
    )
      return tr('Dieser Name ist bereits vergeben.')
    const list = !next
      ? others
      : original
        ? latest.map((t) => (t.id === next.id ? next : t))
        : [...others, next]
    try {
      localStorage.setItem(storageKey, JSON.stringify(list))
      setCustom(list)
      if (next) changePalette(next.id)
      else if (original?.id === palette) changePalette('classic')
    } catch {
      return tr('Der Browser konnte die Auswahl nicht speichern.')
    }
    return ''
  }
  return {
    palette,
    mode,
    tone,
    custom,
    current,
    editTheme,
    preview,
    commit,
    changePalette,
    name: current?.name ?? palettes[palette as Palette],
    changeMode(next: string) {
      localStorage.setItem('theme', next)
      setMode(next)
    },
  }
}
export type Appearance = ReturnType<typeof useAppearance>

// A miniature of the dashboard, using the same color variables as its charts.
export function Sample() {
  return (
    <svg viewBox="0 0 220 96" className="theme-sample" aria-hidden="true">
      <rect width="220" height="96" fill="var(--bg)" />
      <rect width="36" height="96" fill="var(--surface)" />
      <path d="M36 0v96" stroke="var(--line)" />
      <rect x="7" y="10" width="22" height="5" rx="2.5" fill="var(--ink)" />
      <rect x="4" y="24" width="28" height="11" rx="3" fill="var(--tint)" />
      <path d="M10 29.5h15" stroke="var(--blue)" strokeWidth="3" strokeLinecap="round" />
      <path d="M10 44h14m-14 12h10m-10 12h14" stroke="var(--line)" strokeWidth="3" strokeLinecap="round" />
      <g fill="var(--surface)" stroke="var(--line)" strokeWidth=".7">
        <rect x="45" y="9" width="166" height="32" rx="5" />
        <rect x="45" y="48" width="100" height="40" rx="5" />
        <rect x="152" y="48" width="59" height="40" rx="5" />
      </g>
      <path d="M55 19h26" stroke="var(--ink)" strokeWidth="4" strokeLinecap="round" />
      <path d="M55 30h59" stroke="var(--field)" strokeWidth="5" strokeLinecap="round" />
      <path d="M55 30h37" stroke="var(--signal)" strokeWidth="5" strokeLinecap="round" />
      <path d="M127 32l11-6 10 2 14-9 10 3 12-6 11 2 7-4v20h-75Z" fill="var(--tint)" />
      <path
        d="M127 32l11-6 10 2 14-9 10 3 12-6 11 2 7-4"
        stroke="var(--signal)"
        strokeWidth="2"
        strokeLinejoin="round"
        fill="none"
      />
      {[8, 13, 19, 15, 12, 22, 17, 26, 21, 15, 18, 24, 16, 20].map((h, i) => (
        <rect
          key={i}
          x={54 + i * 6}
          y={81 - h}
          width="4"
          height={h}
          rx="1"
          fill="var(--signal)"
          opacity={i < 4 ? 0.45 : 1}
        />
      ))}
      <g fill="none" strokeWidth="5" transform="rotate(-90 173 68)">
        <circle cx="173" cy="68" r="11" stroke="var(--signal)" pathLength="100" strokeDasharray="56 100" />
        <circle
          cx="173"
          cy="68"
          r="11"
          stroke="var(--series2)"
          pathLength="100"
          strokeDasharray="24 100"
          strokeDashoffset="-59"
        />
        <circle
          cx="173"
          cy="68"
          r="11"
          stroke="var(--series3)"
          pathLength="100"
          strokeDasharray="12 100"
          strokeDashoffset="-86"
        />
      </g>
      <g strokeWidth="3" strokeLinecap="round">
        <path d="M193 62h10" stroke="var(--signal)" />
        <path d="M193 68h7" stroke="var(--series2)" />
        <path d="M193 74h5" stroke="var(--series3)" />
      </g>
    </svg>
  )
}

export function ThemeGallery({ appearance, close }: { appearance: Appearance; close?: () => void }) {
  const { mode, tone, palette, changeMode, changePalette } = appearance
  function move(e: KeyboardEvent<HTMLButtonElement>, index: number) {
    const group = e.currentTarget.closest('.theme-cards')!
    const cards = group.querySelectorAll<HTMLButtonElement>('.theme-card')
    const columns = getComputedStyle(group).gridTemplateColumns.split(' ').length
    const next = {
      ArrowLeft: index - 1,
      ArrowRight: index + 1,
      ArrowUp: index - columns,
      ArrowDown: index + columns,
      Home: 0,
      End: cards.length - 1,
    }[e.key]
    if (next === undefined) return
    e.preventDefault()
    const target = cards[next]
    target?.focus()
  }
  return (
    <div className="theme-gallery">
      <div className="theme-top">
        <button type="button" className="theme-new" onClick={() => appearance.editTheme()}>
          <Plus />
          {tr('Eigenes Theme')}
        </button>
        <Choices
          label={tr('Darstellung')}
          value={mode}
          options={[
            ['system', 'System', <Monitor size={15} />],
            ['light', tr('Hell'), <Sun size={15} />],
            ['dark', tr('Dunkel'), <Moon size={15} />],
          ]}
          onChange={changeMode}
        />
      </div>
      <div role="group" aria-label="Themes" className="theme-cards">
        {appearance.custom.map((item, index) => (
          <div className="theme-own" data-palette="classic" data-tone={tone} key={item.id}>
            <button
              type="button"
              className="theme-card"
              title={item.name}
              data-palette={item.id}
              aria-pressed={palette === item.id}
              onKeyDown={(e) => move(e, index)}
              onClick={() => {
                changePalette(item.id)
                close?.()
              }}
            >
              <span style={variables(item[tone])}>
                <Sample />
              </span>
              <span className="theme-caption">
                <span>{item.name}</span>
                {palette === item.id && <Check size={16} />}
              </span>
            </button>
            <button
              type="button"
              className="theme-edit"
              aria-label={item.name + tr(' bearbeiten')}
              title={tr('Theme bearbeiten')}
              onClick={() => appearance.editTheme(item.id)}
            >
              <Pencil />
            </button>
          </div>
        ))}
        {ids.map((id, index) => (
          <button
            type="button"
            className="theme-card"
            key={id}
            data-palette={id}
            data-tone={tone}
            aria-pressed={palette === id}
            onKeyDown={(e) => move(e, index + appearance.custom.length)}
            onClick={() => {
              changePalette(id)
              close?.()
            }}
          >
            <Sample />
            <span className="theme-caption">
              <span>{palettes[id]}</span>
              {palette === id ? (
                <Check aria-hidden="true" size={16} />
              ) : (
                <span className="theme-dots" aria-hidden="true">
                  <i />
                  <i />
                  <i />
                </span>
              )}
            </span>
          </button>
        ))}
      </div>
    </div>
  )
}
