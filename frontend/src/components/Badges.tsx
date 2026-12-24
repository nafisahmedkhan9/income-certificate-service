import { CircleCheck, CircleX, Clock, TriangleAlert, Undo2 } from 'lucide-react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import type { ChecklistItem, Priority, Severity, Status, VerificationStatus } from '../types/api'

const TONES = {
  neutral: 'border-line bg-paper text-ink',
  green: 'border-brand-100 bg-brand-50 text-brand-800',
  amber: 'border-amber-300 bg-amber-50 text-amber-900',
  red: 'border-red-200 bg-red-50 text-red-800',
}
type Tone = keyof typeof TONES

function Badge({ tone, children }: { tone: Tone; children: ReactNode }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 text-sm font-medium whitespace-nowrap ${TONES[tone]}`}
    >
      {children}
    </span>
  )
}

export function StatusBadge({ status }: { status: Status }) {
  const { t } = useTranslation()
  const tone: Tone =
    status === 'approved'
      ? 'green'
      : status === 'rejected'
        ? 'red'
        : status === 'returned'
          ? 'amber'
          : 'neutral'
  const Icon = { approved: CircleCheck, rejected: CircleX, returned: Undo2 }[status as string]
  return (
    <Badge tone={tone}>
      {Icon && <Icon aria-hidden className="size-4" />}
      {t(`status.${status}`)}
    </Badge>
  )
}

export function PriorityBadge({ priority }: { priority: Priority }) {
  const { t } = useTranslation()
  if (priority === 'closed') return null
  const tone: Tone = { overdue: 'red', due_soon: 'amber', normal: 'neutral' }[priority] as Tone
  const Icon = { overdue: TriangleAlert, due_soon: Clock, normal: null }[priority]
  return (
    <Badge tone={tone}>
      {Icon && <Icon aria-hidden className="size-4" />}
      {t(`priority.${priority}`)}
    </Badge>
  )
}

export function VerificationBadge({ status }: { status: VerificationStatus }) {
  const { t } = useTranslation()
  const tone = {
    pending: 'neutral',
    verified: 'green',
    invalid: 'red',
    requires_clarification: 'amber',
    not_applicable: 'neutral',
  }[status] as Tone
  return <Badge tone={tone}>{t(`verification.${status}`)}</Badge>
}

export function SeverityBadge({ severity }: { severity: Severity }) {
  const { t } = useTranslation()
  const tone = { low: 'neutral', medium: 'amber', high: 'red' }[severity] as Tone
  return <Badge tone={tone}>{t(`ai.severity.${severity}`)}</Badge>
}

export function ChecklistBadge({ state }: { state: ChecklistItem['state'] }) {
  const { t } = useTranslation()
  const tone = { missing: 'amber', unresolved: 'neutral', resolved: 'green' }[state] as Tone
  return <Badge tone={tone}>{t(`documents.${state}`)}</Badge>
}
