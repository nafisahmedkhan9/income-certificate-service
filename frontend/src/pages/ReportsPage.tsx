import { useTranslation } from 'react-i18next'
import { useSearchParams } from 'react-router'

import { useReport } from '../api/applications'
import { TextField } from '../components/Field'
import { PageHeader } from '../components/PageHeader'
import { ErrorState, Loading } from '../components/States'
import { useFormat } from '../hooks/useFormat'
import type { Metric, ReportMetrics } from '../types/api'

type Row = [label: string, metric: Metric, unit: 'days' | 'percent']

export function ReportsPage() {
  const { t } = useTranslation()
  const format = useFormat()
  const [params, setParams] = useSearchParams()
  const from = params.get('from') ?? ''
  const to = params.get('to') ?? ''
  const report = useReport(from, to)

  function change(name: string, value: string) {
    setParams((current) => {
      const next = new URLSearchParams(current)
      if (value) next.set(name, value)
      else next.delete(name)
      return next
    })
  }

  return (
    <>
      <PageHeader title={t('reports.title')} subtitle={t('reports.intro')} />
      <div className="mb-6 grid max-w-xl gap-4 sm:grid-cols-2">
        <TextField
          type="date"
          label={t('reports.from')}
          value={from}
          onChange={(event) => change('from', event.target.value)}
        />
        <TextField
          type="date"
          label={t('reports.to')}
          value={to}
          onChange={(event) => change('to', event.target.value)}
        />
      </div>
      {report.isPending ? (
        <Loading />
      ) : report.isError ? (
        <ErrorState error={report.error} retry={() => void report.refetch()} />
      ) : (
        <div className="space-y-6">
          <p className="text-lg">
            {t('reports.overdue')}: <strong>{format.number(report.data.currently_overdue)}</strong>
          </p>
          {sections(report.data).map(([title, rows]) => (
            <MetricTable key={title} title={t(`reports.${title}`)} rows={rows} />
          ))}
        </div>
      )}
    </>
  )
}

function sections(r: ReportMetrics): [string, Row[]][] {
  return [
    [
      'processing',
      [
        ['average', r.average_processing_days, 'days'],
        ['median', r.median_processing_days, 'days'],
      ],
    ],
    [
      'stages',
      (['clerk', 'reviewer', 'officer', 'applicant'] as const).map((stage) => [
        stage,
        r.average_stage_days[stage],
        'days',
      ]),
    ],
    [
      'quality',
      [
        ['withinDeadline', r.decided_within_deadline_percent, 'percent'],
        ['returned', r.returned_percent, 'percent'],
        ['complete', r.complete_at_first_submission_percent, 'percent'],
      ],
    ],
    [
      'ai',
      [
        ['aiConfirmed', r.ai_findings_confirmed_percent, 'percent'],
        ['aiIgnored', r.ai_findings_ignored_percent, 'percent'],
      ],
    ],
  ]
}

function MetricTable({ title, rows }: { title: string; rows: Row[] }) {
  const { t } = useTranslation()
  const format = useFormat()
  const show = (value: number, unit: Row[2]) =>
    unit === 'days' ? format.count('common.days', value) : `${format.number(value)}%`
  return (
    <div className="overflow-hidden rounded-lg border border-line bg-white">
      <table className="w-full text-left">
        <caption className="border-b border-line px-4 py-3 text-left text-lg font-semibold">
          {title}
        </caption>
        <thead className="sr-only">
          <tr>
            <th scope="col">{t('reports.measure')}</th>
            <th scope="col">{t('reports.value')}</th>
            <th scope="col">{t('reports.basis')}</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {rows.map(([label, metric, unit]) => (
            <tr key={label} className="[&>*]:px-4 [&>*]:py-3">
              <th scope="row" className="font-normal">
                {t(`reports.${label}`)}
              </th>
              <td className="text-right font-semibold whitespace-nowrap">
                {metric.value === null ? t('reports.noData') : show(metric.value, unit)}
              </td>
              <td className="hidden w-48 text-right text-sm text-muted sm:table-cell">
                {format.count(
                  label.startsWith('ai') ? 'reports.findings' : 'reports.sample',
                  metric.sample_size,
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
