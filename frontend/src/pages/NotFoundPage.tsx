import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

import { buttonClass } from '../components/Button'
import { EmptyState } from '../components/States'
import { useTitle } from '../hooks/useTitle'

export function NotFoundPage() {
  const { t } = useTranslation()
  useTitle(t('notFound.title'))
  return (
    <EmptyState
      title={t('notFound.title')}
      action={
        <Link to="/" className={buttonClass()}>
          {t('notFound.home')}
        </Link>
      }
    />
  )
}
