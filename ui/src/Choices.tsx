import { tr, locale } from './i18n'
import { useState, type ReactNode, type KeyboardEvent } from 'react'

type Option = readonly [string, string, ReactNode?] | readonly string[]
type ValueProps = {
  label: string
  name?: string
  value?: string
  defaultValue?: string
  onChange?: (next: string) => void
  disabled?: boolean
  className?: string
}

function useValue({ value, defaultValue, onChange }: ValueProps, fallback = '') {
  const [local, update] = useState(defaultValue ?? fallback)
  return [
    value ?? local,
    (next: string) => {
      if (value === undefined) update(next)
      onChange?.(next)
    },
  ] as const
}

export function Choices(props: ValueProps & { options: readonly Option[]; searchable?: boolean }) {
  const { options, label, name, disabled, className = '', searchable } = props
  const [selected, choose] = useValue(props, options[0]?.[0])
  const [query, search] = useState('')
  const hasSearch = searchable && options.length > 8
  const filter = hasSearch ? query.trim().toLocaleLowerCase(locale) : ''
  const visible = filter
    ? options.filter(([, text]) => text.toLocaleLowerCase(locale).includes(filter))
    : options
  const stop = visible.some(([id]) => id === selected) ? selected : visible[0]?.[0]
  function move(e: KeyboardEvent<HTMLButtonElement>, index: number) {
    const n = visible.length
    const next = {
      ArrowRight: (index + 1) % n,
      ArrowDown: (index + 1) % n,
      ArrowLeft: (index + n - 1) % n,
      ArrowUp: (index + n - 1) % n,
      Home: 0,
      End: n - 1,
    }[e.key]
    if (next == null) return
    e.preventDefault()
    const buttons = e.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('button.choice')
    buttons?.[next]?.focus()
    choose(visible[next][0])
  }
  return (
    <div
      className={'choices ' + className}
      role="group"
      aria-label={label}
      aria-disabled={disabled || undefined}
      data-value={selected}
      data-search={hasSearch || undefined}
    >
      {name && <input type="hidden" name={name} value={selected} disabled={disabled} />}
      {hasSearch && (
        <input
          className="choice-search"
          type="search"
          autoComplete="off"
          disabled={disabled}
          aria-label={tr('Optionen filtern')}
          placeholder={tr('Filtern …')}
          value={query}
          onChange={(e) => search(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault()
              if (visible.length === 1) {
                choose(visible[0][0])
                search('')
              }
            }
          }}
        />
      )}
      {visible.map(([id, text, icon], index) => (
        <button
          type="button"
          className="choice"
          key={id}
          disabled={disabled}
          data-value={id}
          aria-pressed={id === selected}
          title={text}
          aria-label={text}
          tabIndex={stop === id ? 0 : -1}
          onKeyDown={(e) => move(e, index)}
          onClick={() => {
            choose(id)
            search('')
          }}
        >
          {icon}
          <span>{text}</span>
        </button>
      ))}
      {!visible.length && <small>{tr('Keine Treffer')}</small>}
    </div>
  )
}

export function Suggest(props: ValueProps & { options: string[]; required?: boolean; placeholder?: string }) {
  const { label, name, options, placeholder, disabled, required, className = '' } = props
  const [value, choose] = useValue(props)
  const term = value.trim().toLocaleLowerCase(locale)
  const matches = options.filter((v) => v !== value && v.toLocaleLowerCase(locale).includes(term))
  return (
    <div className={'suggest ' + className}>
      <label>
        {!placeholder && label}
        <input
          type="text"
          name={name}
          disabled={disabled}
          required={required}
          placeholder={placeholder}
          aria-label={label}
          autoComplete="off"
          value={value}
          onChange={(e) => choose(e.target.value)}
        />
      </label>
      {!!matches.length && (
        <div className="suggest-links" role="group" aria-label={tr('Vorschläge für ') + label}>
          {matches.slice(0, 4).map((v) => (
            <button type="button" key={v} disabled={disabled} title={v} onClick={() => choose(v)}>
              {v}
            </button>
          ))}
          {matches.length > 4 && (
            <small>
              +{matches.length - 4} {tr('· Suche eingrenzen')}
            </small>
          )}
        </div>
      )}
    </div>
  )
}
