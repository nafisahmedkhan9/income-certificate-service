import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Navigate, useLocation } from 'react-router'

import { Button } from '../components/Button'
import { TextField } from '../components/Field'
import { LanguageSwitch } from '../components/LanguageSwitch'
import { Logo } from '../components/Logo'
import { Loading, Notice } from '../components/States'
import { useAuth } from '../context/AuthContext'
import { useErrorText } from '../hooks/useErrorText'
import { useTitle } from '../hooks/useTitle'

const DEMO_PASSWORD = 'Demo@12345'
const DEMO_ROLES = ['clerk', 'reviewer', 'officer'] as const

export function LoginPage() {
  const { t } = useTranslation()
  const { user, isLoading, expired, login } = useAuth()
  const errorText = useErrorText()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showErrors, setShowErrors] = useState(false)
  const [error, setError] = useState<unknown>(null)
  const [busy, setBusy] = useState(false)
  useTitle(t('login.title'))

  if (isLoading) return <Loading />
  if (user) {
    const from = (location.state as { from?: string } | null)?.from
    return <Navigate to={from ?? '/'} replace />
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    setShowErrors(true)
    if (!email.trim() || !password) return
    setBusy(true)
    setError(null)
    try {
      await login(email, password)
    } catch (failure) {
      setError(failure)
      setBusy(false)
    }
  }

  const required = (value: string) =>
    showErrors && !value.trim() ? t('validation.required') : undefined

  return (
    <main className="grid min-h-dvh place-items-center px-4 py-8">
      <div className="w-full max-w-md">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
          <Logo />
          <LanguageSwitch />
        </div>
        <div className="rounded-lg border border-line bg-white p-5 sm:p-7">
          <h1 className="text-2xl font-bold">{t('login.title')}</h1>
          {expired && (
            <div className="mt-4">
              <Notice tone="amber">{t('login.expired')}</Notice>
            </div>
          )}
          <form noValidate onSubmit={(event) => void submit(event)} className="mt-5 space-y-4">
            <TextField
              label={t('login.email')}
              type="email"
              autoComplete="username"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              error={required(email)}
            />
            <TextField
              label={t('login.password')}
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              error={required(password)}
            />
            {error !== null && (
              <div role="alert">
                <Notice tone="red">{errorText(error)}</Notice>
              </div>
            )}
            <Button type="submit" busy={busy} className="w-full">
              {t(busy ? 'login.submitting' : 'login.submit')}
            </Button>
          </form>
          <div className="mt-6 border-t border-line pt-5">
            <h2 className="font-semibold">{t('login.demo')}</h2>
            <p className="text-sm text-muted">{t('login.demoHint')}</p>
            <div className="mt-3 grid gap-2">
              {DEMO_ROLES.map((role) => (
                <Button
                  key={role}
                  variant="secondary"
                  onClick={() => {
                    setEmail(`${role}@sevasetu.demo`)
                    setPassword(DEMO_PASSWORD)
                  }}
                >
                  {t(`role.${role}`)}
                </Button>
              ))}
            </div>
          </div>
        </div>
        <p className="mt-4 text-center text-sm text-muted">{t('app.prototype')}</p>
      </div>
    </main>
  )
}
