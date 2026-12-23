import { Plus, Trash2 } from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, Navigate, useNavigate, useParams } from 'react-router'

import {
  useApplication,
  useRefreshApplications,
  useRegister,
  useUpdateApplication,
  useWorkflow,
} from '../api/applications'
import { ApiError } from '../api/client'
import { Button, buttonClass } from '../components/Button'
import { Checkbox, SelectField, TextArea, TextField } from '../components/Field'
import { PageHeader } from '../components/PageHeader'
import { Card, ErrorState, Loading, Notice } from '../components/States'
import { useCurrentUser } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import {
  emptyForm,
  formFrom,
  newMember,
  readForm,
  serverErrors,
  type ApplicationForm,
  type FormErrors,
  type MemberForm,
} from '../features/applications/formModel'
import { MIN_REMARKS } from '../features/workflow/ActionDialog'
import { useErrorText } from '../hooks/useErrorText'
import { useFormat } from '../hooks/useFormat'
import {
  APPLICANT_CATEGORIES,
  PURPOSES,
  RELATIONSHIPS,
  type ApplicationDetail,
  type ApplicationInput,
} from '../types/api'
import { readDraft, writeDraft } from '../utils/drafts'

type Mode = 'register' | 'edit' | 'resubmit'

/** One form for registering, correcting, and recording an applicant's resubmission. */
export function ApplicationFormPage({ mode }: { mode: Mode }) {
  const user = useCurrentUser()
  const id = Number(useParams().id)
  if (mode === 'register') {
    return user.role === 'clerk' ? <Form mode={mode} /> : <Navigate to="/" replace />
  }
  return <ExistingForm mode={mode} id={id} />
}

function ExistingForm({ mode, id }: { mode: 'edit' | 'resubmit'; id: number }) {
  const query = useApplication(id)
  const saved = useRef(false)
  if (query.isPending) return <Loading />
  if (query.isError) {
    return <ErrorState error={query.error} retry={() => void query.refetch()} />
  }
  // Opened by link when the action is no longer available.
  if (!query.data.allowed_actions.includes(mode) && !saved.current) {
    return <Navigate to={`/applications/${id}`} replace />
  }
  return <Form mode={mode} application={query.data} onSaved={() => (saved.current = true)} />
}

function Form({
  mode,
  application,
  onSaved,
}: {
  mode: Mode
  application?: ApplicationDetail
  onSaved?: () => void
}) {
  const { t } = useTranslation()
  const format = useFormat()
  const navigate = useNavigate()
  const toast = useToast()
  const errorText = useErrorText()
  const refresh = useRefreshApplications()
  const register = useRegister()
  const update = useUpdateApplication(application?.id ?? 0)
  const workflow = useWorkflow(application?.id ?? 0)
  const draftKey = `${application?.id}.resubmit`

  const [form, setForm] = useState<ApplicationForm>(() =>
    application ? formFrom(application) : emptyForm(),
  )
  const [remarks, setRemarks] = useState(() => (mode === 'resubmit' ? readDraft(draftKey) : ''))
  const [errors, setErrors] = useState<FormErrors>({})
  const [failure, setFailure] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)
  const element = useRef<HTMLFormElement>(null)

  useEffect(() => {
    // Take the officer to the first problem.
    if (Object.keys(errors).length) {
      element.current?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus()
    }
  }, [errors])

  function send(input: ApplicationInput): Promise<ApplicationDetail> {
    if (mode === 'register' || !application) return register.mutateAsync(input)
    const { version } = application
    if (mode === 'edit') return update.mutateAsync({ ...input, version })
    return workflow.mutateAsync({ action: 'resubmit', body: { version, remarks, changes: input } })
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    const { errors: found, input } = readForm(form)
    if (mode === 'resubmit' && [...remarks.trim()].length < MIN_REMARKS) found.remarks = 'too_short'
    setErrors(found)
    setFailure(null)
    if (Object.keys(found).length) return
    setBusy(true)
    try {
      onSaved?.()
      const result = await send(input)
      if (mode === 'resubmit') writeDraft(draftKey, '')
      toast(
        t({ register: 'form.registered', edit: 'form.saved', resubmit: 'workflow.done.resubmit' }[mode]),
      )
      const tab = mode === 'edit' ? 'applicant' : 'documents'
      await navigate(`/applications/${result.id}?tab=${tab}`, { replace: true })
    } catch (error) {
      setBusy(false)
      setFailure(error)
      if (error instanceof ApiError) {
        setErrors(serverErrors(error.issues))
        if (error.code === 'STALE_VERSION') void refresh()
      }
    }
  }

  const set = <K extends keyof ApplicationForm>(name: K, value: ApplicationForm[K]) =>
    setForm((current) => ({ ...current, [name]: value }))
  const setMember = (index: number, change: Partial<MemberForm>) =>
    set(
      'family_members',
      form.family_members.map((m, i) => (i === index ? { ...m, ...change } : m)),
    )
  const errorFor = (path: string) =>
    errors[path] && t(`validation.${errors[path]}`, { number: format.number(MIN_REMARKS) })

  type TextName = Exclude<
    keyof ApplicationForm,
    'family_members' | 'applicant_is_minor' | 'purpose' | 'applicant_category'
  >
  const text = (name: TextName, props: Partial<Parameters<typeof TextField>[0]> = {}) => (
    <TextField
      label={t(`field.${name}`)}
      value={form[name]}
      onChange={(event) => set(name, event.target.value)}
      error={errorFor(name)}
      maxLength={120}
      {...props}
    />
  )

  const cancelTo = application ? `/applications/${application.id}` : '/'
  return (
    <>
      <PageHeader
        title={t(`form.${mode}Title`)}
        subtitle={
          <>
            {application && (
              <span className="block font-medium text-ink">
                {application.applicant_name} · {application.reference_number}
              </span>
            )}
            {t(`form.${mode}Hint`)}
          </>
        }
      />
      <form
        ref={element}
        noValidate
        onSubmit={(event) => void submit(event)}
        className="max-w-4xl space-y-5"
      >
        {mode === 'resubmit' && (
          <Card>
            <TextArea
              label={t('field.remarks')}
              hint={t('workflow.remarksHint')}
              value={remarks}
              maxLength={2000}
              onChange={(event) => {
                setRemarks(event.target.value)
                writeDraft(draftKey, event.target.value)
              }}
              error={errorFor('remarks')}
            />
          </Card>
        )}

        <Card title={t('form.applicantSection')}>
          <div className="grid gap-4 sm:grid-cols-2">
            {text('applicant_name')}
            <SelectField
              label={t('field.applicant_category')}
              value={form.applicant_category}
              onChange={(event) =>
                set('applicant_category', event.target.value as ApplicationForm['applicant_category'])
              }
              error={errorFor('applicant_category')}
            >
              <option value="">{t('form.choose')}</option>
              {APPLICANT_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {t(`applicantCategory.${c}`)}
                </option>
              ))}
            </SelectField>
            <div className="sm:col-span-2">{text('applicant_address', { maxLength: 500 })}</div>
            {text('village')}
            {text('taluka')}
            {text('district')}
            <div className="self-end">
              <Checkbox
                label={t('field.applicant_is_minor')}
                checked={form.applicant_is_minor}
                onChange={(event) => set('applicant_is_minor', event.target.checked)}
              />
            </div>
          </div>
        </Card>

        <Card title={t('form.certificateSection')}>
          <div className="grid gap-4 sm:grid-cols-2">
            <SelectField
              label={t('field.purpose')}
              value={form.purpose}
              onChange={(event) => set('purpose', event.target.value as ApplicationForm['purpose'])}
              error={errorFor('purpose')}
            >
              <option value="">{t('form.choose')}</option>
              {PURPOSES.map((p) => (
                <option key={p} value={p}>
                  {t(`purpose.${p}`)}
                </option>
              ))}
            </SelectField>
            {text('purpose_details', { optional: true, maxLength: 500 })}
            {text('income_year', { hint: t('form.incomeYearHint'), maxLength: 7 })}
            {text('annual_family_income', { inputMode: 'numeric' })}
            {text('family_size', { inputMode: 'numeric' })}
            {text('payment_reference', { optional: true })}
          </div>
        </Card>

        <Card title={t('form.familySection')}>
          <p className="mb-4 text-muted">{t('form.familyHint')}</p>
          <div className="space-y-5">
            {form.family_members.map((member, index) => {
              const path = `family_members.${index}`
              const heading = t('form.member', { number: format.number(index + 1) })
              return (
                <fieldset key={member.key} className="rounded-lg border border-line p-4">
                  <legend className="px-1 font-semibold">{heading}</legend>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <TextField
                      label={t('field.name')}
                      value={member.name}
                      maxLength={120}
                      onChange={(event) => setMember(index, { name: event.target.value })}
                      error={errorFor(`${path}.name`)}
                    />
                    <SelectField
                      label={t('field.relationship')}
                      value={member.relationship}
                      onChange={(event) =>
                        setMember(index, {
                          relationship: event.target.value as MemberForm['relationship'],
                        })
                      }
                      error={errorFor(`${path}.relationship`)}
                    >
                      <option value="">{t('form.choose')}</option>
                      {RELATIONSHIPS.map((r) => (
                        <option key={r} value={r}>
                          {t(`relationship.${r}`)}
                        </option>
                      ))}
                    </SelectField>
                    <TextField
                      label={t('field.annual_income')}
                      inputMode="numeric"
                      value={member.annual_income}
                      onChange={(event) => setMember(index, { annual_income: event.target.value })}
                      error={errorFor(`${path}.annual_income`)}
                    />
                    <TextField
                      label={t('field.occupation')}
                      optional
                      value={member.occupation}
                      maxLength={120}
                      onChange={(event) => setMember(index, { occupation: event.target.value })}
                    />
                    <TextField
                      label={t('field.income_source')}
                      optional
                      value={member.income_source}
                      maxLength={120}
                      onChange={(event) => setMember(index, { income_source: event.target.value })}
                    />
                  </div>
                  {form.family_members.length > 1 && (
                    <Button
                      variant="plain"
                      className="mt-3"
                      aria-label={`${t('common.remove')}: ${heading}`}
                      onClick={() =>
                        set(
                          'family_members',
                          form.family_members.filter((_, i) => i !== index),
                        )
                      }
                    >
                      <Trash2 aria-hidden className="size-4" />
                      {t('common.remove')}
                    </Button>
                  )}
                </fieldset>
              )
            })}
          </div>
          <Button
            variant="secondary"
            className="mt-4"
            disabled={form.family_members.length >= 50}
            onClick={() => set('family_members', [...form.family_members, newMember()])}
          >
            <Plus aria-hidden className="size-4" />
            {t('form.addMember')}
          </Button>
        </Card>

        {(failure !== null || Object.keys(errors).length > 0) && (
          <div role="alert">
            <Notice tone="red">
              {failure !== null ? errorText(failure) : t('form.fixErrors')}
            </Notice>
          </div>
        )}
        <div className="flex flex-wrap justify-end gap-2">
          <Link to={cancelTo} className={buttonClass('secondary')}>
            {t('common.cancel')}
          </Link>
          <Button type="submit" busy={busy}>
            {t(mode === 'resubmit' ? 'workflow.resubmit' : 'common.save')}
          </Button>
        </div>
      </form>
    </>
  )
}
