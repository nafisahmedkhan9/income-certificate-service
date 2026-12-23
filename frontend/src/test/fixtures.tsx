import { render } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { createMemoryRouter, RouterProvider } from 'react-router'

import { Providers } from '../Providers'
import { routes } from '../routes'
import type { ApplicationDetail, ApplicationSummary, Role, User } from '../types/api'
import { server } from './server'

export const user = (role: Role): User => ({
  id: 1,
  name: 'Asha Kamble',
  name_mr: 'आशा कांबळे',
  email: `${role}@sevasetu.demo`,
  role,
  is_active: true,
})

export const summary = (changes: Partial<ApplicationSummary> = {}): ApplicationSummary => ({
  id: 7,
  reference_number: 'DEMO-INC-2026-0007',
  applicant_name: 'दत्तात्रय काळे',
  village: 'माण',
  taluka: 'मुळशी',
  purpose: 'education',
  annual_family_income: 150000,
  status: 'clerk_review',
  stage: 'clerk',
  priority: 'overdue',
  submitted_at: '2026-12-01T06:00:00Z',
  due_at: '2026-12-16T18:29:59Z',
  decided_at: null,
  days_pending: 20,
  assigned_to: { id: 1, name: 'Asha Kamble', name_mr: 'आशा कांबळे', role: 'clerk' },
  last_remarks: null,
  ...changes,
})

export const detail = (changes: Partial<ApplicationDetail> = {}): ApplicationDetail => ({
  ...summary(),
  version: 4,
  applicant_address: 'घर क्र. ७',
  district: 'पुणे',
  income_year: '2025-26',
  family_size: 1,
  purpose_details: null,
  applicant_category: 'landowner',
  applicant_is_minor: false,
  payment_reference: null,
  family_members: [
    {
      id: 1,
      name: 'दत्तात्रय काळे',
      relationship: 'self',
      occupation: null,
      annual_income: 150000,
      income_source: null,
    },
  ],
  checklist: [],
  corrections: [],
  allowed_actions: [],
  ...changes,
})

/** Answers GET requests with fixed data. */
export function serve(responses: Record<string, unknown>) {
  server.use(
    ...Object.entries(responses).map(([path, body]) =>
      http.get(`*/api${path}`, () => HttpResponse.json(body as never)),
    ),
  )
}

export function failure(status: number, code: string, errors: unknown[] = []) {
  return HttpResponse.json({ detail: 'Server text in English', code, errors }, { status })
}

export function open(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(
    <Providers>
      <RouterProvider router={router} />
    </Providers>,
  )
  return router
}
