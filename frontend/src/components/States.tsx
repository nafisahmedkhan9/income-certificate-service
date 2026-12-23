import { LoaderCircle } from 'lucide-react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import { useErrorText } from '../hooks/useErrorText'
import { Button } from './Button'

export function Loading() {
  const { t } = useTranslation()
  return (
    <div role="status" className="flex items-center justify-center gap-3 p-10 text-muted">
      <LoaderCircle aria-hidden className="size-6 animate-spin" />
      {t('common.loading')}
    </div>
  )
}

export function ErrorState({ error, retry }: { error: unknown; retry?: () => void }) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  return (
    <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-6 text-red-900">
      <p className="font-semibold">{t('error.title')}</p>
      <p className="mt-1">{errorText(error)}</p>
      {retry && (
        <Button variant="secondary" className="mt-4" onClick={retry}>
          {t('common.retry')}
        </Button>
      )}
    </div>
  )
}

export function EmptyState({ title, hint, action }: { title: string; hint?: string; action?: ReactNode }) {
  return (
    <div className="p-10 text-center">
      <p className="font-medium">{title}</p>
      {hint && <p className="mt-1 text-muted">{hint}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

export function Notice({ tone = 'neutral', children }: { tone?: 'neutral' | 'amber' | 'red'; children: ReactNode }) {
  const style = {
    neutral: 'border-line bg-white',
    amber: 'border-amber-300 bg-amber-50 text-amber-950',
    red: 'border-red-200 bg-red-50 text-red-900',
  }[tone]
  return <div className={`rounded-lg border p-4 ${style}`}>{children}</div>
}

export function Card({ title, action, children }: { title?: string; action?: ReactNode; children: ReactNode }) {
  return (
    <section className="rounded-lg border border-line bg-white">
      {title && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-4 py-3 sm:px-5">
          <h2 className="text-lg font-semibold">{title}</h2>
          {action}
        </div>
      )}
      <div className="p-4 sm:p-5">{children}</div>
    </section>
  )
}

/** Label and value pairs. */
export function Facts({ items }: { items: [label: string, value: ReactNode][] }) {
  return (
    <dl className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
      {items.map(([label, value]) => (
        <div key={label}>
          <dt className="text-sm text-muted">{label}</dt>
          <dd className="font-medium break-words">{value}</dd>
        </div>
      ))}
    </dl>
  )
}
