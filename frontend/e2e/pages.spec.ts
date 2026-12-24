import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { login } from './helpers'

// Applications 14 to 16 are closed and 12 is returned, so other tests do not change them.
const PAGES = [
  '/',
  '/queue/pending',
  '/queue/returned',
  '/queue/completed',
  '/applications',
  '/applications?q=nothing-matches',
  '/applications/15',
  '/applications/15?tab=applicant',
  '/applications/12?tab=documents',
  '/applications/15?tab=ai',
  '/applications/15?tab=remarks',
  '/applications/15?tab=history',
  '/applications/12/resubmit',
  '/applications/new',
  '/reports',
  '/no-such-page',
]
const SIZES = { mobile: [360, 740], tablet: [820, 1100], desktop: [1366, 820] } as const

async function visit(page: Page, path: string) {
  await page.goto(path)
  await expect(page.locator('main')).toBeVisible()
  await expect(page.getByText(/माहिती येत आहे|Loading/)).toHaveCount(0)
}

for (const [size, [width, height]] of Object.entries(SIZES)) {
  test(`every page works on ${size}`, async ({ page }) => {
    test.slow() // many pages, each with a full accessibility check
    const problems: string[] = []
    page.on('pageerror', (error) => problems.push(error.message))
    page.on('console', (message) => {
      // The login page asks who is logged in, and "nobody" is a 401.
      if (message.type() === 'error' && !message.text().includes('401')) problems.push(message.text())
    })
    await login(page, 'clerk', 'mr')
    await page.setViewportSize({ width, height })
    for (const path of PAGES) {
      await visit(page, path)
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      )
      expect(overflow, `${path} scrolls sideways`).toBeLessThanOrEqual(0)
      const { violations } = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
        .analyze()
      expect(
        violations.map((v) => `${path}: ${v.id} ${v.nodes[0]?.html}`),
      ).toEqual([])
    }
    expect(problems).toEqual([])
  })
}

test('every page is fully translated', async ({ page }) => {
  test.slow()
  await login(page, 'clerk', 'mr')
  const text = () => page.locator('body').innerText()
  // Some sample applications were entered in English, and entered text is never translated.
  const list = await page.request.get('/api/applications?page_size=100')
  const entered = ((await list.json()).items as Record<string, string | null>[])
    .flatMap((a) => [a.applicant_name, a.village, a.taluka, a.last_remarks])
    .filter((value): value is string => /[A-Za-z]/.test(value ?? ''))
    .sort((a, b) => b.length - a.length)
  const withoutEntered = (shown: string) =>
    entered.reduce((rest, value) => rest.replaceAll(value, ''), shown)
  for (const path of PAGES) {
    await visit(page, path)
    const marathi = await text()
    expect(marathi, path).not.toMatch(/\b[a-z]+(\.[a-z_A-Z]+)+\b(?<!\.pdf)/) // an untranslated key
    // Only names, codes and file formats stay in Latin script.
    const latin = withoutEntered(marathi)
      .replace(/DEMO-(INC|PAY)-[\d-]+|\S+\.pdf|SevaSetu|English|AI|PDF|JPEG|PNG|MB/g, '')
      .match(/[A-Za-z]{2,}/g)
    expect(latin, path).toBeNull()
  }
  await page.goto('/')
  await page.getByRole('button', { name: 'English' }).click()
  for (const path of PAGES) {
    await visit(page, path)
    await expect(page.locator('html')).toHaveAttribute('lang', 'en')
    expect(await text(), path).not.toMatch(/\b[a-z]+(\.[a-z_A-Z]+)+\b(?<!\.pdf)/)
  }
})

test('mobile menu and dialogs work with the keyboard', async ({ page }) => {
  await login(page, 'clerk')
  await page.setViewportSize({ width: 360, height: 740 })
  await page.getByRole('button', { name: 'Open menu' }).click()
  const menu = page.getByRole('dialog', { name: 'Main navigation' })
  await expect(menu).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(menu).toBeHidden()
  await page.getByRole('button', { name: 'Open menu' }).click()
  await menu.getByRole('link', { name: 'Reports' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Reports')
  await expect(menu).toBeHidden()

  await visit(page, '/applications/15')
  await page.getByRole('tab', { name: 'Overview' }).focus()
  await page.keyboard.press('ArrowRight')
  await expect(page.getByRole('tab', { name: 'Applicant and family' })).toBeFocused()

  await visit(page, '/applications/4')
  await page.getByRole('button', { name: 'Forward' }).click()
  const { violations } = await new AxeBuilder({ page }).include('dialog').analyze()
  expect(violations.map((v) => v.id)).toEqual([])
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toBeHidden()
})

test('documents open in the browser and closed applications are read-only', async ({ page }) => {
  await login(page, 'clerk')
  await visit(page, '/applications/14?tab=documents')
  const link = page.getByRole('link', { name: /View/ }).first()
  const answer = await page.request.get((await link.getAttribute('href'))!)
  expect(answer.headers()['content-type']).toBe('application/pdf')
  await expect(page.getByRole('button', { name: /Upload|Replace|Record check/ })).toHaveCount(0)
})
