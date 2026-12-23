import { ChevronLeft, ChevronRight, SlidersHorizontal } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { useSearchParams } from 'react-router'

import { useFilterOptions, useSearch, type SearchParams } from '../api/applications'
import { Button } from '../components/Button'
import { SelectField, TextField } from '../components/Field'
import { PageHeader } from '../components/PageHeader'
import { EmptyState, ErrorState, Loading } from '../components/States'
import { ApplicationTable } from '../features/applications/ApplicationTable'
import { useFormat } from '../hooks/useFormat'
import type { Status } from '../types/api'

type View = 'all' | 'pending' | 'returned' | 'completed'

const VIEWS: Record<View, { title: string; statuses: Status[]; mine?: boolean }> = {
  all: {
    title: 'nav.applications',
    statuses: [
      'submitted',
      'clerk_review',
      'reviewer_review',
      'final_review',
      'returned',
      'approved',
      'rejected',
    ],
  },
  pending: {
    title: 'nav.pending',
    statuses: ['submitted', 'clerk_review', 'reviewer_review', 'final_review'],
    mine: true,
  },
  returned: { title: 'nav.returned', statuses: ['returned'] },
  completed: { title: 'nav.completed', statuses: ['approved', 'rejected'] },
}
const PAGE_SIZE = 20
const MAIN_FILTERS = ['q', 'status', 'priority'] as const
const MORE_FILTERS = [
  'stage',
  'taluka',
  'village',
  'submitted_from',
  'submitted_to',
  'due_from',
  'due_to',
] as const

/** The filters live in the URL, so they survive refresh, Back and sharing a link. */
export function ApplicationsPage({ view }: { view: View }) {
  const { t } = useTranslation()
  const format = useFormat()
  const [params, setParams] = useSearchParams()
  const options = useFilterOptions()
  const { title, statuses, mine } = VIEWS[view]
  const get = (name: string) => params.get(name) ?? ''
  const page = Math.max(1, Math.floor(Number(get('page'))) || 1)

  const query: SearchParams = {
    scope: mine ? 'mine' : 'all',
    status: get('status') || (view === 'all' ? undefined : statuses),
    sort: get('sort') || (view === 'completed' ? '-submitted_at' : 'priority'),
    page,
    page_size: PAGE_SIZE,
  }
  for (const name of ['q', 'priority', ...MORE_FILTERS]) query[name] = get(name) || undefined
  const result = useSearch(query)

  const active = [...MAIN_FILTERS, ...MORE_FILTERS].filter((name) => get(name))
  const moreActive = MORE_FILTERS.some((name) => get(name))

  function change(name: string, value: string) {
    setParams((current) => {
      const next = new URLSearchParams(current)
      if (value) next.set(name, value)
      else next.delete(name)
      if (name !== 'page') next.delete('page')
      return next
    })
  }

  const select = (name: string, label: string, choices: [string, string][]) => (
    <SelectField label={label} value={get(name)} onChange={(e) => change(name, e.target.value)}>
      <option value="">{t('common.all')}</option>
      {choices.map(([value, text]) => (
        <option key={value} value={value}>
          {text}
        </option>
      ))}
    </SelectField>
  )
  const day = (name: string, label: string) => (
    <TextField
      type="date"
      label={label}
      value={get(name)}
      onChange={(event) => change(name, event.target.value)}
    />
  )
  const places = (values: string[] = []) => values.map((v): [string, string] => [v, v])
  const pages = Math.max(1, Math.ceil((result.data?.total ?? 0) / PAGE_SIZE))

  return (
    <>
      <PageHeader title={t(title)} />
      <section
        aria-label={t('common.search')}
        className="mb-4 rounded-lg border border-line bg-white p-4"
      >
        <div className="grid items-end gap-4 md:grid-cols-2 xl:grid-cols-[2fr_1fr_1fr_1fr]">
          <SearchBox value={get('q')} onSearch={(text) => change('q', text)} />
          {statuses.length > 1 &&
            select('status', t('field.status'), statuses.map((s) => [s, t(`status.${s}`)]))}
          {view !== 'completed' &&
            select(
              'priority',
              t('field.priority'),
              ['overdue', 'due_soon', 'normal'].map((p) => [p, t(`priority.${p}`)]),
            )}
          <SelectField
            label={t('list.sort')}
            value={String(query.sort)}
            onChange={(event) => change('sort', event.target.value)}
          >
            <option value="priority">{t('list.sortPriority')}</option>
            <option value="-submitted_at">{t('list.sortNewest')}</option>
            <option value="submitted_at">{t('list.sortOldest')}</option>
            <option value="due_at">{t('list.sortDue')}</option>
          </SelectField>
        </div>
        <details className="mt-3" open={moreActive || undefined}>
          <summary className="inline-flex min-h-11 items-center gap-2 font-medium text-brand-700">
            <SlidersHorizontal aria-hidden className="size-4" />
            {t('list.moreFilters')}
          </summary>
          <div className="mt-2 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {view === 'all' &&
              select(
                'stage',
                t('field.stage'),
                ['clerk', 'reviewer', 'officer', 'applicant', 'closed'].map((s) => [
                  s,
                  t(`stage.${s}`),
                ]),
              )}
            {select('taluka', t('field.taluka'), places(options.data?.talukas))}
            {select('village', t('field.village'), places(options.data?.villages))}
            {day('submitted_from', t('list.submittedFrom'))}
            {day('submitted_to', t('list.submittedTo'))}
            {day('due_from', t('list.dueFrom'))}
            {day('due_to', t('list.dueTo'))}
          </div>
        </details>
      </section>

      <div className="mb-2 flex min-h-11 flex-wrap items-center justify-between gap-2">
        <p role="status" className="font-medium">
          {result.data && format.count('list.count', result.data.total)}
        </p>
        {active.length > 0 && (
          <Button variant="plain" onClick={() => setParams({})}>
            {t('common.clear')}
          </Button>
        )}
      </div>

      <div
        className={`overflow-hidden rounded-lg border border-line bg-white ${result.isPlaceholderData ? 'opacity-60' : ''}`}
      >
        {result.isPending ? (
          <Loading />
        ) : result.isError ? (
          <ErrorState error={result.error} retry={() => void result.refetch()} />
        ) : result.data.items.length === 0 ? (
          <EmptyState
            title={t(active.length ? 'list.empty' : 'list.emptyQueue')}
            hint={active.length ? t('list.emptyHint') : undefined}
          />
        ) : (
          <ApplicationTable items={result.data.items} />
        )}
      </div>

      {(pages > 1 || page > 1) && (
        <nav
          aria-label={t('list.pagination')}
          className="mt-4 flex items-center justify-center gap-4"
        >
          <Button
            variant="secondary"
            disabled={page <= 1}
            onClick={() => change('page', String(Math.min(page - 1, pages)))}
          >
            <ChevronLeft aria-hidden className="size-5" />
            {t('list.previous')}
          </Button>
          <span>
            {t('list.page', { page: format.number(page), pages: format.number(pages) })}
          </span>
          <Button
            variant="secondary"
            disabled={page >= pages}
            onClick={() => change('page', String(page + 1))}
          >
            {t('list.next')}
            <ChevronRight aria-hidden className="size-5" />
          </Button>
        </nav>
      )}
    </>
  )
}

function SearchBox({ value, onSearch }: { value: string; onSearch: (text: string) => void }) {
  const { t } = useTranslation()
  const [text, setText] = useState(value)
  useEffect(() => setText(value), [value]) // Back and "clear filters" change it from outside
  function submit(event: FormEvent) {
    event.preventDefault()
    onSearch(text.trim())
  }
  return (
    <form role="search" onSubmit={submit} className="flex items-end gap-2">
      <div className="min-w-0 flex-1">
        <TextField
          type="search"
          label={t('dashboard.quickSearch')}
          value={text}
          maxLength={100}
          onChange={(event) => setText(event.target.value)}
        />
      </div>
      <Button type="submit">{t('common.search')}</Button>
    </form>
  )
}
