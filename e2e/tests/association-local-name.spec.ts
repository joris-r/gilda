import { expect, test, type APIRequestContext, type Page } from '@playwright/test'
import { addMember, createAssociation, datastarReady, signedIn } from './helpers'

const TITLE = 'My name in Jardin partagé'
const TAKEN = 'Another member already has this name here.'

/** Alice signs in on `page`, creates an association where Bruno volunteers, and opens its
 * Association. */
async function openAssociation(page: Page, request: APIRequestContext) {
  await signedIn(page, request)
  const slug = await createAssociation(page.request)
  await addMember(page.request, slug, 'Bruno')
  await page.goto(`/association/${slug}/association`)
  await datastarReady(page)
}

async function openDialog(page: Page) {
  await page.locator('main').getByRole('button', { name: 'Change my name here' }).click()
  const dialog = page.getByRole('dialog', { name: TITLE, exact: true })
  await expect(dialog).toBeVisible()
  return dialog
}

function line(page: Page, text: string) {
  return page.locator('main').getByRole('listitem').filter({ hasText: text })
}

test.describe('Association: Change my name here', () => {
  // /core/ui/page-association/own
  // /core/ui/page-association/own-click
  // /core/ui/dialog-my-name-here/name
  // /core/ui/dialog-my-name-here/save
  test('Save is enabled only when Name is not blank', async ({ page, request }) => {
    await openAssociation(page, request)
    const dialog = await openDialog(page)

    const name = dialog.getByLabel('Name', { exact: true })
    await expect(dialog.getByRole('button', { name: 'Save' })).toBeEnabled()
    await name.fill(' \t ')
    await expect(dialog.getByRole('button', { name: 'Save' })).toBeDisabled()
    await name.fill('')
    await expect(dialog.getByRole('button', { name: 'Save' })).toBeDisabled()
  })

  // /core/ui/dialog-my-name-here/submit/set
  // /core/operations/set-local-name/set
  test('Save with another name closes the dialog, says so and shows the name', async ({
    page,
    request,
  }) => {
    await openAssociation(page, request)

    const dialog = await openDialog(page)
    await dialog.getByLabel('Name', { exact: true }).fill('Alicia')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog).toBeHidden()
    await expect(page.getByText('You are Alicia here.')).toBeVisible()
    await expect(line(page, 'Alicia')).toHaveCount(1)
  })

  // /core/ui/dialog-my-name-here/use-display-name-click
  // /core/ui/dialog-my-name-here/use-display-name-click/set
  test('"Use my display name" shows the display name again and says so', async ({
    page,
    request,
  }) => {
    await openAssociation(page, request)
    let dialog = await openDialog(page)
    await dialog.getByLabel('Name', { exact: true }).fill('Alicia')
    await dialog.getByRole('button', { name: 'Save' }).click()
    await expect(dialog).toBeHidden()

    dialog = await openDialog(page)
    await dialog.getByRole('button', { name: 'Use my display name (Alice)' }).click()

    await expect(dialog).toBeHidden()
    await expect(page.getByText('You are Alice here.')).toBeVisible()
    await expect(line(page, 'Alicia')).toHaveCount(0)
    await expect((await openDialog(page)).getByLabel('Name', { exact: true })).toHaveValue('Alice')
  })

  // /core/ui/dialog-my-name-here/submit/same
  test('Save with the member name closes the dialog and says so', async ({ page, request }) => {
    await openAssociation(page, request)

    const dialog = await openDialog(page)
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog).toBeHidden()
    await expect(page.getByText('You are Alice here.')).toBeVisible()
    await expect(line(page, 'Alice')).toHaveCount(1)
  })

  // /core/ui/dialog-my-name-here/submit/taken
  // /common/ui/general/failure
  test('a name that is taken shows its message in the dialog, keeping what was typed', async ({
    page,
    request,
  }) => {
    await openAssociation(page, request)

    const dialog = await openDialog(page)
    await dialog.getByLabel('Name', { exact: true }).fill('bruno')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText(TAKEN)).toBeVisible()
    await expect(dialog).toBeVisible()
    await expect(dialog.getByLabel('Name', { exact: true })).toHaveValue('bruno')
    await expect(page.getByText(/You are/)).toHaveCount(0)
  })

  // /common/ui/general/close
  test('Cancel closes it, changing nothing', async ({ page, request }) => {
    await openAssociation(page, request)

    const dialog = await openDialog(page)
    await dialog.getByLabel('Name', { exact: true }).fill('Alicia')
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    await expect(dialog).toBeHidden()
    await expect(line(page, 'Alicia')).toHaveCount(0)
    await expect((await openDialog(page)).getByLabel('Name', { exact: true })).toHaveValue('Alice')
  })
})
