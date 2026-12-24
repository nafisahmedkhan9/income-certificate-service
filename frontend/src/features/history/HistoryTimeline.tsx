import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { useHistory } from '../../api/applications'
import { SelectField } from '../../components/Field'
import { ErrorState, Loading } from '../../components/States'
import { useFormat } from '../../hooks/useFormat'
import type { FamilyMemberInput, HistoryEvent } from '../../types/api'

const FILTERS = ['all', 'workflow', 'document', 'record', 'ai'] as const

/** Every recorded event, oldest first. */
export function HistoryTimeline({ applicationId }: { applicationId: number }) {
  const { t } = useTranslation()
  const history = useHistory(applicationId)
  const [filter, setFilter] = useState<string>('all')

  if (history.isPending) return <Loading />
  if (history.isError) {
    return <ErrorState error={history.error} retry={() => void history.refetch()} />
  }
  const events = history.data.filter((e) => filter === 'all' || e.category === filter)
  return (
    <>
      <div className="mb-5 max-w-xs">
        <SelectField
          label={t('history.show')}
          value={filter}
          onChange={(event) => setFilter(event.target.value)}
        >
          {FILTERS.map((name) => (
            <option key={name} value={name}>
              {t(`history.${name}`)}
            </option>
          ))}
        </SelectField>
      </div>
      <ol className="space-y-5 border-l-2 border-brand-100 pl-5">
        {events.map((event) => (
          <EventItem key={event.id} event={event} />
        ))}
      </ol>
    </>
  )
}

function EventItem({ event }: { event: HistoryEvent }) {
  const { t } = useTranslation()
  const format = useFormat()
  const changed = event.from_status !== null && event.from_status !== event.to_status
  return (
    <li className="relative">
      <span
        aria-hidden
        className={`absolute top-2 -left-[27px] size-3 rounded-full border-2 border-brand-700 ${
          event.category === 'workflow' ? 'bg-brand-700' : 'bg-white'
        }`}
      />
      <p className="font-semibold">{t(`event.${event.action}`)}</p>
      <p className="text-sm text-muted">
        {format.name({ name: event.actor_name, name_mr: event.actor_name_mr })},{' '}
        {t(`role.${event.actor_role}`)} · {format.dateTime(event.created_at)}
      </p>
      {changed && (
        <p className="text-sm">
          {t('history.statusChange', {
            from: t(`status.${event.from_status}`),
            to: t(`status.${event.to_status}`),
          })}
        </p>
      )}
      {event.remarks && (
        <p className="mt-1 rounded-md bg-paper px-3 py-2 whitespace-pre-line">{event.remarks}</p>
      )}
      <EventDetails details={event.details} />
    </li>
  )
}

function EventDetails({ details }: { details: HistoryEvent['details'] }) {
  const { t } = useTranslation()
  if (!details) return null
  const categories = (value: unknown) =>
    (value as string[]).map((code) => t(`documentCategory.${code}`)).join(', ')

  if (Array.isArray(details.acknowledged_unresolved)) {
    return (
      <p className="mt-1 text-sm text-amber-900">
        {t('history.unverified', { items: categories(details.acknowledged_unresolved) })}
      </p>
    )
  }
  if (Array.isArray(details.missing_categories) && details.missing_categories.length > 0) {
    return (
      <p className="mt-1 text-sm text-amber-900">
        {t('history.missingAtStart', { items: categories(details.missing_categories) })}
      </p>
    )
  }
  if (typeof details.provider === 'string') {
    return <p className="mt-1 text-sm">{t(`ai.provider.${details.provider}`)}</p>
  }
  if (typeof details.decision === 'string') {
    return (
      <p className="mt-1 text-sm">
        {t(`ai.decision.${details.decision}`)}: {String(details.message)}
      </p>
    )
  }
  if (typeof details.category === 'string') {
    const type = details.document_type
    return (
      <p className="mt-1 text-sm">
        {t(`documentCategory.${details.category}`)}
        {typeof type === 'string' && `: ${t(`documentType.${type}`, { defaultValue: type })}`}
        {typeof details.new === 'string' && (
          <>
            {' '}
            (
            {t('history.statusChange', {
              from: t(`verification.${String(details.old)}`),
              to: t(`verification.${details.new}`),
            })}
            )
          </>
        )}
      </p>
    )
  }
  if (details.changes) {
    return <Changes changes={details.changes as Record<string, { old: unknown; new: unknown }>} />
  }
  return null
}

function Changes({ changes }: { changes: Record<string, { old: unknown; new: unknown }> }) {
  const { t } = useTranslation()
  const format = useFormat()

  function show(field: string, value: unknown): string {
    if (value === null || value === '') return t('common.notRecorded')
    if (typeof value === 'boolean') return t(value ? 'common.yes' : 'common.no')
    if (field === 'annual_family_income') return format.rupees(Number(value))
    if (field === 'purpose') return t(`purpose.${String(value)}`)
    if (field === 'applicant_category') return t(`applicantCategory.${String(value)}`)
    if (field === 'family_members') {
      return (value as FamilyMemberInput[])
        .map((m) => `${m.name} (${t(`relationship.${m.relationship}`)}): ${format.rupees(m.annual_income)}`)
        .join('; ')
    }
    return typeof value === 'number' ? format.number(value) : String(value)
  }

  return (
    <dl aria-label={t('history.changes')} className="mt-1 space-y-2 text-sm">
      {Object.entries(changes).map(([field, change]) => (
        <div key={field} className="rounded-md bg-paper px-3 py-2">
          <dt className="font-medium">{t(`field.${field}`)}</dt>
          <dd>
            {t('history.changedFrom')}: {show(field, change.old)}
          </dd>
          <dd>
            {t('history.changedTo')}: {show(field, change.new)}
          </dd>
        </div>
      ))}
    </dl>
  )
}
