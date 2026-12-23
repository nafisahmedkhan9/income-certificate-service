import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

import en from './en.json'
import mr from './mr.json'

export const LANGUAGES = ['mr', 'en'] as const
export type Language = (typeof LANGUAGES)[number]

const STORAGE_KEY = 'sevasetu.language'

function savedLanguage(): Language {
  try {
    return localStorage.getItem(STORAGE_KEY) === 'en' ? 'en' : 'mr'
  } catch {
    return 'mr'
  }
}

function applyLanguage(language: string) {
  document.documentElement.lang = language
  try {
    localStorage.setItem(STORAGE_KEY, language)
  } catch {
    // Storage can be blocked; the choice then lasts until the page is reloaded.
  }
}

void i18n.use(initReactI18next).init({
  resources: { mr: { translation: mr }, en: { translation: en } },
  lng: savedLanguage(),
  fallbackLng: false,
  interpolation: { escapeValue: false }, // React escapes text itself
  initAsync: false,
})
applyLanguage(i18n.language)
i18n.on('languageChanged', applyLanguage)

export default i18n
