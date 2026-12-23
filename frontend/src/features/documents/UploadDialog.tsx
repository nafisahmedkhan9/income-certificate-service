import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'

import { useUploadDocument } from '../../api/applications'
import { Button } from '../../components/Button'
import { Dialog } from '../../components/Dialog'
import { SelectField, TextField } from '../../components/Field'
import { Notice } from '../../components/States'
import { useToast } from '../../context/ToastContext'
import { useErrorText } from '../../hooks/useErrorText'
import type { ChecklistItem, DocumentRecord } from '../../types/api'

const MAX_BYTES = 4 * 1024 * 1024
const TYPES = ['application/pdf', 'image/jpeg', 'image/png']

export function UploadDialog({
  applicationId,
  item,
  replaces,
  onClose,
}: {
  applicationId: number
  item: ChecklistItem
  replaces?: DocumentRecord
  onClose: () => void
}) {
  const { t } = useTranslation()
  const toast = useToast()
  const errorText = useErrorText()
  const upload = useUploadDocument(applicationId)
  const only = item.accepted_types.length === 1 ? item.accepted_types[0]! : ''
  const [type, setType] = useState(replaces?.document_type ?? only)
  const [file, setFile] = useState<File | null>(null)
  const [showErrors, setShowErrors] = useState(false)

  const fileError = !file
    ? 'required'
    : !TYPES.includes(file.type)
      ? 'file_type'
      : file.size > MAX_BYTES
        ? 'file_size'
        : null

  async function submit(event: FormEvent) {
    event.preventDefault()
    setShowErrors(true)
    if (!type || !file || fileError) return
    try {
      await upload.mutateAsync({ file, category: item.category, documentType: type, replacesId: replaces?.id })
      toast(t('documents.uploaded'))
      onClose()
    } catch {
      // Shown in the dialog through upload.error
    }
  }

  const category = t(`documentCategory.${item.category}`)
  return (
    <Dialog
      title={t(replaces ? 'documents.replaceTitle' : 'documents.uploadTitle', { category })}
      onClose={onClose}
    >
      <form noValidate onSubmit={(event) => void submit(event)} className="space-y-4">
        {replaces && <p className="text-muted">{t('documents.replaceNote')}</p>}
        <SelectField
          label={t('field.document_type')}
          value={type}
          onChange={(event) => setType(event.target.value)}
          error={showErrors && !type ? t('validation.required') : undefined}
        >
          <option value="">{t('documents.chooseType')}</option>
          {item.accepted_types.map((code) => (
            <option key={code} value={code}>
              {t(`documentType.${code}`, { defaultValue: code })}
            </option>
          ))}
        </SelectField>
        <TextField
          type="file"
          accept=".pdf,.jpg,.jpeg,.png"
          label={t('field.file')}
          hint={t('documents.fileHint')}
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          error={showErrors && fileError ? t(`validation.${fileError}`) : undefined}
        />
        {upload.isError && (
          <div role="alert">
            <Notice tone="red">{errorText(upload.error)}</Notice>
          </div>
        )}
        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            {t('common.cancel')}
          </Button>
          <Button type="submit" busy={upload.isPending}>
            {t('documents.upload')}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
