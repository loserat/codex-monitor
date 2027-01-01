import { english } from './english'

// Read once so module-level labels and Intl formatters use the same language.
export const language = localStorage.getItem('language') === 'en' ? 'en' : 'de'
export const locale = language === 'en' ? 'en-GB' : 'de-DE'
document.documentElement.lang = language

export function tr(key: keyof typeof english): string {
  return language === 'en' ? english[key] : key
}

// API identifiers stay stable across languages. Translate only known display values.
export function known(value: string) {
  if (language === 'de') return value
  if (Object.hasOwn(english, value)) return english[value as keyof typeof english]
  return value.replace(
    /^Nur Geräteadressen aus ([\d./]+) sind zulässig\.$/,
    'Only device addresses in $1 are allowed.',
  )
}

export function alertMessage(text: string, type: string) {
  if (language === 'de') return text
  if (type === 'sync')
    return text.replace(
      / hat seit über einer Stunde nicht synchronisiert\.$/,
      ' has not synced for over an hour.',
    )
  if (type === 'source') {
    if (text.startsWith('Abruf fehlgeschlagen · '))
      return text.replace(/^Abruf fehlgeschlagen/, 'Fetch failed')
    const split = text.lastIndexOf(' · ')
    if (split >= 0)
      return (
        text.slice(0, split + 3) +
        text
          .slice(split + 3)
          .split(', ')
          .map(known)
          .join(', ')
      )
  }
  if (type === 'news' || type === 'global_reset') return known(text)
  return text
    .split(' · ')
    .map(known)
    .join(' · ')
    .replace(/^(\d+) % verbraucht · /, '$1% used · ')
}

export const modelName = (name: string) => (name === 'Unbekannt' ? tr('Unbekannt') : name)
