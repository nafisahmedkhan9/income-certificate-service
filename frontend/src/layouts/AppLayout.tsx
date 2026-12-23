import {
  ChartColumn,
  CircleCheck,
  FileText,
  Inbox,
  LayoutDashboard,
  LogOut,
  Menu,
  Plus,
  Undo2,
  X,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Navigate, NavLink, Outlet, useLocation } from 'react-router'

import { LanguageSwitch } from '../components/LanguageSwitch'
import { Logo } from '../components/Logo'
import { ErrorState, Loading } from '../components/States'
import { useAuth, useCurrentUser } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { useErrorText } from '../hooks/useErrorText'
import { useFormat } from '../hooks/useFormat'

/** Requires a login, then shows the sidebar and the current page. */
export function AppLayout() {
  const { user, isLoading, error, retry, loggedOut } = useAuth()
  const location = useLocation()
  if (isLoading) return <Loading />
  if (error) {
    return (
      <div className="mx-auto max-w-lg p-6">
        <ErrorState error={error} retry={retry} />
      </div>
    )
  }
  if (!user) {
    // Come back here after logging in again, unless the officer chose to log out.
    const from = loggedOut ? undefined : location.pathname + location.search
    return <Navigate to="/login" replace state={{ from }} />
  }
  return <Shell />
}

function Shell() {
  const { t } = useTranslation()
  const { pathname } = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)
  const main = useRef<HTMLElement>(null)
  const firstRender = useRef(true)

  useEffect(() => {
    setMenuOpen(false)
    if (firstRender.current) {
      firstRender.current = false
      return
    }
    // Tell keyboard and screen-reader users that the page changed.
    main.current?.focus({ preventScroll: true })
    window.scrollTo(0, 0)
  }, [pathname])

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[17rem_minmax(0,1fr)]">
      <a
        href="#main"
        className="sr-only z-50 rounded bg-white px-4 py-2 focus:not-sr-only focus:fixed focus:top-3 focus:left-3"
      >
        {t('app.skipToContent')}
      </a>

      <header className="sticky top-0 z-30 flex items-center justify-between bg-brand-800 px-4 py-2 text-white lg:hidden">
        <Logo dark />
        <button
          type="button"
          onClick={() => setMenuOpen(true)}
          aria-label={t('common.menu')}
          aria-expanded={menuOpen}
          className="grid size-11 place-items-center rounded-md hover:bg-white/10"
        >
          <Menu aria-hidden />
        </button>
      </header>

      {menuOpen && <MobileMenu onClose={() => setMenuOpen(false)} />}
      <aside className="sticky top-0 hidden h-dvh overflow-y-auto bg-brand-800 text-white lg:block">
        <Sidebar />
      </aside>

      <div className="flex min-w-0 flex-col">
        <main
          id="main"
          ref={main}
          tabIndex={-1}
          className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8"
        >
          <Outlet />
        </main>
        <footer className="border-t border-line px-4 py-3 text-center text-sm text-muted">
          {t('app.prototype')}
        </footer>
      </div>
    </div>
  )
}

function MobileMenu({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation()
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const dialog = ref.current
    if (dialog && !dialog.open) dialog.showModal()
    return () => dialog?.close()
  }, [])
  return (
    <dialog
      ref={ref}
      aria-label={t('nav.main')}
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
      onClick={(event) => {
        if (event.target === ref.current) onClose() // the area beside the menu
      }}
      className="m-0 h-dvh max-h-none w-[min(19rem,88vw)] max-w-none bg-brand-800 text-white backdrop:bg-black/50 lg:hidden"
    >
      <button
        type="button"
        onClick={onClose}
        aria-label={t('common.close')}
        className="absolute top-3 right-3 grid size-11 place-items-center rounded-md hover:bg-white/10"
      >
        <X aria-hidden />
      </button>
      <Sidebar />
    </dialog>
  )
}

function Sidebar() {
  const { t } = useTranslation()
  const { logout } = useAuth()
  const user = useCurrentUser()
  const format = useFormat()
  const toast = useToast()
  const errorText = useErrorText()
  const [leaving, setLeaving] = useState(false)

  const links = [
    { to: '/', label: 'dashboard', Icon: LayoutDashboard },
    { to: '/queue/pending', label: 'pending', Icon: Inbox },
    { to: '/applications', label: 'applications', Icon: FileText },
    { to: '/queue/returned', label: 'returned', Icon: Undo2 },
    { to: '/queue/completed', label: 'completed', Icon: CircleCheck },
    ...(user.role === 'clerk'
      ? [{ to: '/applications/new', label: 'register', Icon: Plus }]
      : []),
    { to: '/reports', label: 'reports', Icon: ChartColumn },
  ]

  async function leave() {
    setLeaving(true)
    try {
      await logout()
    } catch (error) {
      toast(errorText(error), 'error')
      setLeaving(false)
    }
  }

  return (
    <div className="flex min-h-full flex-col p-4">
      <Logo dark />
      <nav aria-label={t('nav.main')} className="mt-6 flex-1">
        <ul className="space-y-1">
          {links.map(({ to, label, Icon }) => (
            <li key={to}>
              <NavLink
                to={to}
                end
                className={({ isActive }) =>
                  `flex min-h-11 items-center gap-3 rounded-md px-3 py-2 ${
                    isActive ? 'bg-white font-semibold text-brand-900' : 'hover:bg-white/10'
                  }`
                }
              >
                <Icon aria-hidden className="size-5 shrink-0" />
                {t(`nav.${label}`)}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <div className="mt-6 space-y-4 border-t border-white/20 pt-4">
        <LanguageSwitch dark />
        <div className="px-1">
          <p className="font-semibold">{format.name(user)}</p>
          <p className="text-sm text-brand-100">{t(`role.${user.role}`)}</p>
        </div>
        <button
          type="button"
          onClick={() => void leave()}
          disabled={leaving}
          className="flex min-h-11 w-full items-center gap-3 rounded-md px-3 py-2 hover:bg-white/10"
        >
          <LogOut aria-hidden className="size-5" />
          {t('nav.logout')}
        </button>
      </div>
    </div>
  )
}
