import { expect, test, type APIRequestContext, type Page } from '@playwright/test'
import { createAssociation, datastarReady, signedIn, uniqueEmail } from './helpers'

const GENERIC = 'Something went wrong. Try again.'

/** Alice signs in on `page`, creates an association and opens its Association; returns its slug. */
async function openAssociation(page: Page, request: APIRequestContext) {
  await signedIn(page, request)
  const slug = await createAssociation(page.request)
  await page.goto(`/association/${slug}/association`)
  await datastarReady(page)
  await expect(
    page.locator('header nav').getByRole('link', { name: 'Association', exact: true }),
  ).toHaveAttribute('aria-current', 'page')
  return slug
}

async function openAdd(page: Page) {
  await page.getByRole('button', { name: 'Add a member' }).click()
  const dialog = page.getByRole('dialog', { name: 'Add a member' })
  await expect(dialog).toBeVisible()
  return dialog
}

async function fillAdd(page: Page, displayName: string, email: string) {
  const dialog = await openAdd(page)
  await dialog.getByLabel('Display name', { exact: true }).fill(displayName)
  await dialog.getByLabel('Email', { exact: true }).fill(email)
  return dialog
}

function line(page: Page, text: string) {
  return page.locator('main').getByRole('listitem').filter({ hasText: text })
}

test.describe('Association', () => {
  // /core/ui/component-header/name-click
  test("the header's association name leads to its Schedule", async ({ page, request }) => {
    const slug = await openAssociation(page, request)

    await page.locator('header').getByRole('link', { name: 'Jardin partagé' }).click()

    await expect(page).toHaveURL(new RegExp(`/association/${slug}$`))
  })

  // /core/ui/page-association/members
  // /core/ui/page-association/show-all
  // /core/ui/page-association/show-all-click
  test('"Show all 7 members" shows the others', async ({ page, request }) => {
    await openAssociation(page, request)
    for (const name of ['Bruno', 'Chloé', 'David', 'Emma', 'Fanny', 'Gaël']) {
      const dialog = await fillAdd(page, name, uniqueEmail(name))
      await dialog.getByRole('button', { name: 'Add member' }).click()
      await expect(dialog).toBeHidden()
    }
    await page.reload()
    await datastarReady(page)

    for (const name of ['Alice', 'Bruno', 'Chloé', 'David', 'Emma']) {
      await expect(line(page, name)).toBeVisible()
    }
    await expect(line(page, 'Fanny')).toBeHidden()
    await expect(line(page, 'Gaël')).toBeHidden()

    await page.getByRole('button', { name: 'Show all 7 members' }).click()

    await expect(line(page, 'Fanny')).toBeVisible()
    await expect(line(page, 'Gaël')).toBeVisible()
    await expect(page.getByText('Show all 7 members')).toBeHidden()
  })
})

test.describe('Add a member', () => {
  // /core/ui/dialog-add-a-member/submit/new-user
  // /core/ui/page-association/not-joined
  // /core/operations/add-member/new-user
  // /core/ui/page-association/done
  // /core/ui/page-association/show
  test('adding closes the dialog, says so and shows the member', async ({ page, request }) => {
    await openAssociation(page, request)
    const email = uniqueEmail('Chloe')

    const dialog = await fillAdd(page, 'Chloé', email)
    await dialog.getByRole('combobox', { name: /^Role/ }).selectOption({ label: 'Manager' })
    await dialog.getByRole('button', { name: 'Add member' }).click()

    await expect(dialog).toBeHidden()
    await expect(page.getByText('Chloé added.')).toBeVisible()
    await expect(line(page, email)).toContainText('not joined yet')
    await expect(line(page, email)).toContainText(/manager/i)
  })

  // /core/ui/dialog-add-a-member/submit/already
  // /common/ui/general/failure
  // /common/ui/general/kept
  test('an existing member: the dialog stays open, with its message', async ({ page, request }) => {
    await openAssociation(page, request)
    const email = uniqueEmail('Chloe')
    let dialog = await fillAdd(page, 'Chloé', email)
    await dialog.getByRole('button', { name: 'Add member' }).click()
    await expect(dialog).toBeHidden()

    dialog = await fillAdd(page, 'Chloé', email)
    await dialog.getByRole('button', { name: 'Add member' }).click()

    await expect(dialog.getByText('Chloé is already a member.')).toBeVisible()
    await expect(dialog).toBeVisible()
    await expect(dialog.getByLabel('Email', { exact: true })).toHaveValue(email)
  })

  for (const way of ['Cancel', 'the close button', 'Escape']) {
    // /common/ui/general/close
    test(`${way} closes it, changing nothing`, async ({ page, request }) => {
      await openAssociation(page, request)
      const email = uniqueEmail('Chloe')
      const dialog = await fillAdd(page, 'Chloé', email)

      if (way === 'Cancel') await dialog.getByRole('button', { name: 'Cancel' }).click()
      else if (way === 'Escape') await page.keyboard.press('Escape')
      else await dialog.getByRole('button', { name: 'Close' }).click()

      await expect(dialog).toBeHidden()
      await page.reload()
      await datastarReady(page)
      await expect(page.locator('main')).not.toContainText(email)
    })
  }

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /common/ui/general/kept
  test('when the server fails: the generic error in the dialog, and what was typed stays', async ({
    page,
    request,
  }) => {
    const slug = await openAssociation(page, request)
    await page.route(`**/association/${slug}/association/members`, (route) =>
      route.request().method() === 'POST'
        ? route.fulfill({ status: 500, body: 'failure' })
        : route.continue(),
    )

    const dialog = await fillAdd(page, 'Chloé', 'chloe@example.org')
    await dialog.getByRole('button', { name: 'Add member' }).click()

    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await expect(dialog.getByLabel('Display name', { exact: true })).toHaveValue('Chloé')
    await expect(dialog.getByLabel('Email', { exact: true })).toHaveValue('chloe@example.org')
  })
})
