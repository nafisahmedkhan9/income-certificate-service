import type { RouteObject } from 'react-router'

import { Loading } from './components/States'
import { AppLayout } from './layouts/AppLayout'
import { ApplicationDetailPage } from './pages/ApplicationDetailPage'
import { ApplicationsPage } from './pages/ApplicationsPage'
import { CrashPage } from './pages/CrashPage'
import { DashboardPage } from './pages/DashboardPage'
import { LoginPage } from './pages/LoginPage'
import { NotFoundPage } from './pages/NotFoundPage'

// Loaded when first opened, to keep the initial download small.
const form = (mode: 'register' | 'edit' | 'resubmit') => async () => {
  const { ApplicationFormPage } = await import('./pages/ApplicationFormPage')
  return { element: <ApplicationFormPage key={mode} mode={mode} /> }
}

export const routes: RouteObject[] = [
  {
    errorElement: <CrashPage />,
    hydrateFallbackElement: <Loading />,
    children: [
      { path: '/login', element: <LoginPage /> },
      {
        element: <AppLayout />,
        children: [
          { path: '/', element: <DashboardPage /> },
          { path: '/applications', element: <ApplicationsPage key="all" view="all" /> },
          { path: '/queue/pending', element: <ApplicationsPage key="pending" view="pending" /> },
          { path: '/queue/returned', element: <ApplicationsPage key="returned" view="returned" /> },
          { path: '/queue/completed', element: <ApplicationsPage key="completed" view="completed" /> },
          { path: '/applications/new', lazy: form('register') },
          { path: '/applications/:id', element: <ApplicationDetailPage /> },
          { path: '/applications/:id/edit', lazy: form('edit') },
          { path: '/applications/:id/resubmit', lazy: form('resubmit') },
          {
            path: '/reports',
            lazy: async () => ({ Component: (await import('./pages/ReportsPage')).ReportsPage }),
          },
          { path: '*', element: <NotFoundPage /> },
        ],
      },
    ],
  },
]
