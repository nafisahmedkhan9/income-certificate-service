import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'

import { useVerifyDocument } from '../../api/applications'
import { Button } from '../../components/Button'
import { Dialog } from '../../components/Dialog'
import { TextArea } from '../../components/Field'
import { Notice } from '../../components/States'
import { useToast } from '../../context/ToastContext'
import { useErrorText } from '../../hooks/useErrorText'
import type { DocumentRecord, VerificationStatus } from '../../types/api'
import { MIN_REMARKS } from '../workflow/ActionDialog'

const RESULTS: VerificationStatus[] = [
  'verified',
  'requires_clarification',
  'invalid',
  'not_applicable',
]

export function VerifyDialog({
  document,
  onClose,
}: {
  document: DocumentRecord
  onClose: () => void
}) {
  const { t } = useTranslation()
  const toast = useToast()
  const errorText = useErrorText()
  const verify = useVerifyDocument()
  const [status, setStatus] = useState<VerificationStatus | null>(
    document.verification_status === 'pending' ? null : document.verification_status,
  )
  const [remarks, setRemarks] = useState(document.remarks ?? '')
  const [showErrors, setShowErrors] = useState(false)

  const results = document.has_file ? RESULTS : RESULTS.filter((r) => r === 'not_applicable')
  const needsRemarks = status !== null && status !== 'verified'
  const tooShort = needsRemarks && [...remarks.trim()].length < MIN_REMARKS

  async function submit(event: FormEvent) {
    event.preventDefault()
    setShowErrors(true)
    if (!status || tooShort) return
    try {
      await verify.mutateAsync({ id: document.id, status, remarks: remarks.trim() || null })
      toast(t('documents.checked'))
      onClose()
    } catch {
      // Shown in the dialog through verify.error
    }
  }

  return (
    <Dialog
      title={t('documents.checkTitle', { category: t(`documentCategory.${document.category}`) })}
      onClose={onClose}
    >
      <form noValidate onSubmit={(event) => void submit(event)} className="space-y-4">
        <fieldset>
          <legend className="mb-1 font-medium">{t('documents.result')}</legend>
          <div className="grid gap-2 sm:grid-cols-2">
            {results.map((result) => (
              <label
                key={result}
                className="flex min-h-11 items-center gap-3 rounded-md border border-line px-3 has-checked:border-brand-700 has-checked:bg-brand-50"
              >
                <input
                  type="radio"
                  name="result"
                  checked={status === result}
                  onChange={() => setStatus(result)}
                  className="size-5 accent-brand-700"
                />
                {t(`verification.${result}`)}
              </label>
            ))}
          </div>
          {showErrors && !status && (
            <p role="alert" className="mt-1 text-sm font-medium text-red-800">
              {t('validation.required')}
            </p>
          )}
        </fieldset>
        <TextArea
          label={t('field.remarks')}
          optional={!needsRemarks}
          hint={needsRemarks ? t('documents.remarksRequired') : undefined}
          value={remarks}
          maxLength={2000}
          onChange={(event) => setRemarks(event.target.value)}
          error={showErrors && tooShort ? t('documents.remarksRequired') : undefined}
        />
        {verify.isError && (
          <div role="alert">
            <Notice tone="red">{errorText(verify.error)}</Notice>
          </div>
        )}
        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            {t('common.cancel')}
          </Button>
          <Button type="submit" busy={verify.isPending}>
            {t('common.save')}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
