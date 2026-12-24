import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'

import i18n from '../i18n'
import { detail, failure, open, serve, summary, user } from '../test/fixtures'
import { server } from '../test/server'
import type { AIReview, AllowedAction, ChecklistItem, HistoryEvent } from '../types/api'

const DASHBOARD = {
  '/dashboard/summary': {
    office: { total: 41, awaiting_correction: 42, approved: 43, rejected: 44, overdue: 45, due_soon: 46 },
    mine: { pending: 47, overdue: 48, due_soon: 49 },
  },
  '/dashboard/priority-applications': [summary()],
}
const missingIncome: ChecklistItem = {
  category: 'income_proof',
  required: true,
  state: 'missing',
  accepted_types: ['form_16'],
  documents: [],
}

describe('login', () => {
  it('shows a translated error, then opens the requested page', async () => {
    let attempts = 0
    server.use(
      http.get('*/api/auth/me', () => failure(401, 'NOT_AUTHENTICATED')),
      http.post('*/api/auth/login', () =>
        ++attempts === 1 ? failure(401, 'INVALID_CREDENTIALS') : HttpResponse.json(user('clerk')),
      ),
    )
    serve({ '/applications/7': detail() })
    const router = open('/applications/7')
    await userEvent.click(await screen.findByRole('button', { name: 'तहसील लिपिक' }))
    await userEvent.click(screen.getByRole('button', { name: 'लॉगिन करा' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('ई-मेल किंवा पासवर्ड चुकीचा आहे.')
    await userEvent.click(screen.getByRole('button', { name: 'लॉगिन करा' }))
    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent('दत्तात्रय काळे')
    expect(router.state.location.pathname).toBe('/applications/7')
  })

  it('does not send an empty form', async () => {
    server.use(http.get('*/api/auth/me', () => failure(401, 'NOT_AUTHENTICATED')))
    open('/login')
    await userEvent.click(await screen.findByRole('button', { name: 'लॉगिन करा' }))
    expect(screen.getByLabelText('ई-मेल')).toBeInvalid()
    expect(screen.getByLabelText('पासवर्ड')).toBeInvalid()
  })

  it('starts the next officer on the dashboard after logging out', async () => {
    server.use(
      http.get('*/api/auth/me', () => HttpResponse.json(user('clerk')), { once: true }),
      http.post('*/api/auth/logout', () => new HttpResponse(null, { status: 204 })),
      http.post('*/api/auth/login', () => HttpResponse.json(user('officer'))),
    )
    serve({ ...DASHBOARD, '/applications/7': detail() })
    sessionStorage.setItem('sevasetu.draft.7.forward', 'private remarks')
    const router = open('/applications/7')
    await userEvent.click(await screen.findByRole('button', { name: 'बाहेर पडा' }))
    await userEvent.click(await screen.findByRole('button', { name: 'नायब तहसीलदार' }))
    expect(sessionStorage).toHaveLength(0)
    await userEvent.click(screen.getByRole('button', { name: 'लॉगिन करा' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/'))
  })
})

describe('dashboard', () => {
  it('shows counts from the backend, separated by scope', async () => {
    serve({ '/auth/me': user('clerk'), ...DASHBOARD })
    await i18n.changeLanguage('en')
    open('/')
    const mine = await screen.findByRole('region', { name: 'My work' })
    expect(within(mine).getAllByRole('link').map((l) => l.textContent)).toEqual([
      'Pending with me47',
      'My overdue48',
      'My due soon49',
    ])
    const office = screen.getByRole('region', { name: 'Whole office' })
    expect(within(office).getAllByRole('link').map((l) => l.textContent)).toEqual([
      'Total applications41',
      'Awaiting correction42',
      'Approved43',
      'Rejected44',
      'Overdue45',
      'Due soon46',
    ])
  })

  it('switches language without reloading and remembers it', async () => {
    serve({ '/auth/me': user('clerk'), ...DASHBOARD })
    open('/')
    expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent('नमस्कार, आशा कांबळे')
    await userEvent.click(screen.getByRole('button', { name: 'English' }))
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Welcome, Asha Kamble')
    expect(localStorage.getItem('sevasetu.language')).toBe('en')
    expect(document.documentElement.lang).toBe('en')
  })

  it('offers registration only to the clerk', async () => {
    serve({ '/auth/me': user('reviewer'), ...DASHBOARD })
    open('/')
    await screen.findByRole('link', { name: 'अहवाल' })
    expect(screen.queryByRole('link', { name: 'अर्ज नोंदवा' })).not.toBeInTheDocument()
  })

  it('explains an unreachable server and recovers', async () => {
    serve({ '/auth/me': user('clerk'), ...DASHBOARD })
    server.use(
      http.get('*/api/dashboard/summary', () => failure(503, 'DATABASE_UNAVAILABLE'), { once: true }),
    )
    open('/')
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('सेवा सध्या उपलब्ध नाही.')
    await userEvent.click(within(alert).getByRole('button', { name: 'पुन्हा प्रयत्न करा' }))
    expect(await screen.findByText('४७')).toBeInTheDocument()
  })
})

describe('application list', () => {
  it('sends filters to the backend and keeps them in the address', async () => {
    const requests: URLSearchParams[] = []
    serve({
      '/auth/me': user('clerk'),
      '/applications/filter-options': { talukas: ['मुळशी'], villages: ['माण'] },
    })
    server.use(
      http.get('*/api/applications', ({ request }) => {
        requests.push(new URL(request.url).searchParams)
        return HttpResponse.json({ items: [summary()], total: 45, page: 1, page_size: 20 })
      }),
    )
    const router = open('/applications?page=2')
    const search = await screen.findByLabelText('अर्जदाराचे नाव किंवा अर्ज क्रमांक शोधा')
    await userEvent.type(search, 'काळे{Enter}')
    await userEvent.selectOptions(screen.getByLabelText('स्थिती'), 'returned')
    await waitFor(() => {
      const last = requests.at(-1)!
      expect([last.get('q'), last.getAll('status'), last.get('page')]).toEqual([
        'काळे',
        ['returned'],
        '1',
      ])
    })
    expect(new URLSearchParams(router.state.location.search).get('q')).toBe('काळे')
    expect(screen.getByText('पृष्ठ १ / ३')).toBeInTheDocument()
  })

  it('asks for only my pending work in the pending queue', async () => {
    let sent = new URLSearchParams()
    serve({ '/auth/me': user('clerk'), '/applications/filter-options': { talukas: [], villages: [] } })
    server.use(
      http.get('*/api/applications', ({ request }) => {
        sent = new URL(request.url).searchParams
        return HttpResponse.json({ items: [], total: 0, page: 1, page_size: 20 })
      }),
    )
    open('/queue/pending')
    expect(await screen.findByText('सध्या येथे एकही अर्ज नाही.')).toBeInTheDocument()
    expect(sent.get('scope')).toBe('mine')
    expect(sent.getAll('status')).not.toContain('returned')
  })
})

describe('workflow actions', () => {
  function openWith(allowed_actions: AllowedAction[], extra = {}) {
    serve({ '/auth/me': user('clerk'), '/applications/7': detail({ allowed_actions, ...extra }) })
    return open('/applications/7')
  }

  it.each<[AllowedAction[], string[]]>([
    [['start_review'], ['पडताळणी सुरू करा']],
    [['forward', 'return', 'edit'], ['पुढे पाठवा', 'दुरुस्तीसाठी परत पाठवा']],
    [['approve', 'reject', 'return'], ['मंजूर करा', 'दुरुस्तीसाठी परत पाठवा', 'नामंजूर करा']],
  ])('shows exactly what the backend allows: %s', async (allowed, labels) => {
    openWith(allowed)
    const group = await screen.findByRole('group', { name: 'कार्यवाही' })
    expect(within(group).getAllByRole('button').map((b) => b.textContent)).toEqual(labels)
  })

  it('shows no buttons to other officers', async () => {
    openWith([])
    expect(await screen.findByText(/केवळ संबंधित अधिकारी/)).toBeInTheDocument()
    expect(screen.queryByRole('group', { name: 'कार्यवाही' })).not.toBeInTheDocument()
  })

  it('needs remarks and confirmation of unchecked documents before sending', async () => {
    const sent: unknown[] = []
    server.use(
      http.post('*/api/applications/7/forward', async ({ request }) => {
        sent.push(await request.json())
        // From now on the officer has no actions, so the page removes the dialog by itself.
        const after = detail({ status: 'reviewer_review', stage: 'reviewer' })
        serve({ '/applications/7': after })
        return HttpResponse.json(after)
      }),
    )
    openWith(['forward'], { checklist: [missingIncome] })
    await userEvent.click(await screen.findByRole('button', { name: 'पुढे पाठवा' }))
    const dialog = screen.getByRole('dialog')
    expect(dialog).toHaveTextContent('उत्पन्नाचा पुरावा: कागदपत्र नाही')
    const send = within(dialog).getByRole('button', { name: 'पुढे पाठवा' })

    await userEvent.type(within(dialog).getByRole('textbox'), 'लहान')
    await userEvent.click(send)
    expect(dialog).toHaveTextContent('किमान १० अक्षरे लिहा.')
    expect(dialog).toHaveTextContent('या बाबी पाहिल्याची पुष्टी करा.')
    expect(sent).toHaveLength(0)

    await userEvent.type(within(dialog).getByRole('textbox'), ' पण पुरेसा शेरा')
    await userEvent.click(within(dialog).getByRole('checkbox'))
    await userEvent.click(send)
    expect(await screen.findByText('अर्ज पुढे पाठवला.')).toBeInTheDocument()
    expect(sent).toEqual([
      { version: 4, remarks: 'लहान पण पुरेसा शेरा', acknowledge_unresolved: true },
    ])
    expect(sessionStorage).toHaveLength(0)
  })

  it('keeps the remarks when the application changed meanwhile', async () => {
    server.use(http.post('*/api/applications/7/return', () => failure(409, 'STALE_VERSION')))
    openWith(['return'])
    const button = await screen.findByRole('button', { name: 'दुरुस्तीसाठी परत पाठवा' })
    await userEvent.click(button)
    let dialog = screen.getByRole('dialog')
    await userEvent.type(within(dialog).getByRole('textbox'), 'उत्पन्नाचा पुरावा अस्पष्ट')
    await userEvent.click(within(dialog).getByRole('button', { name: 'दुरुस्तीसाठी परत पाठवा' }))
    expect(await screen.findByText(/त्यात बदल झाला आहे/)).toBeInTheDocument()
    await userEvent.click(button)
    dialog = screen.getByRole('dialog')
    expect(within(dialog).getByRole('textbox')).toHaveValue('उत्पन्नाचा पुरावा अस्पष्ट')
  })
})

it('shows the history with statuses, remarks and changed data', async () => {
  const base: HistoryEvent = {
    id: 1,
    category: 'workflow',
    action: 'return',
    actor_name: 'Vijay Deshmukh',
    actor_name_mr: 'विजय देशमुख',
    actor_role: 'reviewer',
    from_status: 'reviewer_review',
    to_status: 'returned',
    remarks: 'Income proof is unclear',
    correction_id: 1,
    details: null,
    created_at: '2026-12-10T06:00:00Z',
  }
  serve({
    '/auth/me': user('clerk'),
    '/applications/7': detail(),
    '/applications/7/history': [
      base,
      {
        ...base,
        id: 2,
        category: 'record',
        action: 'application_updated',
        from_status: 'clerk_review',
        to_status: 'clerk_review',
        remarks: null,
        details: { changes: { annual_family_income: { old: 95000, new: 215000 } } },
      },
    ],
  })
  await i18n.changeLanguage('en')
  open('/applications/7?tab=history')
  const [first, second] = await within(await screen.findByRole('tabpanel')).findAllByRole('listitem')
  expect(first).toHaveTextContent('Vijay Deshmukh, Awwal Karkun')
  expect(first).toHaveTextContent('With Awwal Karkun → Returned for correction')
  expect(first).toHaveTextContent('Income proof is unclear')
  expect(second).toHaveTextContent('Before: ₹95,000')
  expect(second).toHaveTextContent('After: ₹2,15,000')
})

describe('AI assistance', () => {
  const review: AIReview = {
    id: 3,
    application_id: 7,
    officer: { id: 1, name: 'Asha Kamble', name_mr: 'आशा कांबळे', role: 'clerk' },
    stage: 'clerk_review',
    language: 'mr',
    provider: 'groq',
    model: 'test-model',
    fallback_reason: null,
    outdated: false,
    created_at: '2026-12-10T06:00:00Z',
    summary: 'अर्जाचा सारांश.',
    findings: [
      {
        id: 'a1',
        source: 'ai',
        type: 'verification_point',
        severity: 'high',
        message: 'उत्पन्नाचा स्रोत तपासा.',
        evidence_reference: 'document:income_proof',
        recommendation: 'पुरावा पहा.',
        feedback: null,
      },
    ],
    suggested_next_step: 'पुरावे पडताळा.',
    draft_remarks: 'कागदपत्रांची तपासणी सुरू आहे.',
    limitations: ['फाइल वाचलेल्या नाहीत.'],
    disclaimer: 'अंतिम निर्णय अधिकाऱ्यांचा.',
  }

  function openPanel(reviews: AIReview[], allowed_actions: AllowedAction[] = ['forward', 'use_ai']) {
    serve({
      '/auth/me': user('clerk'),
      '/applications/7': detail({ allowed_actions }),
      '/applications/7/ai-reviews': reviews,
    })
    return open('/applications/7?tab=ai')
  }

  it('asks in the current language, then shows the review with its source and limits', async () => {
    const sent: unknown[] = []
    server.use(
      http.post('*/api/applications/7/ai-assist', async ({ request }) => {
        sent.push(await request.json())
        serve({ '/applications/7/ai-reviews': [review] })
        return HttpResponse.json(review)
      }),
    )
    openPanel([])
    await userEvent.click(await screen.findByRole('button', { name: 'AI साहाय्य घ्या' }))
    expect(await screen.findByText('अर्जाचा सारांश.')).toBeInTheDocument()
    expect(sent).toEqual([{ language: 'mr' }])
    const panel = screen.getByRole('tabpanel')
    for (const text of ['AI सूचना', 'संदर्भ: उत्पन्नाचा पुरावा', review.disclaimer]) {
      expect(panel).toHaveTextContent(text)
    }
    expect(screen.queryByRole('button', { name: 'पुन्हा विचारा' })).not.toBeInTheDocument()
  })

  it('explains a fallback and an outdated review', async () => {
    openPanel([{ ...review, provider: 'rules', fallback_reason: 'rate_limited', outdated: true }])
    expect(await screen.findByText(/वापर मर्यादा संपली/)).toBeInTheDocument()
    expect(screen.getByText(/अर्जात बदल झाला आहे/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'पुन्हा विचारा' })).toBeInTheDocument()
  })

  it('records the view of the officer', async () => {
    const sent: unknown[] = []
    server.use(
      http.put('*/api/ai-reviews/3/findings/a1/feedback', async ({ request }) => {
        sent.push(await request.json())
        return HttpResponse.json({})
      }),
    )
    openPanel([review])
    await userEvent.click(await screen.findByRole('button', { name: 'बरोबर नाही' }))
    await waitFor(() => expect(sent).toEqual([{ decision: 'overridden' }]))
  })

  it('is read-only for other officers', async () => {
    openPanel([review], [])
    expect(await screen.findByText('अर्जाचा सारांश.')).toBeInTheDocument()
    expect(within(screen.getByRole('tabpanel')).queryByRole('button')).not.toBeInTheDocument()
  })

  it('offers the draft for forwarding but never for a final decision', async () => {
    openPanel([review], ['forward', 'approve', 'reject', 'use_ai'])
    await userEvent.click(await screen.findByRole('button', { name: 'पुढे पाठवा' }))
    await userEvent.click(await screen.findByRole('button', { name: 'AI मसुदा वापरा' }))
    expect(screen.getByRole('textbox')).toHaveValue(review.draft_remarks)
    expect(screen.getByRole('dialog')).toHaveTextContent('पाठवण्यापूर्वी तपासून दुरुस्त करा')
    await userEvent.click(screen.getByRole('button', { name: 'रद्द करा' }))
    for (const name of ['मंजूर करा', 'नामंजूर करा']) {
      await userEvent.click(screen.getByRole('button', { name }))
      expect(screen.queryByRole('button', { name: 'AI मसुदा वापरा' })).not.toBeInTheDocument()
      await userEvent.click(screen.getByRole('button', { name: 'रद्द करा' }))
    }
  })
})
