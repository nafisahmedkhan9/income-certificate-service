import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

import { PriorityBadge, StatusBadge } from '../../components/Badges'
import { useFormat } from '../../hooks/useFormat'
import type { ApplicationSummary } from '../../types/api'

/** A table on wide screens and cards on narrow ones. `compact` leaves out secondary columns. */
export function ApplicationTable({
  items,
  compact = false,
}: {
  items: ApplicationSummary[]
  compact?: boolean
}) {
  const { t } = useTranslation()
  const format = useFormat()
  const place = (a: ApplicationSummary) => `${a.village}, ${a.taluka}`

  return (
    <>
      <ul className="divide-y divide-line xl:hidden">
        {items.map((a) => (
          <li key={a.id} className="relative p-4 hover:bg-brand-50">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div className="min-w-0">
                <Link
                  to={`/applications/${a.id}`}
                  className="text-lg font-semibold text-brand-800 after:absolute after:inset-0"
                >
                  {a.applicant_name}
                </Link>
                <p className="text-sm text-muted">
                  {a.reference_number} · {place(a)}
                </p>
              </div>
              <PriorityBadge priority={a.priority} />
            </div>
            <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
              <StatusBadge status={a.status} />
              <span>
                {t('field.due_at')}: <strong>{format.date(a.due_at)}</strong>
              </span>
              <span>
                {t('field.days_pending')}: <strong>{format.number(a.days_pending)}</strong>
              </span>
            </div>
            {!compact && a.last_remarks && (
              <p className="mt-2 line-clamp-2 text-sm text-muted">{a.last_remarks}</p>
            )}
          </li>
        ))}
      </ul>

      <table className="hidden w-full text-left xl:table">
        <thead className="border-b border-line bg-paper text-sm text-muted">
          <tr className="[&>th]:px-4 [&>th]:py-2.5 [&>th]:font-medium">
            <th scope="col">{t('field.applicant_name')}</th>
            <th scope="col">{t('field.status')}</th>
            {!compact && (
              <>
                <th scope="col">{t('field.purpose')}</th>
                <th scope="col" className="text-right">
                  {t('field.annual_income')}
                </th>
                <th scope="col">{t('field.submitted_at')}</th>
              </>
            )}
            <th scope="col">{t('field.due_at')}</th>
            <th scope="col" className="text-right">
              {t('field.days_pending')}
            </th>
            <th scope="col">{t('field.priority')}</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {items.map((a) => (
            <tr key={a.id} className="align-top hover:bg-brand-50 [&>td]:px-4 [&>td]:py-3">
              <td>
                <Link
                  to={`/applications/${a.id}`}
                  className="font-semibold text-brand-800 underline-offset-4 hover:underline"
                >
                  {a.applicant_name}
                </Link>
                <span className="block text-sm text-muted">
                  {a.reference_number} · {place(a)}
                </span>
                {!compact && a.last_remarks && (
                  <span className="mt-1 line-clamp-1 max-w-md text-sm text-muted">
                    {t('field.last_remarks')}: {a.last_remarks}
                  </span>
                )}
              </td>
              <td>
                <StatusBadge status={a.status} />
              </td>
              {!compact && (
                <>
                  <td>{t(`purpose.${a.purpose}`)}</td>
                  <td className="text-right whitespace-nowrap">
                    {format.rupees(a.annual_family_income)}
                  </td>
                  <td className="whitespace-nowrap">{format.date(a.submitted_at)}</td>
                </>
              )}
              <td className="whitespace-nowrap">{format.date(a.due_at)}</td>
              <td className="text-right">{format.number(a.days_pending)}</td>
              <td>
                <PriorityBadge priority={a.priority} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}
