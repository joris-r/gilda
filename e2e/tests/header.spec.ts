import { expect, test, type Page } from '@playwright/test'
import {
  addMember,
  createAccount,
  createAssociation,
  signIn,
  signInByCode,
  uniqueEmail,
  DATASTAR,
  PASSWORD,
} from './helpers'

const SET = 'Your password is set. Your other sessions are signed out.'

/** Opens the menu of `name`, then its entry `entry`, and returns the dialog it opens. */
async function openPasswordDialog(page: Page, name: string, entry: string) {
  await page.locator('header').getByRole('button', { name }).click()
  await page.getByRole('button', { name: entry }).click()
  const dialog = page.getByRole('dialog', { name: entry })
  await expect(dialog).toBeVisible()
  return dialog
}

test.describe('Set a password', () => {
  // /core/ui/header/password
  // /core/ui/header/set
  test('a user without a password sets one; the menu then offers to change it', async ({
    page,
    request,
  }) => {
    await createAccount(request)
    const slug = await createAssociation(request)
    const chloe = uniqueEmail('Chloe')
    await addMember(request, slug, 'Chloé', chloe)
    await signInByCode(page, chloe)

    const dialog = await openPasswordDialog(page, 'Chloé', 'Set a password')
    await dialog.getByLabel('New password', { exact: true }).fill('battery staple')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(page.getByText(SET)).toBeVisible()
    await expect(dialog).toBeHidden()
    await page.locator('header').getByRole('button', { name: 'Chloé' }).click()
    await expect(page.getByRole('button', { name: 'Change my password' })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Set a password' })).toHaveCount(0)
    const answer = await request.post('/sign-in', {
      headers: DATASTAR,
      data: { email: chloe, password: 'battery staple', shared: false },
    })
    expect(await answer.text()).toContain('window.location')
  })

  // /core/ui/header/password
  test('Change my password saves the new one', async ({ page, request }) => {
    const email = await createAccount(request)
    await signIn(page, email)

    const dialog = await openPasswordDialog(page, 'Alice', 'Change my password')
    await dialog.getByLabel('Current password', { exact: true }).fill(PASSWORD)
    await dialog.getByLabel('New password', { exact: true }).fill('battery staple')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(page.getByText(SET)).toBeVisible()
    const answer = await request.post('/sign-in', {
      headers: DATASTAR,
      data: { email, password: 'battery staple', shared: false },
    })
    expect(await answer.text()).toContain('window.location')
  })
})
