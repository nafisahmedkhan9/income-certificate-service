import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'

const TIME_ZONE = 'Asia/Kolkata'

/** Dates, amounts, numbers and names in the current language. */
export function useFormat() {
  const { t, i18n } = useTranslation()
  const language = i18n.language
  return useMemo(() => {
    const locale = language === 'mr' ? 'mr-IN' : 'en-IN'
    const date = new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeZone: TIME_ZONE })
    const dateTime = new Intl.DateTimeFormat(locale, {
      dateStyle: 'medium',
      timeStyle: 'short',
      // Marathi would otherwise show AM and PM in Latin letters.
      hourCycle: language === 'mr' ? 'h23' : 'h12',
      timeZone: TIME_ZONE,
    })
    const today = new Intl.DateTimeFormat(locale, { dateStyle: 'full', timeZone: TIME_ZONE })
    const rupees = new Intl.NumberFormat(locale, {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 0,
    })
    const number = new Intl.NumberFormat(locale, { maximumFractionDigits: 1 })
    return {
      date: (value: string) => date.format(new Date(value)),
      dateTime: (value: string) => dateTime.format(new Date(value)),
      today: () => today.format(new Date()),
      rupees: (value: number) => rupees.format(value),
      number: (value: number) => number.format(value),
      /** A phrase with a count, such as "3 days". */
      count: (key: string, value: number) => t(key, { count: value, number: number.format(value) }),
      name: (person: { name: string; name_mr: string | null }) =>
        language === 'mr' ? (person.name_mr ?? person.name) : person.name,
    }
  }, [language, t])
}
