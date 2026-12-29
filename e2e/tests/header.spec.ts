import { expect, test, type Page } from '@playwright/test'
import {
  addMember,
  createAccount,
  createAssociation,
  datastarReady,
  signIn,
  signInByCode,
  signedIn,
  uniqueEmail,
  DATASTAR,
  PASSWORD,
} from './helpers'

const GENERIC = 'Something went wrong. Try again.'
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
  // /core/ui/component-header/password-click
  // /core/ui/dialog-password/password
  // /core/ui/dialog-password/save
  // /core/ui/component-header/password-done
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

  // /core/ui/component-header/password-click
  // /core/ui/dialog-password/proof
  // /core/ui/dialog-password/save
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

  // /core/ui/component-header/password-click
  // /core/ui/dialog-password/submit/no-proof
  // /core/ui/dialog-password/title
  // /core/ui/dialog-password/proof
  test('a password set meanwhile: opened again after the refusal, the dialog changes it, with its proof', async ({
    page,
    request,
  }) => {
    await createAccount(request)
    const slug = await createAssociation(request)
    const chloe = uniqueEmail('Chloe')
    await addMember(request, slug, 'Chloé', chloe)
    await signInByCode(page, chloe)
    // Another tab of the session sets the password, which ends the grant of the sign-in by code.
    const set = await page.request.post('/set-password', {
      headers: DATASTAR,
      data: { password: 'battery staple' },
    })
    expect(await set.text()).toContain(SET)
    const current = page.getByLabel('Current password', { exact: true })
    const dialog = await openPasswordDialog(page, 'Chloé', 'Set a password')
    await expect(current).toBeHidden()
    await dialog.getByLabel('New password', { exact: true }).fill('staple battery')
    await page.getByRole('button', { name: 'Save' }).click()
    await expect(page.getByText("Confirm it's you to continue.")).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(page.getByRole('dialog')).toHaveCount(0)

    await page.locator('header').getByRole('button', { name: 'Chloé' }).click()
    await page.getByRole('button', { name: 'Set a password' }).click()

    await expect(current).toBeVisible()
    await expect(page.getByRole('dialog', { name: 'Change my password' })).toBeVisible()
  })
})

test.describe('Header: its messages', () => {
  // /core/ui/component-header/error
  // /common/ui/general/failed
  test('Sign out without an answer shows the generic error, still signed in', async ({
    page,
    request,
  }) => {
    await signedIn(page, request)
    await page.route('**/sign-out', (route) => route.abort())
    await expect(page.getByText(GENERIC).filter({ visible: true })).toHaveCount(0)

    await page.locator('header').getByRole('button', { name: 'Alice' }).click()
    await page.getByRole('button', { name: 'Sign out' }).click()

    await expect(page.getByText(GENERIC).filter({ visible: true })).toHaveCount(1)
    await expect(page.locator('header').getByText('My associations')).toBeVisible()
  })

  // /core/ui/component-header/single
  test('a message of success replaces the one the page or the header showed', async ({
    page,
    request,
  }) => {
    await signedIn(page, request)
    const slug = await createAssociation(page.request)
    await page.goto(`/association/${slug}/association`)
    await datastarReady(page)
    const renamed = page.getByText('The association is now Les Lilas.')
    const named = page.getByText('You are now Alicia.')
    const rename = async (name: string) => {
      await page.getByRole('button', { name: 'Rename the association', exact: true }).click()
      const dialog = page.getByRole('dialog', { name: 'Rename the association', exact: true })
      await dialog.getByLabel('Name', { exact: true }).fill(name)
      await dialog.getByRole('button', { name: 'Save' }).click()
      await expect(dialog).toBeHidden()
    }
    await rename('Les Lilas')
    await expect(renamed).toBeVisible()

    await page.locator('header').getByRole('button', { name: 'Alice' }).click()
    await page.getByRole('button', { name: 'Change my name', exact: true }).click()
    const dialog = page.getByRole('dialog', { name: 'Change my name', exact: true })
    await dialog.getByLabel('Display name', { exact: true }).fill('Alicia')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(named).toBeVisible()
    await expect(renamed.filter({ visible: true })).toHaveCount(0)

    await rename('Les Rosiers')

    await expect(page.getByText('The association is now Les Rosiers.')).toBeVisible()
    await expect(named.filter({ visible: true })).toHaveCount(0)
  })
})
