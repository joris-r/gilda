import { expect, test, type APIRequestContext, type Locator, type Page } from '@playwright/test'
import {
  addMember,
  createAssociation,
  emailCount,
  signedIn,
  uniqueEmail,
  datastarReady,
} from './helpers'

const GENERIC = 'Something went wrong. Try again.'
const LAST_MANAGER = 'An association keeps at least one manager.'
const REMOVE_CHLOE =
  'Remove Chloé from the association? Their upcoming registrations are cancelled.'
const INVITE_CHLOE = 'Send Chloé an invitation to Jardin partagé by email?'

/**
 * Alice signs in on `page`, creates an association, adds Chloé as volunteer (and the
 * `others`), then opens its Association; returns Chloé's email.
 */
async function openAssociation(
  page: Page,
  request: APIRequestContext,
  others: [string, string][] = [],
) {
  await signedIn(page, request)
  const slug = await createAssociation(page.request)
  const chloe = uniqueEmail('Chloe')
  for (const [displayName, role] of [['Chloé', 'volunteer'], ...others]) {
    const email = displayName === 'Chloé' ? chloe : uniqueEmail('Other')
    await addMember(page.request, slug, displayName, email, role)
  }
  await page.goto(`/association/${slug}/association`)
  await datastarReady(page)
  await expect(
    page.locator('header nav').getByRole('link', { name: 'Association', exact: true }),
  ).toHaveAttribute('aria-current', 'page')
  return chloe
}

/** Opens the edit dialog of `displayName` and returns it. */
async function openEdit(page: Page, displayName: string) {
  await page.getByRole('button', { name: `Edit ${displayName}`, exact: true }).click()
  const dialog = page.getByRole('dialog', { name: displayName, exact: true })
  await expect(dialog).toBeVisible()
  return dialog
}

function line(page: Page, text: string) {
  return page.locator('main').getByRole('listitem').filter({ hasText: text })
}

function role(dialog: Locator) {
  return dialog.getByRole('combobox', { name: /^Role/ })
}

/** Opens the confirmation of "Remove from the association" from the edit dialog of `displayName`. */
async function askToRemove(page: Page, displayName: string, question: string) {
  const dialog = await openEdit(page, displayName)
  await dialog.getByRole('button', { name: 'Remove from the association' }).click()
  const confirmation = page.getByRole('dialog', { name: question, exact: true })
  await expect(confirmation).toBeVisible()
  return confirmation
}

/** Opens the confirmation that `action` asks from the edit dialog of `displayName`. */
async function ask(page: Page, displayName: string, action: string, question: string) {
  const dialog = await openEdit(page, displayName)
  await dialog.getByRole('button', { name: action, exact: true }).click()
  const confirmation = page.getByRole('dialog', { name: question, exact: true })
  await expect(confirmation).toBeVisible()
  return confirmation
}

test.describe('Association: the edit dialog', () => {
  // /core/ui/page-association/edit-click
  // /core/ui/dialog-member/title
  // /core/ui/dialog-member/email
  // /core/ui/dialog-member/role
  // /core/ui/dialog-member/save
  // /core/ui/dialog-member/invite
  // /core/ui/dialog-member/remove
  // /common/ui/general/form
  test('the edit icon opens it, with the email, the role and its actions', async ({
    page,
    request,
  }) => {
    const chloe = await openAssociation(page, request)

    const dialog = await openEdit(page, 'Chloé')

    await expect(dialog).toContainText(chloe)
    await expect(role(dialog)).toHaveValue('volunteer')
    await expect(dialog.getByRole('button', { name: 'Save' })).toBeVisible()
    await expect(dialog.getByRole('button', { name: 'Cancel' })).toBeVisible()
    await expect(dialog.getByRole('button', { name: 'Close' })).toBeVisible()
    await expect(dialog.getByRole('button', { name: 'Remove from the association' })).toBeVisible()
    await expect(dialog.getByRole('button', { name: 'Send an invitation' })).toBeVisible()
    await expect(dialog).not.toContainText(/sign-in link/i)
  })

  // /core/ui/dialog-member/role
  test("a manager's dialog shows Manager", async ({ page, request }) => {
    await openAssociation(page, request)

    await expect(role(await openEdit(page, 'Alice'))).toHaveValue('manager')
  })

  for (const way of ['Cancel', 'the close button', 'Escape']) {
    // /common/ui/general/close
    test(`${way} closes it, changing nothing`, async ({ page, request }) => {
      await openAssociation(page, request)
      const dialog = await openEdit(page, 'Chloé')
      await role(dialog).selectOption({ label: 'Manager' })

      if (way === 'Cancel') await dialog.getByRole('button', { name: 'Cancel' }).click()
      else if (way === 'Escape') await page.keyboard.press('Escape')
      else await dialog.getByRole('button', { name: 'Close' }).click()

      await expect(dialog).toBeHidden()
      await page.reload()
      await datastarReady(page)
      await expect(line(page, 'Chloé')).toContainText(/volunteer/i)
    })
  }

  // /common/ui/general/close
  test('reopened after a Cancel, it shows the role again', async ({ page, request }) => {
    await openAssociation(page, request)
    const dialog = await openEdit(page, 'Chloé')
    await role(dialog).selectOption({ label: 'Manager' })
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    await expect(role(await openEdit(page, 'Chloé'))).toHaveValue('volunteer')
  })
})

test.describe('Association: changing the role', () => {
  // /core/ui/dialog-member/submit/changed
  // /core/operations/change-role/changed
  test('Save with another role closes the dialog, says so and shows the role', async ({
    page,
    request,
  }) => {
    await openAssociation(page, request)

    const dialog = await openEdit(page, 'Chloé')
    await role(dialog).selectOption({ label: 'Manager' })
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog).toBeHidden()
    await expect(page.getByText('Chloé is now manager.')).toBeVisible()
    await expect(line(page, 'Chloé')).toContainText(/manager/i)
    await expect(role(await openEdit(page, 'Chloé'))).toHaveValue('manager')
  })

  // /core/ui/dialog-member/submit/last-manager
  // /common/ui/general/failure
  // /core/operations/change-role/last-manager
  test('demoting the last manager: the dialog stays open, with its message', async ({
    page,
    request,
  }) => {
    await openAssociation(page, request)

    const dialog = await openEdit(page, 'Alice')
    await role(dialog).selectOption({ label: 'Volunteer' })
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText(LAST_MANAGER)).toBeVisible()
    await expect(dialog).toBeVisible()
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Alice')).toContainText(/manager/i)
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /common/ui/general/kept
  test('when the server fails: the generic error in the dialog', async ({ page, request }) => {
    await openAssociation(page, request)
    await page.route('**/role', (route) => route.fulfill({ status: 500, body: 'failure' }))

    const dialog = await openEdit(page, 'Chloé')
    await role(dialog).selectOption({ label: 'Manager' })
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await expect(role(dialog)).toHaveValue('manager')
  })
})

test.describe('Association: Remove from the association', () => {
  // /core/ui/dialog-remove-a-member/confirm-click/removed
  // /core/operations/remove-member/removed
  // /core/ui/dialog-member/confirmed
  // /core/ui/page-association/member-dialog
  // /core/ui/dialog-member/remove
  // /core/ui/dialog-member/remove-click
  // /core/ui/dialog-remove-a-member/confirm
  test('confirming removes the member and says so', async ({ page, request }) => {
    await openAssociation(page, request)

    const confirmation = await askToRemove(page, 'Chloé', REMOVE_CHLOE)
    await confirmation.getByRole('button', { name: 'Remove' }).click()

    await expect(page.getByText('Chloé is removed.')).toBeVisible()
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await expect(line(page, 'Chloé')).toHaveCount(0)
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Chloé')).toHaveCount(0)
  })

  // /common/ui/general/close
  test('Cancel of the confirmation changes nothing', async ({ page, request }) => {
    await openAssociation(page, request)

    const confirmation = await askToRemove(page, 'Chloé', REMOVE_CHLOE)
    await confirmation.getByRole('button', { name: 'Cancel' }).click()

    await expect(confirmation).toBeHidden()
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Chloé')).toBeVisible()
  })

  // /core/ui/dialog-remove-a-member/confirm-click/last-manager
  // /core/operations/remove-member/last-manager
  // /common/ui/general/failure
  test('removing the last manager: the confirmation stays open, with its message', async ({
    page,
    request,
  }) => {
    await openAssociation(page, request)

    const confirmation = await askToRemove(
      page,
      'Alice',
      'Remove Alice from the association? Their upcoming registrations are cancelled.',
    )
    await confirmation.getByRole('button', { name: 'Remove' }).click()

    await expect(confirmation.getByText(LAST_MANAGER)).toBeVisible()
    await expect(confirmation).toBeVisible()
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Alice')).toContainText(/manager/i)
  })

  // /core/ui/dialog-remove-a-member/confirm-click/removed
  // /core/operations/remove-member/removed
  test('a manager who removes themself is led to My associations', async ({ page, request }) => {
    await openAssociation(page, request, [['Zoé', 'manager']])

    const confirmation = await askToRemove(
      page,
      'Alice',
      'Remove Alice from the association? Their upcoming registrations are cancelled.',
    )
    await confirmation.getByRole('button', { name: 'Remove' }).click()

    await expect(page).toHaveURL(/\/$/)
    await expect(page.locator('header').getByText('My associations')).toBeVisible()
    await expect(page.locator('main')).not.toContainText('Jardin partagé')
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /core/ui/dialog-remove-a-member/error
  test('when the server fails: the generic error in the confirmation', async ({
    page,
    request,
  }) => {
    await openAssociation(page, request)
    await page.route('**/remove', (route) => route.abort())

    const confirmation = await askToRemove(page, 'Chloé', REMOVE_CHLOE)
    await confirmation.getByRole('button', { name: 'Remove' }).click()

    await expect(confirmation.getByText(GENERIC)).toBeVisible()
    await expect(confirmation).toContainText(REMOVE_CHLOE)
  })
})

test.describe('Association: a confirmation asked from the edit dialog', () => {
  // /common/ui/general/failure
  test('cancelled after a failed try, leaves no generic error in the form', async ({
    page,
    request,
  }) => {
    await openAssociation(page, request)
    await page.route('**/remove', (route) => route.abort())

    const confirmation = await askToRemove(page, 'Chloé', REMOVE_CHLOE)
    await confirmation.getByRole('button', { name: 'Remove' }).click()
    await expect(confirmation.getByText(GENERIC)).toBeVisible()
    await confirmation.getByRole('button', { name: 'Cancel' }).click()
    await expect(confirmation).toBeHidden()

    await expect(page.getByRole('dialog', { name: 'Chloé', exact: true })).toBeVisible()
    await expect(page.getByText(GENERIC).filter({ visible: true })).toHaveCount(0)
  })
})

test.describe('Association: Send an invitation', () => {
  // /core/ui/dialog-member/invite-click
  // /core/ui/dialog-invite-a-member/question
  // /core/ui/dialog-invite-a-member/confirm-click/sent
  // /core/operations/send-invitation/sent
  // /core/ui/dialog-member/confirmed
  test('confirming sends the invitation and says so', async ({ page, request }) => {
    const chloe = await openAssociation(page, request)
    const before = await emailCount(chloe)

    const confirmation = await ask(page, 'Chloé', 'Send an invitation', INVITE_CHLOE)
    await confirmation.getByRole('button', { name: 'Send', exact: true }).click()

    await expect(page.getByText('We are sending Chloé an invitation.')).toBeVisible()
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await expect.poll(() => emailCount(chloe)).toBe(before + 1)
  })

  // /common/ui/general/close
  test('Cancel of the confirmation changes nothing', async ({ page, request }) => {
    const chloe = await openAssociation(page, request)
    const before = await emailCount(chloe)

    const confirmation = await ask(page, 'Chloé', 'Send an invitation', INVITE_CHLOE)
    await confirmation.getByRole('button', { name: 'Cancel' }).click()

    await expect(confirmation).toBeHidden()
    await expect(
      page.locator('main').getByText('Chloé').filter({ visible: true }).first(),
    ).toBeVisible()
    expect(await emailCount(chloe)).toBe(before)
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /core/ui/dialog-invite-a-member/error
  test('when the server fails: the generic error in the confirmation', async ({
    page,
    request,
  }) => {
    await openAssociation(page, request)
    await page.route('**/invite', (route) => route.abort())

    const confirmation = await ask(page, 'Chloé', 'Send an invitation', INVITE_CHLOE)
    await confirmation.getByRole('button', { name: 'Send', exact: true }).click()

    await expect(confirmation.getByText(GENERIC)).toBeVisible()
    await expect(confirmation).toContainText(INVITE_CHLOE)
  })
})
