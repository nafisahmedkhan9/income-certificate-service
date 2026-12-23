import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router'

import { Button, type ButtonVariant } from '../../components/Button'
import type { ApplicationDetail, WorkflowAction } from '../../types/api'
import { ActionDialog, type DialogAction } from './ActionDialog'

// Order and style of the buttons. Which ones appear is decided by the backend.
const BUTTONS: [WorkflowAction, ButtonVariant][] = [
  ['start_review', 'primary'],
  ['approve', 'primary'],
  ['forward', 'primary'],
  ['resubmit', 'primary'],
  ['return', 'secondary'],
  ['reject', 'danger'],
]

export function ActionBar({ application }: { application: ApplicationDetail }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const [open, setOpen] = useState<DialogAction | null>(null)
  const available = BUTTONS.filter(([action]) => application.allowed_actions.includes(action))

  if (available.length === 0) {
    return application.stage === 'closed' ? null : (
      <p className="text-sm text-muted">{t('detail.notYours')}</p>
    )
  }
  return (
    <>
      <div
        role="group"
        aria-label={t('workflow.actions')}
        className="fixed inset-x-0 bottom-0 z-20 flex flex-wrap gap-2 border-t border-line bg-white p-3 lg:static lg:border-0 lg:bg-transparent lg:p-0"
      >
        {available.map(([action, variant]) => (
          <Button
            key={action}
            variant={variant}
            className="flex-1 lg:flex-none"
            onClick={() =>
              action === 'resubmit'
                ? void navigate(`/applications/${application.id}/resubmit`)
                : setOpen(action)
            }
          >
            {t(`workflow.${action}`)}
          </Button>
        ))}
      </div>
      {open && (
        <ActionDialog application={application} action={open} onClose={() => setOpen(null)} />
      )}
    </>
  )
}
