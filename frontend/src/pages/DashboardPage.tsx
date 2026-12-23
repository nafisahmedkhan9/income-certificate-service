import { Search } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useNavigate } from 'react-router'

import { useDashboard, usePriorityQueue } from '../api/applications'
import { Button } from '../components/Button'
import { PageHeader } from '../components/PageHeader'
import { EmptyState, ErrorState, Loading } from '../components/States'
import { useCurrentUser } from '../context/AuthContext'
import { ApplicationTable } from '../features/applications/ApplicationTable'
import { useFormat } from '../hooks/useFormat'

export function DashboardPage() {
  const { t } = useTranslation()
  const user = useCurrentUser()
  const format = useFormat()
  const summary = useDashboard()
  const queue = usePriorityQueue()

  return (
    <>
      <PageHeader
        title={t('dashboard.welcome', { name: format.name(user) })}
        subtitle={format.today()}
        action={<QuickSearch />}
      />

      {summary.isPending ? (
        <Loading />
      ) : summary.isError ? (
        <ErrorState error={summary.error} retry={() => void summary.refetch()} />
      ) : (
        <div className="grid gap-6 xl:grid-cols-[2fr_3fr]">
          <CountGroup
            title={t('dashboard.myWork')}
            columns="sm:grid-cols-3"
            counts={[
              ['pending', summary.data.mine.pending, '/queue/pending'],
              ['myOverdue', summary.data.mine.overdue, '/queue/pending?priority=overdue', 'red'],
              ['myDueSoon', summary.data.mine.due_soon, '/queue/pending?priority=due_soon', 'amber'],
            ]}
          />
          <CountGroup
            title={t('dashboard.office')}
            columns="sm:grid-cols-3"
            counts={[
              ['total', summary.data.office.total, '/applications'],
              ['awaitingCorrection', summary.data.office.awaiting_correction, '/queue/returned'],
              ['approved', summary.data.office.approved, '/queue/completed?status=approved'],
              ['rejected', summary.data.office.rejected, '/queue/completed?status=rejected'],
              ['overdue', summary.data.office.overdue, '/applications?priority=overdue', 'red'],
              ['dueSoon', summary.data.office.due_soon, '/applications?priority=due_soon', 'amber'],
            ]}
          />
        </div>
      )}

      <section aria-labelledby="queue" className="mt-8">
        <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 id="queue" className="text-xl font-semibold">
              {t('dashboard.queue')}
            </h2>
            <p className="text-sm text-muted">{t('dashboard.queueHint')}</p>
          </div>
          <Link
            to="/queue/pending"
            className="inline-flex min-h-11 items-center font-medium text-brand-700 underline underline-offset-4"
          >
            {t('dashboard.seeAll')}
          </Link>
        </div>
        <div className="overflow-hidden rounded-lg border border-line bg-white">
          {queue.isPending ? (
            <Loading />
          ) : queue.isError ? (
            <ErrorState error={queue.error} retry={() => void queue.refetch()} />
          ) : queue.data.length === 0 ? (
            <EmptyState title={t('dashboard.queueEmpty')} />
          ) : (
            <ApplicationTable items={queue.data} compact />
          )}
        </div>
        <p className="mt-3 text-sm text-muted">{t('dashboard.deadlineNote')}</p>
      </section>
    </>
  )
}

type Count = [label: string, value: number, to: string, tone?: 'red' | 'amber']

function CountGroup({ title, counts, columns }: { title: string; counts: Count[]; columns: string }) {
  const { t } = useTranslation()
  const format = useFormat()
  return (
    <section aria-label={title}>
      <h2 className="mb-2 font-semibold">{title}</h2>
      <ul className={`grid grid-cols-2 gap-3 ${columns}`}>
        {counts.map(([label, value, to, tone]) => (
          <li key={label}>
            <Link
              to={to}
              className="flex h-full flex-col justify-between gap-1 rounded-lg border border-line bg-white p-4 hover:border-brand-600"
            >
              <span className="text-sm text-muted">{t(`dashboard.${label}`)}</span>
              <span
                className={`text-3xl leading-tight font-bold ${
                  value > 0 && tone === 'red'
                    ? 'text-red-800'
                    : value > 0 && tone === 'amber'
                      ? 'text-amber-800'
                      : ''
                }`}
              >
                {format.number(value)}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  )
}

function QuickSearch() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const [text, setText] = useState('')
  function submit(event: FormEvent) {
    event.preventDefault()
    void navigate(`/applications?${new URLSearchParams(text.trim() ? { q: text.trim() } : {})}`)
  }
  return (
    <form role="search" onSubmit={submit} className="flex w-full gap-2 sm:w-auto">
      <input
        type="search"
        value={text}
        onChange={(event) => setText(event.target.value)}
        aria-label={t('dashboard.quickSearch')}
        placeholder={t('dashboard.quickSearch')}
        className="min-h-11 w-full min-w-0 rounded-md border border-[#7d8a81] bg-white px-3 sm:w-96"
      />
      <Button type="submit" aria-label={t('common.search')}>
        <Search aria-hidden className="size-5" />
      </Button>
    </form>
  )
}
