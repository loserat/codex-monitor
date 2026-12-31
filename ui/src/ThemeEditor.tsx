import { useLayoutEffect, useRef, useState, type PointerEvent } from 'react'
import { Moon, Sun, Trash2, Undo2, X, Check, TriangleAlert } from 'lucide-react'
import { Choices } from './Choices'
import { Sample, type Appearance } from './Themes'
import {
  channels,
  labels,
  variables,
  presetColors,
  contrast,
  toHSV,
  toHex,
  rgbPattern,
  type Channel,
  type Tone,
} from './themeColors'

function Picker({
  color,
  change,
  original,
  label,
}: {
  color: string
  change: (v: string) => void
  original: string
  label: string
}) {
  // Remember hue even when saturation or brightness reaches zero.
  const [hsv, setHSV] = useState(() => toHSV(color))
  const [text, setText] = useState(color.toUpperCase())
  const { h, s, v } = hsv
  function update(patch: Partial<typeof hsv>) {
    const next = { ...hsv, ...patch }
    setHSV(next)
    const hex = toHex(next)
    change(hex)
    setText(hex.toUpperCase())
  }
  function position(e: PointerEvent<HTMLDivElement>) {
    const rect = e.currentTarget.getBoundingClientRect()
    update({ s: clamp((e.clientX - rect.x) / rect.width), v: clamp(1 - (e.clientY - rect.y) / rect.height) })
  }
  function clamp(n: number) {
    return Math.min(1, Math.max(0, n))
  }
  function enter(value: string) {
    setText(value)
    const hex = value.startsWith('#') ? value : '#' + value
    if (rgbPattern.test(hex)) {
      change(hex.toLowerCase())
      setHSV(toHSV(hex))
    }
  }
  return (
    <div className="theme-picker">
      <div className="picker-label">
        <strong>{label}</strong>
        <label className="hex-box">
          <i style={{ background: color }} />
          <input
            aria-label="Hex-Farbe"
            value={text}
            aria-invalid={!/^#?[0-9a-f]{6}$/i.test(text)}
            title="Sechs Hex-Ziffern, z. B. #236ACE"
            spellCheck={false}
            autoComplete="off"
            maxLength={7}
            onChange={(e) => enter(e.target.value)}
            onBlur={() => setText(color.toUpperCase())}
            onKeyDown={(e) => {
              if (e.key === 'Enter') e.currentTarget.blur()
            }}
          />
        </label>
        <button
          className="icon"
          aria-label="Farbe zurücksetzen"
          title="Farbe zurücksetzen"
          disabled={color === original}
          onClick={() => enter(original.toUpperCase())}
        >
          <Undo2 />
        </button>
      </div>
      <div
        className="color-pad"
        role="group"
        aria-label="Sättigung und Helligkeit mit den Pfeiltasten ändern"
        tabIndex={0}
        style={{ backgroundColor: 'hsl(' + h + ' 100% 50%)' }}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId)
          position(e)
        }}
        onPointerMove={(e) => {
          if (e.currentTarget.hasPointerCapture(e.pointerId)) position(e)
        }}
        onKeyDown={(e) => {
          const step = e.shiftKey ? 0.1 : 0.01
          const delta = {
            ArrowLeft: { s: clamp(s - step) },
            ArrowRight: { s: clamp(s + step) },
            ArrowDown: { v: clamp(v - step) },
            ArrowUp: { v: clamp(v + step) },
          }[e.key]
          if (delta) {
            e.preventDefault()
            update(delta)
          }
        }}
      >
        <i style={{ left: s * 100 + '%', top: (1 - v) * 100 + '%', background: color }} />
      </div>
      <input
        type="range"
        min="0"
        max="360"
        value={Math.round(h)}
        aria-label="Farbton"
        className="color-hue"
        onChange={(e) => update({ h: e.target.valueAsNumber })}
      />
    </div>
  )
}

export function ThemeEditor({
  appearance,
  editId,
  close,
}: {
  appearance: Appearance
  editId?: string
  close: () => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const { preview } = appearance
  const [original] = useState(() => appearance.custom.find((t) => t.id === editId))
  const [base] = useState(() => {
    const source = original ?? appearance.current
    return {
      id: original?.id ?? 'custom-' + crypto.randomUUID(),
      name: original?.name ?? '',
      light: source?.light ?? presetColors(appearance.palette, 'light'),
      dark: source?.dark ?? presetColors(appearance.palette, 'dark'),
    }
  })
  const [draft, setDraft] = useState(base)
  const [tone, setTone] = useState<Tone>(appearance.tone)
  const [key, select] = useState<Channel>('signal')
  const [confirm, ask] = useState(false)
  const [error, warn] = useState('')
  const colors = draft[tone]
  useLayoutEffect(() => {
    const el = dialog.current!
    el.showModal()
    return () => {
      el.close()
      preview()
    }
  }, [preview])
  useLayoutEffect(() => preview({ tone, colors }), [tone, colors, preview])

  function finish(remove: boolean) {
    const message = appearance.commit(original, remove ? null : { ...draft, name: draft.name.trim() })
    if (message) {
      warn(message)
      ask(false)
    } else close()
  }
  const foreground =
    ['muted', 'blue', 'signal', 'line'].includes(key) || key.startsWith('series') ? key : 'ink'
  const background = ['field', 'bg', 'tint'].includes(key) ? key : 'surface'
  const ratio = contrast(colors[foreground], colors[background])
  const low = ratio < (['ink', 'muted', 'blue'].includes(foreground) ? 4.5 : 3)
  const pair = labels[foreground] + ' auf ' + labels[background]
  function swatch(channel: Channel) {
    return (
      <button
        type="button"
        key={channel}
        data-color={channel}
        aria-pressed={key === channel}
        title={labels[channel] + ' · ' + colors[channel].toUpperCase()}
        onClick={() => select(channel)}
      >
        <i style={{ background: colors[channel] }} />
        {labels[channel]}
      </button>
    )
  }
  return (
    <dialog
      ref={dialog}
      className="theme-editor"
      data-palette="classic"
      data-tone={tone}
      aria-label="Theme bearbeiten"
      onCancel={(e) => {
        e.preventDefault()
        if (confirm) ask(false)
        else close()
      }}
    >
      <div className="editor-head">
        <div className="editor-title">
          <h2>{original ? 'Theme bearbeiten' : 'Eigenes Theme'}</h2>
          <button className="icon" aria-label="Verwerfen" onClick={close}>
            <X />
          </button>
        </div>
        <div className="editor-variant">
          <input
            placeholder="Theme benennen"
            aria-label="Theme-Name"
            maxLength={32}
            autoComplete="off"
            value={draft.name}
            onChange={(e) => {
              warn('')
              setDraft({ ...draft, name: e.target.value })
            }}
          />
          <Choices
            label="Variante bearbeiten"
            options={[
              ['light', 'Hell', <Sun />],
              ['dark', 'Dunkel', <Moon />],
            ]}
            value={tone}
            onChange={(v) => setTone(v as Tone)}
          />
        </div>
        <div className="editor-preview" style={variables(colors)}>
          <Sample />
          <div>
            <strong>Übersicht</strong>
            <span>Live-Vorschau</span>
            <div>
              {channels
                .filter((c) => c === 'signal' || c.startsWith('series'))
                .map((c) => (
                  <i key={c} style={{ background: colors[c] }} />
                ))}
            </div>
          </div>
        </div>
      </div>
      <div className="editor-body">
        <div className="color-group" role="group" aria-label="Oberfläche">
          {channels.slice(0, 9).map(swatch)}
        </div>
        <div className="color-group series-swatches" role="group" aria-label="Weitere Diagrammfarben">
          {channels.slice(9).map(swatch)}
        </div>
        <Picker
          key={tone + key}
          color={colors[key]}
          original={base[tone][key]}
          label={labels[key]}
          change={(value) => setDraft({ ...draft, [tone]: { ...colors, [key]: value } })}
        />
        <div className="contrast-readout" data-low={low}>
          {low ? <TriangleAlert size={16} /> : <Check size={16} />}
          {low ? 'Wenig Kontrast · ' + pair : pair}
          <b>{ratio.toFixed(1).replace('.', ',')} : 1</b>
        </div>
      </div>
      <div className="editor-foot">
        {error && <p role="alert">{error}</p>}
        {!error && !confirm && tone !== appearance.tone && (
          <p>Nach dem Speichern ist „{appearance.tone === 'light' ? 'Hell' : 'Dunkel'}“ aktiv.</p>
        )}
        {confirm ? (
          <>
            <p>„{original?.name}“ wirklich löschen?</p>
            <div>
              <button onClick={() => ask(false)}>Zurück</button>
              <button className="remove-theme" onClick={() => finish(true)}>
                Theme löschen
              </button>
            </div>
          </>
        ) : (
          <div>
            {original && (
              <button
                className="icon remove-theme"
                title="Theme löschen"
                aria-label="Theme löschen"
                onClick={() => ask(true)}
              >
                <Trash2 />
              </button>
            )}
            <button onClick={close}>Abbrechen</button>
            <button className="primary" disabled={!draft.name.trim()} onClick={() => finish(false)}>
              <Check />
              Speichern
            </button>
          </div>
        )}
      </div>
    </dialog>
  )
}
