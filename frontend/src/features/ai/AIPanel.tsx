import { Sparkles } from 'lucide-react'
import { useTranslation } from 'react-i18next'

import { useAIReviews, useAskAI, useFindingFeedback } from '../../api/ai'
import { SeverityBadge } from '../../components/Badges'
import { Button } from '../../components/Button'
import { Card, EmptyState, ErrorState, Loading, Notice } from '../../components/States'
import { useErrorText } from '../../hooks/useErrorText'
import { useFormat } from '../../hooks/useFormat'
import {
  FEEDBACK_DECISIONS,
  type AIFinding,
  type AIReview,
  type ApplicationDetail,
} from '../../types/api'

/** Advice for the officer. Nothing here can act on the application. */
export function AIPanel({ application }: { application: ApplicationDetail }) {
  const { t, i18n } = useTranslation()
  const errorText = useErrorText()
  const reviews = useAIReviews(application.id)
  const ask = useAskAI(application.id)

  if (reviews.isPending) return <Loading />
  if (reviews.isError) {
    return <ErrorState error={reviews.error} retry={() => void reviews.refetch()} />
  }
  const review = reviews.data.find((r) => r.language === i18n.language)
  const canUse = application.allowed_actions.includes('use_ai')
  // An unchanged application would only return the same review.
  const canAsk = canUse && (!review || review.outdated || review.fallback_reason !== null)

  return (
    <div className="space-y-4">
      <Notice>
        <p className="flex gap-2">
          <Sparkles aria-hidden className="mt-0.5 size-5 shrink-0 text-brand-700" />
          {t('ai.intro')}
        </p>
        {canAsk && (
          <Button
            className="mt-3"
            busy={ask.isPending}
            onClick={() => ask.mutate(i18n.language)}
          >
            {t(ask.isPending ? 'ai.working' : review ? 'ai.askAgain' : 'ai.ask')}
          </Button>
        )}
      </Notice>
      {ask.isError && (
        <div role="alert">
          <Notice tone="red">{errorText(ask.error)}</Notice>
        </div>
      )}
      {review ? (
        <Review key={review.id} review={review} canRate={canUse} />
      ) : (
        <Card>
          <EmptyState title={t('ai.empty')} hint={canUse ? undefined : t('ai.notYours')} />
        </Card>
      )}
    </div>
  )
}

function Review({ review, canRate }: { review: AIReview; canRate: boolean }) {
  const { t } = useTranslation()
  const format = useFormat()
  return (
    <>
      {review.outdated && <Notice tone="amber">{t('ai.outdated')}</Notice>}
      {review.fallback_reason && (
        <Notice tone="amber">{t(`ai.fallback.${review.fallback_reason}`)}</Notice>
      )}
      <Card title={t('ai.summary')}>
        <p>{review.summary}</p>
        <p className="mt-4 text-sm text-muted">{t('ai.nextStep')}</p>
        <p className="font-medium">{review.suggested_next_step}</p>
        <p className="mt-4 text-sm text-muted">
          {t(`ai.provider.${review.provider}`)} · {t(`role.${review.officer.role}`)} ·{' '}
          {format.dateTime(review.created_at)}
        </p>
      </Card>
      <Card title={t('ai.findings')}>
        {review.findings.length === 0 ? (
          <p>{t('ai.noFindings')}</p>
        ) : (
          <ul className="divide-y divide-line">
            {review.findings.map((finding) => (
              <Finding key={finding.id} review={review} finding={finding} canRate={canRate} />
            ))}
          </ul>
        )}
      </Card>
      <Card title={t('ai.draft')}>
        <p className="whitespace-pre-line">{review.draft_remarks}</p>
        <p className="mt-2 text-sm text-muted">{t('ai.draftHint')}</p>
      </Card>
      <Card title={t('ai.limitations')}>
        <ul className="list-disc space-y-1 pl-5">
          {review.limitations.map((text) => (
            <li key={text}>{text}</li>
          ))}
        </ul>
        <p className="mt-3 font-semibold">{review.disclaimer}</p>
      </Card>
    </>
  )
}

function Finding({
  review,
  finding,
  canRate,
}: {
  review: AIReview
  finding: AIFinding
  canRate: boolean
}) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  const evidence = useEvidenceLabel()
  const feedback = useFindingFeedback(review.id)
  const decision = feedback.isPending ? feedback.variables.decision : finding.feedback?.decision
  return (
    <li className="space-y-1 py-4 first:pt-0 last:pb-0">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <SeverityBadge severity={finding.severity} />
        <span className="font-medium">{t(`ai.type.${finding.type}`)}</span>
        <span className="text-muted">{t(`ai.source.${finding.source}`)}</span>
      </div>
      <p className="font-medium">{finding.message}</p>
      <p>{finding.recommendation}</p>
      {finding.evidence_reference && (
        <p className="text-sm text-muted">
          {t('ai.evidence')}: {evidence(finding.evidence_reference)}
        </p>
      )}
      {canRate && !review.outdated ? (
        <div role="group" aria-label={t('ai.rate')} className="flex flex-wrap gap-2 pt-1">
          {FEEDBACK_DECISIONS.map((value) => (
            <Button
              key={value}
              variant="secondary"
              aria-pressed={decision === value}
              className="text-sm aria-pressed:border-brand-700 aria-pressed:bg-brand-50 aria-pressed:text-brand-800"
              disabled={feedback.isPending}
              onClick={() => feedback.mutate({ findingId: finding.id, decision: value })}
            >
              {t(`ai.rateAs.${value}`)}
            </Button>
          ))}
        </div>
      ) : (
        decision && (
          <p className="text-sm">
            {t('ai.rated')}: {t(`ai.decision.${decision}`)}
          </p>
        )
      )}
      {feedback.isError && (
        <p role="alert" className="text-sm font-medium text-red-800">
          {errorText(feedback.error)}
        </p>
      )}
    </li>
  )
}

/** Names the record a finding points to, such as "document:income_proof" or "remark:2". */
function useEvidenceLabel() {
  const { t } = useTranslation()
  const format = useFormat()
  return (reference: string) => {
    const [kind, value] = reference.split(':') as [string, string?]
    if (value === undefined) return t(`field.${kind}`)
    if (kind === 'document') return t(`documentCategory.${value}`)
    const number = format.number(Number(value))
    if (kind === 'member') return t('form.member', { number })
    return t(kind === 'remark' ? 'ai.remark' : 'ai.correction', { number })
  }
}
