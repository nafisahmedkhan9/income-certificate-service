import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'

import { useAIReviews } from '../../api/ai'
import { useRefreshApplications, useWorkflow, type WorkflowRequest } from '../../api/applications'
import { ApiError } from '../../api/client'
import { Button } from '../../components/Button'
import { Dialog } from '../../components/Dialog'
import { Checkbox, TextArea } from '../../components/Field'
import { Notice } from '../../components/States'
import { useToast } from '../../context/ToastContext'
import { useErrorText } from '../../hooks/useErrorText'
import { useFormat } from '../../hooks/useFormat'
import type { ApplicationDetail, WorkflowAction } from '../../types/api'
import { readDraft, writeDraft } from '../../utils/drafts'

export const MIN_REMARKS = 10
export type DialogAction = Exclude<WorkflowAction, 'resubmit'>

/** Confirms a workflow action and collects the remarks it needs. */
export function ActionDialog({
  application,
  action,
  onClose,
}: {
  application: ApplicationDetail
  action: DialogAction
  onClose: () => void
}) {
  const { t, i18n } = useTranslation()
  const format = useFormat()
  const toast = useToast()
  const errorText = useErrorText()
  const refresh = useRefreshApplications()
  const workflow = useWorkflow(application.id)
  const draftKey = `${application.id}.${action}`
  const [text, setText] = useState(() => readDraft(draftKey))
  const [acknowledged, setAcknowledged] = useState(false)
  const [showErrors, setShowErrors] = useState(false)

  const needsText = action !== 'start_review'
  const isReason = action === 'return' || action === 'reject'
  const continues = action === 'forward' || action === 'approve'
  const unresolved = continues
    ? application.checklist.filter((item) => item.required && item.state !== 'resolved')
    : []
  // Decisions that close the application are always written by the officer alone.
  const mayUseDraft =
    (action === 'forward' || action === 'return') && application.allowed_actions.includes('use_ai')
  const reviews = useAIReviews(application.id, mayUseDraft)
  const draft = mayUseDraft
    ? reviews.data?.find((r) => r.language === i18n.language && !r.outdated)?.draft_remarks
    : undefined
  const tooShort = needsText && [...text.trim()].length < MIN_REMARKS
  const unconfirmed = unresolved.length > 0 && !acknowledged
  const effect =
    action === 'forward' ? `forward_${application.stage}` : action

  function change(value: string) {
    setText(value)
    writeDraft(draftKey, value)
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    setShowErrors(true)
    if (tooShort || unconfirmed) return
    const body: WorkflowRequest['body'] = { version: application.version }
    if (isReason) body.reason = text
    else if (needsText) {
      body.remarks = text
      body.acknowledge_unresolved = acknowledged
    }
    try {
      // Awaited because the new status can remove this dialog before the request settles, and
      // callbacks passed to mutate() are skipped once a component is gone.
      await workflow.mutateAsync({ action, body })
      writeDraft(draftKey, '')
      toast(t(`workflow.done.${action}`))
      onClose()
    } catch (error) {
      // The page behind is out of date. Show the new state; the remarks are kept as a draft.
      if (
        error instanceof ApiError &&
        ['STALE_VERSION', 'INVALID_TRANSITION', 'NOT_ASSIGNED'].includes(error.code)
      ) {
        toast(errorText(error), 'error')
        void refresh()
        onClose()
      }
    }
  }

  return (
    <Dialog title={t(`workflow.title.${action}`)} onClose={onClose}>
      <form noValidate onSubmit={(event) => void submit(event)} className="space-y-4">
        <p className="font-medium">
          {application.applicant_name}
          <span className="block text-sm font-normal text-muted">
            {application.reference_number}
          </span>
        </p>
        <p>{t(`workflow.effect.${effect}`)}</p>
        {unresolved.length > 0 && (
          <Notice tone="amber">
            <p className="font-semibold">{t('workflow.unresolvedTitle')}</p>
            <ul className="my-2 list-disc pl-5">
              {unresolved.map((item) => (
                <li key={item.category}>
                  {t(`documentCategory.${item.category}`)}: {t(`documents.${item.state}`)}
                </li>
              ))}
            </ul>
            <Checkbox
              label={t('workflow.acknowledge')}
              checked={acknowledged}
              onChange={(event) => setAcknowledged(event.target.checked)}
              error={showErrors && unconfirmed ? t('workflow.acknowledgeRequired') : undefined}
            />
          </Notice>
        )}
        {needsText && (
          <TextArea
            label={t(isReason ? 'field.reason' : 'field.remarks')}
            hint={t('workflow.remarksHint')}
            value={text}
            maxLength={2000}
            onChange={(event) => change(event.target.value)}
            error={
              showErrors && tooShort
                ? t('validation.too_short', { number: format.number(MIN_REMARKS) })
                : undefined
            }
          />
        )}
        {draft && text === '' && (
          <Button variant="secondary" onClick={() => change(draft)}>
            {t('ai.useDraft')}
          </Button>
        )}
        {draft && text === draft && <p className="text-sm">{t('ai.checkDraft')}</p>}
        {workflow.isError && (
          <div role="alert">
            <Notice tone="red">{errorText(workflow.error)}</Notice>
          </div>
        )}
        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            {t('common.cancel')}
          </Button>
          <Button
            type="submit"
            variant={action === 'reject' ? 'danger' : 'primary'}
            busy={workflow.isPending}
          >
            {t(`workflow.${action}`)}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
