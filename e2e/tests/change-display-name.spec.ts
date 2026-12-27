import { expect, test, type Page } from '@playwright/test'
import { addMember, createAssociation, datastarReady, signedIn } from './helpers'

const TITLE = 'Change my name'

function menuButton(page: Page, name: string) {
  return page.locator('header').getByRole('button', { name })
}

/** Opens the menu, then the dialog "Change my name", and returns it. */
async function openDialog(page: Page, name = 'Alice') {
  await menuButton(page, name).click()
  await page.getByRole('button', { name: TITLE, exact: true }).click()
  const dialog = page.getByRole('dialog', { name: TITLE, exact: true })
  await expect(dialog).toBeVisible()
  return dialog
}

test.describe('Header: Change my name', () => {
  // /core/ui/component-header/menu
  // /core/ui/component-header/name-entry-click
  // /core/ui/dialog-change-my-name/name
  // /core/ui/dialog-change-my-name/save
  test('the dialog holds the display name; Save is enabled only when it is not blank', async ({
    page,
    request,
  }) => {
    await signedIn(page, request)
    const dialog = await openDialog(page)

    const field = dialog.getByLabel('Display name', { exact: true })
    await expect(field).toHaveValue('Alice')
    await expect(dialog.getByRole('button', { name: 'Save' })).toBeEnabled()
    await field.fill(' \t ')
    await expect(dialog.getByRole('button', { name: 'Save' })).toBeDisabled()
    await field.fill('')
    await expect(dialog.getByRole('button', { name: 'Save' })).toBeDisabled()
  })

  // /core/ui/dialog-change-my-name/submit/changed
  // /core/ui/component-header/name-done
  // /core/operations/change-display-name/changed
  test('Save with another name closes the dialog, shows the name and says so', async ({
    page,
    request,
  }) => {
    await signedIn(page, request)
    const dialog = await openDialog(page)

    await dialog.getByLabel('Display name', { exact: true }).fill(' Alicia ')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog).toBeHidden()
    await expect(page.getByText('You are now Alicia.')).toBeVisible()
    await expect(menuButton(page, 'Alicia')).toBeVisible()
    await expect(menuButton(page, 'Alice')).toHaveCount(0)
  })

  // /core/ui/dialog-change-my-name/submit/same
  // /core/ui/component-header/name-done
  test('Save with the same name closes the dialog and says so', async ({ page, request }) => {
    await signedIn(page, request)
    const dialog = await openDialog(page)

    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog).toBeHidden()
    await expect(page.getByText('You are now Alice.')).toBeVisible()
    await expect(menuButton(page, 'Alice')).toBeVisible()
  })

  // /core/ui/dialog-change-my-name/submit/taken
  // /core/operations/change-display-name/taken
  test('a name another member has stays in the dialog with the association it answers', async ({
    page,
    request,
  }) => {
    await signedIn(page, request)
    const slug = await createAssociation(page.request)
    await addMember(page.request, slug, 'Bruno')
    await page.goto(`/association/${slug}/association`)
    await datastarReady(page)
    const dialog = await openDialog(page)

    await dialog.getByLabel('Display name', { exact: true }).fill('Bruno')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(
      dialog
        .getByText('Another member of Jardin partagé already has this name.')
        .filter({ visible: true }),
    ).toBeVisible()
    await expect(dialog).toBeVisible()
    await expect(menuButton(page, 'Alice')).toBeVisible()
  })
})
