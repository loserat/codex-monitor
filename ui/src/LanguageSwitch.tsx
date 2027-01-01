import { Choices } from './Choices'
import { language, tr } from './i18n'

export function LanguageSwitch() {
  return (
    <div className="preferences-line language-switch">
      <span>{tr('Sprache')}</span>
      <Choices
        label={tr('Sprache')}
        options={[
          ['de', 'Deutsch'],
          ['en', 'English'],
        ]}
        value={language}
        onChange={(next) => {
          if (next === language) return
          localStorage.setItem('language', next)
          location.reload()
        }}
      />
    </div>
  )
}
