import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

import { decide, login, openApplication, switchOfficer } from './helpers'

const PDF = { name: 'proof.pdf', mimeType: 'application/pdf', buffer: Buffer.from('%PDF-1.4 synthetic') }

/** Marks every document that still needs checking as verified. */
async function verifyAll(page: Page) {
  await page.getByRole('tab', { name: 'Documents' }).click()
  const panel = page.getByRole('tabpanel')
  const unchecked = panel.getByRole('listitem').filter({ hasText: 'Not checked' })
  await expect(unchecked.first()).toBeVisible()
  for (let left = await unchecked.count(); left > 0; left--) {
    await unchecked.first().getByRole('button', { name: /Record check/ }).click()
    await page.getByRole('radio', { name: 'Verified' }).check()
    await page.getByRole('button', { name: 'Save' }).click()
    await expect(unchecked).toHaveCount(left - 1)
  }
}

async function historyTitles(page: Page) {
  await page.getByRole('tab', { name: 'History' }).click()
  await page.getByLabel('Show').selectOption('workflow')
  const items = page.getByRole('tabpanel').getByRole('listitem')
  await expect(items.first()).toBeVisible()
  return items.evaluateAll((all) => all.map((item) => item.querySelector('p')!.textContent))
}

test('A: clerk, reviewer and final officer approve', async ({ page }) => {
  const name = 'सुनीता रमेश पवार'
  await login(page, 'clerk')
  await openApplication(page, name)
  await page.getByRole('button', { name: 'Start verification' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Start verification' }).click()
  await expect(page.getByText('With Clerk')).toBeVisible()
  await verifyAll(page)
  await decide(page, 'Forward', 'Documents and income match the application')

  await switchOfficer(page, 'reviewer')
  await openApplication(page, name, 'Officer remarks')
  await expect(page.getByRole('tabpanel')).toContainText('Documents and income match')
  await decide(page, 'Forward', 'Second verification is complete')

  await switchOfficer(page, 'officer')
  await openApplication(page, name)
  await decide(page, 'Approve', 'Reviewed the complete record')
  await expect(page.getByRole('group', { name: 'Actions' })).toBeHidden()
  await expect(page.getByRole('list', { name: 'Progress' })).toContainText('Approved')
  expect(await historyTitles(page)).toEqual([
    'Application submitted',
    'Verification started',
    'Application forwarded',
    'Application forwarded',
    'Application approved',
  ])
  await page.reload()
  await expect(page.getByRole('tab', { name: 'History' })).toHaveAttribute('aria-selected', 'true')
})

test('B: return, resubmission with corrections, then approval', async ({ page }) => {
  const name = 'इम्रान सलीम शेख'
  await login(page, 'clerk')
  await openApplication(page, name)
  await page.getByRole('button', { name: 'Start verification' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Start verification' }).click()
  await decide(page, 'Return for correction', 'Income proof is not attached')
  await expect(page.getByText('Correction requested')).toBeVisible()

  await page.getByRole('tab', { name: 'Documents' }).click()
  await page.getByRole('button', { name: 'Upload: Income proof' }).click()
  await page.getByLabel('Document type').selectOption({ label: 'Income tax return' })
  await page.getByLabel('File').setInputFiles(PDF)
  await page.getByRole('dialog').getByRole('button', { name: 'Upload' }).click()
  await expect(page.getByText('proof.pdf')).toBeVisible()

  await page.getByRole('button', { name: 'Record resubmission' }).click()
  await page.getByLabel('Remarks').fill('Applicant provided the income tax return')
  await page.getByLabel('Annual family income').fill('१,५५,०००')
  await page.getByRole('button', { name: 'Record resubmission' }).click()
  await expect(page.getByText('The resubmission was recorded.')).toBeVisible()

  await verifyAll(page)
  await decide(page, 'Forward', 'Corrected documents are verified')
  await switchOfficer(page, 'reviewer')
  await openApplication(page, name, 'History')
  await expect(page.getByRole('tabpanel')).toContainText('After: ₹1,55,000')
  await expect(page.getByRole('tabpanel')).toContainText('Income proof is not attached')
  await decide(page, 'Forward', 'Correction reviewed and accepted')
  await switchOfficer(page, 'officer')
  await openApplication(page, name)
  await decide(page, 'Approve', 'All corrections are complete')
  await expect(page.getByText('The application was approved.')).toBeVisible()
})

test('C: final officer rejects with a reason', async ({ page }) => {
  const name = 'प्रकाश विठ्ठल मोरे'
  await login(page, 'clerk')
  await openApplication(page, name, 'Applicant and family')
  await expect(page.getByText(/differ by ₹1,20,000/)).toBeVisible()
  await decide(page, 'Forward', 'Income difference needs a decision', true)
  await switchOfficer(page, 'reviewer')
  await openApplication(page, name)
  await decide(page, 'Forward', 'Difference is not explained', true)
  await switchOfficer(page, 'officer')
  await openApplication(page, name)

  await page.getByRole('button', { name: 'Reject' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByRole('button', { name: 'Reject' }).click()
  await expect(dialog).toContainText('Write at least 10 characters.')
  await dialog.getByRole('textbox').fill('Declared income does not match the evidence')
  await dialog.getByRole('button', { name: 'Reject' }).click()
  await page.getByRole('tab', { name: 'History' }).click()
  await expect(page.getByRole('tabpanel')).toContainText('Declared income does not match the evidence')
  await expect(page.getByRole('tabpanel')).toContainText('Continued with unchecked')
})

test('reviewer returns an overdue application to the clerk', async ({ page }) => {
  const name = 'दत्तात्रय गणपत काळे'
  await login(page, 'reviewer')
  const first = page.getByRole('region', { name: 'My priority list' }).getByRole('row').nth(1)
  await expect(first).toContainText(name)
  await expect(first).toContainText('Overdue')
  await openApplication(page, name)
  await decide(page, 'Return for correction', 'Land record is for another village')
  await switchOfficer(page, 'clerk')
  await page.getByRole('link', { name: 'Returned applications' }).click()
  await page.getByRole('link', { name }).click()
  await expect(page.getByText('Land record is for another village').first()).toBeVisible()
  await expect(page.getByRole('button', { name: 'Record resubmission' })).toBeVisible()
})

test('an officer cannot act outside their role', async ({ page }) => {
  await login(page, 'clerk')
  await openApplication(page, 'फातिमा युसूफ पठाण')
  await expect(page.getByText('Only the assigned officer can act on it.')).toBeVisible()
  await expect(page.getByRole('group', { name: 'Actions' })).toBeHidden()
  const id = new URL(page.url()).pathname.split('/').pop()
  // The same request the page would send, without the button.
  const answer = await page.evaluate(async (application) => {
    const response = await fetch(`/api/applications/${application}/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ version: 1, remarks: 'Trying to approve', acknowledge_unresolved: true }),
    })
    return [response.status, (await response.json()).code]
  }, id)
  expect(answer).toEqual([403, 'ROLE_NOT_PERMITTED'])
})

test('clerk registers an application', async ({ page }) => {
  await login(page, 'clerk')
  await page.getByRole('link', { name: 'Register application' }).click()
  await page.getByRole('button', { name: 'Save' }).click()
  await expect(page.getByRole('alert')).toContainText('Check the highlighted fields.')
  await expect(page.getByLabel('Applicant name')).toBeFocused()

  await page.getByLabel('Applicant name').fill('नंदा विलास थोरात')
  await page.getByLabel('Applicant category').selectOption('daily_wage')
  await page.getByLabel('Address').fill('घर क्र. २१')
  await page.getByLabel('Village').fill('वाघोली')
  await page.getByLabel('Taluka').fill('हवेली')
  await page.getByLabel('District').fill('पुणे')
  await page.getByLabel('Purpose of certificate').selectOption('education')
  await page.getByLabel('Income year').fill('2025-26')
  await page.getByLabel('Annual family income').fill('72000')
  await page.getByLabel('Family size').fill('1')
  const member = page.getByRole('group', { name: 'Family member 1' })
  await member.getByLabel('Name').fill('नंदा विलास थोरात')
  await member.getByLabel('Annual income').fill('72000')
  await page.getByRole('button', { name: 'Save' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('नंदा विलास थोरात')
  await expect(page.getByRole('button', { name: 'Start verification' })).toBeVisible()
})

test('an expired session returns to the same page with the remarks kept', async ({ page, context }) => {
  await login(page, 'reviewer')
  await openApplication(page, 'रेश्मा अशोक साळुंखे')
  await page.getByRole('button', { name: 'Forward' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByRole('textbox').fill('Remarks written before expiry')
  await context.clearCookies()
  await dialog.getByRole('button', { name: 'Forward' }).click()
  await expect(page.getByText('Your session has ended.')).toBeVisible()
  await page.getByRole('button', { name: 'Awwal Karkun' }).click()
  await page.getByRole('button', { name: 'Log in' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('रेश्मा अशोक साळुंखे')
  await page.getByRole('button', { name: 'Forward' }).click()
  await expect(page.getByRole('dialog').getByRole('textbox')).toHaveValue('Remarks written before expiry')
})

test('AI assistance: ask, rate a point and use the draft', async ({ page }) => {
  await login(page, 'clerk')
  await openApplication(page, 'लक्ष्मी बाळू गायकवाड', 'AI assistance')
  const panel = page.getByRole('tabpanel')
  await panel.getByRole('button', { name: 'Get AI assistance' }).click()
  await expect(panel).toContainText('The AI model is not set up.')
  await expect(panel).toContainText('The final decision rests with the authorized officer.')
  const { violations } = await new AxeBuilder({ page }).analyze()
  expect(violations.map((v) => v.id)).toEqual([])

  const correct = panel.getByRole('button', { name: 'Correct', exact: true }).first()
  await correct.click()
  await expect(correct).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByText('With Clerk')).toBeVisible() // the application did not move

  await page.getByRole('group', { name: 'Actions' }).getByRole('button', { name: 'Forward' }).click()
  await page.getByRole('button', { name: 'Insert AI draft' }).click()
  await expect(page.getByRole('dialog').getByRole('textbox')).toHaveValue(/document categories checked/)
  await page.keyboard.press('Escape')

  await page.getByRole('tab', { name: 'History' }).click()
  await page.getByLabel('Show').selectOption('ai')
  await expect(page.getByRole('tabpanel').getByRole('listitem')).toHaveCount(2)
})
