import { expect, test, type APIRequestContext, type Page } from '@playwright/test'
import {
  addSlot,
  createAssociation,
  signUpFor,
  addClosure,
  signedIn,
  uniqueEmail,
  uniqueSlug,
  datastarReady,
} from './helpers'

const NAME = 'Jardin partagé'
const GENERIC = 'Something went wrong. Try again.'
const UNKNOWN = 'This association does not exist or you are not a member.'
const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** A Thursday `weeksAhead` weeks after the current week, as an ISO date and as the Schedule labels it. */
function thursday(weeksAhead: number) {
  const day = new Date()
  day.setHours(12, 0, 0, 0)
  day.setDate(day.getDate() - ((day.getDay() + 6) % 7) + 7 * weeksAhead + 3)
  const iso = `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`
  return { iso, label: `${WEEKDAYS[day.getDay()]} ${day.getDate()} ${MONTHS[day.getMonth()]}` }
}

/** Another tab of the association's manager changes its identifier, as Association does, and the
 * `page` already open keeps showing the former one; returns the new identifier. */
async function changeIdentifierElsewhere(page: Page, slug: string) {
  const changed = uniqueSlug()
  const other = await page.context().newPage()
  await other.goto(`/association/${slug}/association`)
  await datastarReady(other)
  await other
    .getByRole('button', { name: 'Change the association identifier', exact: true })
    .click()
  const dialog = other.getByRole('dialog', {
    name: 'Change the association identifier',
    exact: true,
  })
  await dialog.getByLabel('Association identifier').fill(changed)
  await dialog.getByRole('button', { name: 'Save' }).click()
  await expect(other).toHaveURL(new RegExp(`/association/${changed}/association$`))
  await other.close()
  return changed
}

/** Alice signs in on `page`, creates an association and opens `screen` of it; returns its slug. */
async function openScreen(page: Page, request: APIRequestContext, screen: string, header?: string) {
  await signedIn(page, request)
  const slug = await createAssociation(page.request, NAME)
  return {
    slug,
    open: async () => {
      await page.goto(`/association/${slug}${screen}`)
      await datastarReady(page)
      if (header)
        await expect(
          page.locator('header nav').getByRole('link', { name: header, exact: true }),
        ).toHaveAttribute('aria-current', 'page')
    },
  }
}

function main(page: Page) {
  return page.locator('main')
}

test.describe('Changed identifier: Association', () => {
  // /core/api-server/general/ids
  // /core/ui/general/manager
  test('Add a member from a screen opened before the change is refused, and the screen reloaded is unknown', async ({
    page,
    request,
  }) => {
    const { slug, open } = await openScreen(page, request, '/association', 'Association')
    await open()
    await changeIdentifierElsewhere(page, slug)

    await page.getByRole('button', { name: 'Add a member' }).click()
    const dialog = page.getByRole('dialog', { name: 'Add a member' })
    await dialog.getByLabel('Display name', { exact: true }).fill('Bruno')
    await dialog.getByLabel('Email', { exact: true }).fill(uniqueEmail('Bruno'))
    await dialog.getByRole('button', { name: 'Add member' }).click()

    await expect(dialog.getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await page.reload()
    await datastarReady(page)
    await expect(page.getByText(UNKNOWN)).toBeVisible()
  })

  // /core/api-server/general/ids
  // /core/ui/dialog-delete-the-association/confirm-click/manager
  test('Delete from a screen opened before the change leads to the same URL, unknown, and deletes nothing', async ({
    page,
    request,
  }) => {
    const { slug, open } = await openScreen(page, request, '/association', 'Association')
    await open()
    const current = await changeIdentifierElsewhere(page, slug)

    await page.getByRole('button', { name: 'Delete the association', exact: true }).click()
    const confirmation = page.getByRole('dialog', { name: /^Delete Jardin partagé\?/ })
    await confirmation.getByLabel("Type the association's name to confirm").fill(NAME)
    await confirmation.getByRole('button', { name: 'Delete', exact: true }).click()

    await expect(page.getByText(UNKNOWN)).toBeVisible()
    await expect(page).toHaveURL(new RegExp(`/association/${slug}/association$`))
    await page.goto(`/association/${current}/association`)
    await datastarReady(page)
    await expect(page.locator('header').getByRole('link', { name: NAME })).toBeVisible()
  })
})

test.describe('Changed identifier: Slots', () => {
  // /planning/api-server/general/ids
  // /planning/ui/general/manager
  test('Add a slot from a screen opened before the change is refused, and the screen reloaded is unknown', async ({
    page,
    request,
  }) => {
    const { slug, open } = await openScreen(page, request, '/slots', 'Slots')
    await open()
    await changeIdentifierElsewhere(page, slug)

    await page.getByRole('button', { name: 'Add a slot' }).click()
    const dialog = page.getByRole('dialog', { name: 'Add a slot' })
    await dialog.getByRole('button', { name: 'Add slot' }).click()

    await expect(dialog.getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await page.reload()
    await datastarReady(page)
    await expect(page.getByText(UNKNOWN)).toBeVisible()
  })
})

test.describe('Changed identifier: Schedule', () => {
  // /planning/api-server/general/ids
  // /planning/ui/dialog-occurrence-menu/show/member
  test('the menu of a screen opened before the change shows only its title and the generic error', async ({
    page,
    request,
  }) => {
    const { slug, open } = await openScreen(page, request, '', 'Schedule')
    await addSlot(page.request, slug, 'thursday', '10:00', '13:00')
    await open()
    await changeIdentifierElsewhere(page, slug)

    await page
      .getByRole('group', { name: thursday(2).label, exact: true })
      .getByRole('listitem')
      .click()

    const menu = page.locator('#occurrence-menu')
    await expect(menu.getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(menu.getByText(`${thursday(2).label} · 10–13`, { exact: true })).toBeVisible()
    await expect(menu.getByRole('button', { name: 'Sign up' })).toHaveCount(0)
  })
})

test.describe('Changed identifier: My associations', () => {
  function jardin(page: Page) {
    return main(page).getByRole('listitem').filter({ hasText: NAME })
  }

  // /planning/api-server/general/ids
  // /home/ui/page-my-associations/error
  // /home/ui/page-my-associations/acknowledge-click/member
  test('OK from a screen opened before the change shows the generic error in the association', async ({
    page,
    request,
  }) => {
    await signedIn(page, request)
    const slug = await createAssociation(page.request, NAME)
    await addSlot(page.request, slug, 'thursday', '10:00', '13:00')
    await signUpFor(page.request, slug, thursday(1).iso, '10:00', '13:00')
    await addClosure(page.request, slug, thursday(1).iso, thursday(1).iso)
    await page.goto('/')
    await datastarReady(page)
    await expect(jardin(page)).toContainText('this slot no longer takes place.')
    await changeIdentifierElsewhere(page, slug)

    await jardin(page).getByRole('button', { name: 'OK', exact: true }).click()

    await expect(jardin(page).getByText(GENERIC).filter({ visible: true })).toBeVisible()
  })
})
