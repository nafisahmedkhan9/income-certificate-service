import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { ChecklistBadge, VerificationBadge } from '../../components/Badges'
import { Button, buttonClass } from '../../components/Button'
import { Card } from '../../components/States'
import { useFormat } from '../../hooks/useFormat'
import type { ApplicationDetail, ChecklistItem, DocumentRecord } from '../../types/api'
import { UploadDialog } from './UploadDialog'
import { VerifyDialog } from './VerifyDialog'

type Open =
  | { kind: 'upload'; item: ChecklistItem; replaces?: DocumentRecord }
  | { kind: 'verify'; document: DocumentRecord }

export function DocumentChecklist({ application }: { application: ApplicationDetail }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState<Open | null>(null)
  const canUpload = application.allowed_actions.includes('upload_document')
  const canVerify = application.allowed_actions.includes('verify_document')

  return (
    <div className="space-y-4">
      <p className="text-muted">{t('documents.intro')}</p>
      {application.checklist.map((item) => (
        <Card key={item.category}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-lg font-semibold">
              {t(`documentCategory.${item.category}`)}{' '}
              <span className="text-sm font-normal text-muted">
                ({t(item.required ? 'documents.required' : 'documents.notRequired')})
              </span>
            </h3>
            {item.required && <ChecklistBadge state={item.state} />}
          </div>
          {item.documents.length > 0 && (
            <ul className="mt-3 divide-y divide-line border-t border-line">
              {item.documents.map((document) => (
                <DocumentRow
                  key={document.id}
                  document={document}
                  onVerify={canVerify ? () => setOpen({ kind: 'verify', document }) : undefined}
                  onReplace={
                    canUpload && document.has_file
                      ? () => setOpen({ kind: 'upload', item, replaces: document })
                      : undefined
                  }
                />
              ))}
            </ul>
          )}
          {canUpload && (
            <Button
              variant="secondary"
              className="mt-3"
              aria-label={`${t('documents.upload')}: ${t(`documentCategory.${item.category}`)}`}
              onClick={() => setOpen({ kind: 'upload', item })}
            >
              {t('documents.upload')}
            </Button>
          )}
        </Card>
      ))}
      {open?.kind === 'upload' && (
        <UploadDialog
          applicationId={application.id}
          item={open.item}
          replaces={open.replaces}
          onClose={() => setOpen(null)}
        />
      )}
      {open?.kind === 'verify' && (
        <VerifyDialog document={open.document} onClose={() => setOpen(null)} />
      )}
    </div>
  )
}

function DocumentRow({
  document,
  onVerify,
  onReplace,
}: {
  document: DocumentRecord
  onVerify?: () => void
  onReplace?: () => void
}) {
  const { t } = useTranslation()
  const format = useFormat()
  const label = document.document_type
    ? t(`documentType.${document.document_type}`, { defaultValue: document.document_type })
    : t('documents.missing')
  return (
    <li className="flex flex-wrap items-start justify-between gap-3 py-3">
      <div className="min-w-0 flex-1 basis-64">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-medium">{label}</span>
          <VerificationBadge status={document.verification_status} />
        </div>
        {document.file_name && (
          <p className="text-sm break-all text-muted">
            {document.file_name}
            {document.uploaded_at && (
              <> · {t('documents.uploadedOn', { date: format.date(document.uploaded_at) })}</>
            )}
          </p>
        )}
        {document.remarks && <p className="mt-1">{document.remarks}</p>}
        {document.verified_by && document.verified_at && (
          <p className="text-sm text-muted">
            {t('documents.checkedBy', {
              name: format.name(document.verified_by),
              date: format.dateTime(document.verified_at),
            })}
          </p>
        )}
      </div>
      <div className="flex flex-wrap gap-2">
        {document.has_file && (
          <a
            href={`/api/documents/${document.id}/file`}
            target="_blank"
            rel="noreferrer"
            aria-label={`${t('common.view')}: ${label} (${t('documents.opensNewTab')})`}
            className={buttonClass('secondary')}
          >
            {t('common.view')}
          </a>
        )}
        {onReplace && (
          <Button
            variant="secondary"
            onClick={onReplace}
            aria-label={`${t('documents.replace')}: ${label}`}
          >
            {t('documents.replace')}
          </Button>
        )}
        {onVerify && (
          <Button onClick={onVerify} aria-label={`${t('documents.check')}: ${label}`}>
            {t('documents.check')}
          </Button>
        )}
      </div>
    </li>
  )
}
