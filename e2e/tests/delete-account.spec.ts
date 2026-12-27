import { expect, test, type Page } from '@playwright/test'
import { actionsEnded, datastarReady, signedIn, watchActions } from './helpers'

const GENERIC = 'Something went wrong. Try again.'
const QUESTION =
  'Delete your account? You leave all your associations and your upcoming registrations are cancelled. This cannot be undone.'

function menuButton(page: Page) {
  return page.locator('header').getByRole('button', { name: 'Alice' })
}

/** Opens the menu, then the confirmation of "Delete my account", and returns its dialog. */
async function askToDelete(page: Page) {
  await menuButton(page).click()
  await page.getByRole('button', { name: 'Delete my account' }).click()
  const dialog = page.getByRole('dialog')
  await expect(dialog).toContainText(QUESTION)
  return dialog
}

async function expectStillSignedIn(page: Page) {
  await page.reload()
  await datastarReady(page)
  await expect(page.getByText('My associations')).toBeVisible()
}

test.describe('Header', () => {
  // /core/ui/component-header/menu
  test('the display name opens the menu', async ({ page, request }) => {
    await signedIn(page, request)
    await expect(page.getByRole('button', { name: 'Sign out' })).toBeHidden()

    await menuButton(page).click()

    await expect(page.getByLabel('Language')).toBeVisible()
    await expect(page.getByRole('button', { name: 'Change my password' })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Delete my account' })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible()
  })

  // /core/ui/component-header/language-change
  test('the language selector of the menu switches the language', async ({ page, request }) => {
    await signedIn(page, request)

    await menuButton(page).click()
    await page.getByLabel('Language').selectOption({ label: 'Français' })

    await expect(page.getByText('Mes associations')).toBeVisible()
  })
})

test.describe('Delete my account', () => {
  // /core/ui/component-header/delete
  // /core/ui/component-header/delete-entry-click
  // /core/ui/dialog-delete-my-account/question
  // /core/ui/dialog-delete-my-account/confirm
  // /core/ui/dialog-delete-my-account/confirm-click/deleted
  test('asks for confirmation, and confirming leads to Sign in', async ({ page, request }) => {
    await signedIn(page, request)

    const dialog = await askToDelete(page)
    await dialog.getByRole('button', { name: 'Delete my account' }).click()

    await expect(page.getByRole('heading', { name: 'Sign in or create an account' })).toBeVisible()
    await datastarReady(page)
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /core/ui/dialog-delete-my-account/error
  test('on failure, the dialog stays open with its message', async ({ page, request }) => {
    await signedIn(page, request)
    await page.route('**/delete-account', (route) => route.abort())

    const dialog = await askToDelete(page)
    await dialog.getByRole('button', { name: 'Delete my account' }).click()

    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await expect(dialog).toContainText(QUESTION)
  })
})

test.describe('Forms: a confirmation', () => {
  // /common/ui/general/close
  test('Cancel closes it, changing nothing', async ({ page, request }) => {
    await signedIn(page, request)

    const dialog = await askToDelete(page)
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    await expect(dialog).toBeHidden()
    await expectStillSignedIn(page)
  })

  // /common/ui/general/close
  test('Escape closes it, changing nothing', async ({ page, request }) => {
    await signedIn(page, request)

    const dialog = await askToDelete(page)
    await page.keyboard.press('Escape')

    await expect(dialog).toBeHidden()
    await expectStillSignedIn(page)
  })

  // /common/ui/general/close
  test('Cancel after a failed try changes nothing, later either', async ({ page, request }) => {
    await signedIn(page, request)
    await watchActions(page)
    let failed = false
    await page.route('**/delete-account', (route) => {
      if (failed) return route.continue()
      failed = true
      return route.abort()
    })

    const dialog = await askToDelete(page)
    await dialog.getByRole('button', { name: 'Delete my account' }).click()
    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    await actionsEnded(page, { retries: true })
    await expectStillSignedIn(page)
  })

  // /common/ui/general/confirmation
  // /core/ui/component-header/delete-entry-click
  test('it opens again after being closed', async ({ page, request }) => {
    await signedIn(page, request)

    const dialog = await askToDelete(page)
    await dialog.getByRole('button', { name: 'Cancel' }).click()
    await expect(dialog).toBeHidden()

    await askToDelete(page)
  })
})

test.describe('Forms: a confirmation opened again', () => {
  // /core/ui/dialog-delete-my-account/error
  test('shows no message of a failed try after Cancel', async ({ page, request }) => {
    await signedIn(page, request)
    await page.route('**/delete-account', (route) => route.abort())

    const dialog = await askToDelete(page)
    await dialog.getByRole('button', { name: 'Delete my account' }).click()
    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await dialog.getByRole('button', { name: 'Cancel' }).click()
    await expect(dialog).toBeHidden()

    const again = await askToDelete(page)

    await expect(again.getByText(GENERIC)).toBeHidden()
  })
})
