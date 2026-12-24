import { Check } from 'lucide-react'
import { useRef, type KeyboardEvent, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useParams, useSearchParams } from 'react-router'

import { useApplication, useHistory } from '../api/applications'
import { PriorityBadge, StatusBadge } from '../components/Badges'
import { buttonClass } from '../components/Button'
import { Card, EmptyState, ErrorState, Facts, Loading, Notice } from '../components/States'
import { AIPanel } from '../features/ai/AIPanel'
import { DocumentChecklist } from '../features/documents/DocumentChecklist'
import { HistoryTimeline } from '../features/history/HistoryTimeline'
import { ActionBar } from '../features/workflow/ActionBar'
import { useFormat } from '../hooks/useFormat'
import { useTitle } from '../hooks/useTitle'
import type { ApplicationDetail, Stage } from '../types/api'
import { NotFoundPage } from './NotFoundPage'

const TABS = ['overview', 'applicant', 'documents', 'ai', 'remarks', 'history'] as const
type Tab = (typeof TABS)[number]

export function ApplicationDetailPage() {
  const id = Number(useParams().id)
  return Number.isInteger(id) && id > 0 ? <Detail key={id} id={id} /> : <NotFoundPage />
}

function Detail({ id }: { id: number }) {
  const { t } = useTranslation()
  const query = useApplication(id)
  const [params, setParams] = useSearchParams()
  const requested = params.get('tab') as Tab
  const tab = TABS.includes(requested) ? requested : 'overview'
  useTitle(query.data?.applicant_name ?? '')

  if (query.isPending) return <Loading />
  if (query.isError) {
    return <ErrorState error={query.error} retry={() => void query.refetch()} />
  }
  const application = query.data
  const content: Record<Tab, ReactNode> = {
    overview: <Overview application={application} />,
    applicant: <Applicant application={application} />,
    documents: <DocumentChecklist application={application} />,
    ai: <AIPanel application={application} />,
    remarks: <Remarks application={application} />,
    history: (
      <Card>
        <HistoryTimeline applicationId={id} />
      </Card>
    ),
  }
  return (
    <div className="pb-28 lg:pb-0">
      <Header application={application} />
      <Tabs
        label={t('detail.sections')}
        current={tab}
        onChange={(next) => setParams({ tab: next }, { replace: true })}
      />
      <div
        role="tabpanel"
        id={`panel-${tab}`}
        aria-labelledby={`tab-${tab}`}
        tabIndex={0}
        className="mt-5"
      >
        {content[tab]}
      </div>
    </div>
  )
}

function Header({ application: a }: { application: ApplicationDetail }) {
  const { t } = useTranslation()
  const format = useFormat()
  return (
    <header className="mb-5 space-y-4 rounded-lg border border-line bg-white p-4 sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="text-sm text-muted">{a.reference_number}</p>
          <h1 className="text-2xl font-bold break-words">{a.applicant_name}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <StatusBadge status={a.status} />
            <PriorityBadge priority={a.priority} />
            <span className="text-sm">
              {a.decided_at
                ? `${t('field.decided_at')}: ${format.date(a.decided_at)}`
                : `${t('field.due_at')}: ${format.date(a.due_at)}`}
            </span>
          </div>
        </div>
        <ActionBar application={a} />
      </div>
      <StageProgress application={a} />
    </header>
  )
}

const STEPS: Stage[] = ['clerk', 'reviewer', 'officer', 'closed']

function StageProgress({ application }: { application: ApplicationDetail }) {
  const { t } = useTranslation()
  // A returned application restarts at the clerk, so no later stage counts as done.
  const returned = application.stage === 'applicant'
  const current = returned ? 0 : STEPS.indexOf(application.stage)
  return (
    <ol aria-label={t('detail.progress')} className="grid grid-cols-4 gap-1 text-center text-sm">
      {STEPS.map((step, index) => {
        const done = index < current || application.stage === 'closed'
        const isCurrent = index === current && !done
        const label =
          step === 'closed' && application.stage === 'closed'
            ? t(`status.${application.status}`)
            : returned && index === 0
              ? t('stage.applicant')
              : t(`stage.${step}`)
        return (
          <li
            key={step}
            aria-current={isCurrent ? 'step' : undefined}
            className={isCurrent ? 'font-semibold' : done ? '' : 'text-muted'}
          >
            <span
              aria-hidden
              className={`mb-1.5 block h-1.5 rounded-full ${
                done
                  ? 'bg-brand-600'
                  : isCurrent
                    ? returned
                      ? 'bg-amber-500'
                      : 'bg-brand-800'
                    : 'bg-line'
              }`}
            />
            {done && <Check aria-hidden className="mr-1 inline size-4" />}
            {label}
          </li>
        )
      })}
    </ol>
  )
}

function Tabs({
  label,
  current,
  onChange,
}: {
  label: string
  current: Tab
  onChange: (tab: Tab) => void
}) {
  const { t } = useTranslation()
  const list = useRef<HTMLDivElement>(null)
  function move(event: KeyboardEvent) {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key]
    if (!step) return
    event.preventDefault()
    const next = TABS[(TABS.indexOf(current) + step + TABS.length) % TABS.length]!
    onChange(next)
    list.current?.querySelector<HTMLElement>(`#tab-${next}`)?.focus()
  }
  return (
    <div
      ref={list}
      role="tablist"
      aria-label={label}
      onKeyDown={move}
      className="flex overflow-x-auto border-b border-line"
    >
      {TABS.map((tab) => (
        <button
          key={tab}
          type="button"
          role="tab"
          id={`tab-${tab}`}
          aria-selected={tab === current}
          aria-controls={tab === current ? `panel-${tab}` : undefined}
          tabIndex={tab === current ? 0 : -1}
          onClick={() => onChange(tab)}
          className={`min-h-11 shrink-0 border-b-3 px-4 py-2 -outline-offset-2 ${
            tab === current
              ? 'border-brand-700 font-semibold text-brand-800'
              : 'border-transparent text-muted hover:text-ink'
          }`}
        >
          {t(`detail.${tab}`)}
        </button>
      ))}
    </div>
  )
}

function Overview({ application: a }: { application: ApplicationDetail }) {
  const { t } = useTranslation()
  const format = useFormat()
  const open = a.corrections.find((c) => !c.resubmitted_at)
  const required = a.checklist.filter((item) => item.required)
  const done = required.filter((item) => item.state === 'resolved').length
  return (
    <div className="space-y-4">
      {open && (
        <Notice tone="amber">
          <p className="font-semibold">{t('detail.openCorrection')}</p>
          <p>{open.correction_reason}</p>
          <p className="mt-1 text-sm">
            {t('detail.requestedBy', {
              name: format.name(open.requested_by),
              date: format.date(open.created_at),
            })}
          </p>
        </Notice>
      )}
      <Card>
        <Facts
          items={[
            [t('field.purpose'), t(`purpose.${a.purpose}`)],
            [t('field.annual_family_income'), format.rupees(a.annual_family_income)],
            [t('field.village'), `${a.village}, ${a.taluka}`],
            [t('field.income_year'), a.income_year],
            [t('field.submitted_at'), format.date(a.submitted_at)],
            [t('field.due_at'), format.date(a.due_at)],
            [t('field.days_pending'), format.count('common.days', a.days_pending)],
            [
              t('field.assigned_to'),
              a.assigned_to
                ? `${format.name(a.assigned_to)}, ${t(`role.${a.assigned_to.role}`)}`
                : t('stage.closed'),
            ],
            [
              t('detail.documents'),
              t('detail.documentsReady', {
                done: format.number(done),
                total: format.number(required.length),
              }),
            ],
            [t('field.last_remarks'), a.last_remarks ?? t('detail.noRemarks')],
          ]}
        />
        <p className="mt-5 text-sm text-muted">{t('dashboard.deadlineNote')}</p>
      </Card>
    </div>
  )
}

function Applicant({ application: a }: { application: ApplicationDetail }) {
  const { t } = useTranslation()
  const format = useFormat()
  const missing = t('common.notRecorded')
  const total = a.family_members.reduce((sum, member) => sum + member.annual_income, 0)
  return (
    <div className="space-y-4">
      <Card
        title={t('form.applicantSection')}
        action={
          a.allowed_actions.includes('edit') && (
            <Link to={`/applications/${a.id}/edit`} className={buttonClass('secondary')}>
              {t('detail.edit')}
            </Link>
          )
        }
      >
        <Facts
          items={[
            [t('field.applicant_name'), a.applicant_name],
            [t('field.applicant_category'), t(`applicantCategory.${a.applicant_category}`)],
            [t('field.applicant_address'), a.applicant_address],
            [t('field.village'), a.village],
            [t('field.taluka'), a.taluka],
            [t('field.district'), a.district],
            [t('field.applicant_is_minor'), t(a.applicant_is_minor ? 'common.yes' : 'common.no')],
            [t('field.purpose'), t(`purpose.${a.purpose}`)],
            [t('field.purpose_details'), a.purpose_details ?? missing],
            [t('field.payment_reference'), a.payment_reference ?? missing],
          ]}
        />
      </Card>
      <Card title={t('field.family_members')}>
        <ul className="divide-y divide-line">
          {a.family_members.map((m) => (
            <li key={m.id} className="flex flex-wrap justify-between gap-x-6 gap-y-1 py-3 first:pt-0">
              <div>
                <p className="font-medium">
                  {m.name}{' '}
                  <span className="font-normal text-muted">
                    ({t(`relationship.${m.relationship}`)})
                  </span>
                </p>
                <p className="text-sm text-muted">
                  {t('field.occupation')}: {m.occupation ?? missing} · {t('field.income_source')}:{' '}
                  {m.income_source ?? missing}
                </p>
              </div>
              <p className="font-medium">{format.rupees(m.annual_income)}</p>
            </li>
          ))}
        </ul>
        <div className="mt-2 border-t border-line pt-4">
          <Facts
            items={[
              [t('detail.familyTotal'), format.rupees(total)],
              [t('detail.declared'), format.rupees(a.annual_family_income)],
              [t('field.family_size'), format.number(a.family_size)],
              [t('field.income_year'), a.income_year],
            ]}
          />
        </div>
        <div className="mt-4 space-y-2 empty:hidden">
          {total !== a.annual_family_income && (
            <Notice tone="amber">
              {t('detail.incomeDiffers', {
                amount: format.rupees(Math.abs(total - a.annual_family_income)),
              })}
            </Notice>
          )}
          {a.family_size !== a.family_members.length && (
            <Notice tone="amber">
              {t('detail.sizeDiffers', {
                size: format.number(a.family_size),
                members: format.number(a.family_members.length),
              })}
            </Notice>
          )}
        </div>
      </Card>
    </div>
  )
}

function Remarks({ application }: { application: ApplicationDetail }) {
  const { t } = useTranslation()
  const format = useFormat()
  const history = useHistory(application.id)
  if (history.isPending) return <Loading />
  if (history.isError) {
    return <ErrorState error={history.error} retry={() => void history.refetch()} />
  }
  const remarks = history.data.filter((e) => e.category === 'workflow' && e.remarks)
  if (remarks.length === 0) {
    return (
      <Card>
        <EmptyState title={t('detail.noRemarks')} />
      </Card>
    )
  }
  return (
    <ul className="space-y-3">
      {remarks.map((event) => (
        <li key={event.id} className="rounded-lg border border-line bg-white p-4 sm:p-5">
          <p className="font-semibold">
            {t(`role.${event.actor_role}`)}: {t(`event.${event.action}`)}
          </p>
          <p className="mt-1 whitespace-pre-line">{event.remarks}</p>
          <p className="mt-2 text-sm text-muted">
            {format.name({ name: event.actor_name, name_mr: event.actor_name_mr })} ·{' '}
            {format.dateTime(event.created_at)}
          </p>
        </li>
      ))}
    </ul>
  )
}
