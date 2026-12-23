import { expect, type Page } from '@playwright/test'

export type Role = 'clerk' | 'reviewer' | 'officer'
const ROLE_NAMES = { clerk: 'Tehsil Clerk', reviewer: 'Awwal Karkun', officer: 'Nayab Tahsildar' }

export async function login(page: Page, role: Role, language: 'en' | 'mr' = 'en') {
  await page.addInitScript((value) => {
    localStorage.getItem('sevasetu.language') ?? localStorage.setItem('sevasetu.language', value)
  }, language)
  await page.goto('/login')
  const names = { clerk: 'तहसील लिपिक', reviewer: 'अव्वल कारकून', officer: 'नायब तहसीलदार' }
  await page.getByRole('button', { name: language === 'en' ? ROLE_NAMES[role] : names[role] }).click()
  await page.getByRole('button', { name: language === 'en' ? 'Log in' : 'लॉगिन करा' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toContainText(
    language === 'en' ? 'Welcome' : 'नमस्कार',
  )
}

export async function switchOfficer(page: Page, role: Role) {
  await page.getByRole('button', { name: 'Log out' }).click()
  await page.getByRole('button', { name: ROLE_NAMES[role] }).click()
  await page.getByRole('button', { name: 'Log in' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Welcome')
}

/** Finds an application through the search box, as an officer would. */
export async function openApplication(page: Page, name: string, tab?: string) {
  await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Applications', exact: true }).click()
  await page.getByLabel('Search by applicant name or reference number').fill(name)
  await page.getByRole('button', { name: 'Search', exact: true }).click()
  await page.getByRole('link', { name }).click()
  await expect(page.getByRole('heading', { level: 1, name })).toBeVisible()
  if (tab) await page.getByRole('tab', { name: tab }).click()
}

const CONFIRMATIONS: Record<string, string> = {
  Forward: 'The application was forwarded.',
  'Return for correction': 'The application was returned for correction.',
  Approve: 'The application was approved.',
}

export async function decide(page: Page, button: string, remarks: string, acknowledge = false) {
  await page.getByRole('group', { name: 'Actions' }).getByRole('button', { name: button }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByRole('textbox').fill(remarks)
  if (acknowledge) await dialog.getByRole('checkbox').check()
  await dialog.getByRole('button', { name: button }).click()
  await expect(page.getByText(CONFIRMATIONS[button]!)).toBeVisible()
  await expect(dialog).toBeHidden()
}
