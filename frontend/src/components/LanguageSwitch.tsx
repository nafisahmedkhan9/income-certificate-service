import { useTranslation } from 'react-i18next'

import { LANGUAGES } from '../i18n'

// Each language is named in itself, so people can find their own.
const NAMES = { mr: 'मराठी', en: 'English' }

export function LanguageSwitch({ dark = false }: { dark?: boolean }) {
  const { t, i18n } = useTranslation()
  return (
    <div
      role="group"
      aria-label={t('common.language')}
      className={`grid grid-cols-2 gap-1 rounded-md border p-1 ${dark ? 'border-white/30' : 'border-line bg-white'}`}
    >
      {LANGUAGES.map((language) => {
        const active = i18n.language === language
        const style = dark
          ? active
            ? 'bg-white text-brand-900'
            : 'text-white hover:bg-white/10'
          : active
            ? 'bg-brand-800 text-white'
            : 'hover:bg-brand-50'
        return (
          <button
            key={language}
            type="button"
            lang={language}
            aria-pressed={active}
            onClick={() => void i18n.changeLanguage(language)}
            className={`min-h-10 rounded px-3 text-sm font-medium ${style}`}
          >
            {NAMES[language]}
          </button>
        )
      })}
    </div>
  )
}
