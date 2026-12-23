import { useTranslation } from 'react-i18next'

import { ApiError } from '../api/client'

export function useErrorText() {
  const { t, i18n } = useTranslation()
  return (error: unknown): string => {
    const key = `error.${error instanceof ApiError ? error.code : 'INTERNAL_ERROR'}`
    return i18n.exists(key) ? t(key) : t('error.INTERNAL_ERROR')
  }
}
