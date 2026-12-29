import { expect, test, type Page } from '@playwright/test'
import {
  addMember,
  addSlot,
  createAccount,
  createAssociation,
  datastarReady,
  DATASTAR,
  PASSWORD,
  signedIn,
} from './helpers'

/** Bruno signs in from another tab of the browser of `page`, which stays as it was loaded. */
async function brunoSignsInElsewhere(page: Page, email: string) {
  const answer = await page.request.post('/sign-in', {
    headers: DATASTAR,
    data: { email, password: PASSWORD, shared: false },
  })
  expect(await answer.text()).toContain('window.location')
}

/** Waits for `page` to show My associations to Bruno, still signed in. */
async function expectBrunosHome(page: Page) {
  await expect(page).toHaveURL(/\/$/)
  await expect(page.locator('header').getByRole('button', { name: 'Bruno' })).toBeVisible()
}

/** Moves the browser's clock two days on and lets a minute pass, as a page left open past
 * midnight. */
async function nextDay(page: Page) {
  await page.clock.fastForward('48:00:00')
  await page.clock.runFor(60_000)
}

test.describe('A page loaded for Alice, once Bruno has signed in from another tab', () => {
  // /core/api-server/general/viewer
  // /core/operations/use-session/other-user
  // /core/operations/delete-account/signed-out
  // /common/ui/general/signed-out
  test('"Delete my account" leads to `/` and deletes neither account', async ({
    page,
    request,
  }) => {
    const bruno = await createAccount(request, 'Bruno')
    const alice = await signedIn(page, request)
    await brunoSignsInElsewhere(page, bruno)

    await page.locator('header').getByRole('button', { name: 'Alice' }).click()
    await page.getByRole('button', { name: 'Delete my account' }).click()
    await page.getByRole('dialog').getByRole('button', { name: 'Delete my account' }).click()

    await expectBrunosHome(page)
    for (const email of [alice, bruno]) {
      const answer = await request.post('/sign-in', {
        headers: DATASTAR,
        data: { email, password: PASSWORD, shared: false },
      })
      expect(await answer.text()).toContain('window.location')
    }
  })

  /** Alice's Schedule, open on `page`, of an association where Bruno, whose email is
   * `bruno`, volunteers. */
  async function openAlicesSchedule(page: Page, bruno: string) {
    const slug = await createAssociation(page.request)
    await addMember(page.request, slug, 'Bruno', bruno)
    await addSlot(page.request, slug, 'thursday', '10:00', '13:00')
    await page.goto(`/association/${slug}`)
    await datastarReady(page)
  }

  // /core/api-server/general/viewer
  // /planning/operations/show-occurrence/signed-out
  // /common/ui/general/signed-out
  test('a click on an occurrence of the Schedule leads to `/`', async ({ page, request }) => {
    const bruno = await createAccount(request, 'Bruno')
    await signedIn(page, request)
    await openAlicesSchedule(page, bruno)
    await brunoSignsInElsewhere(page, bruno)

    await page.locator('main').getByRole('listitem').getByRole('button').last().click()

    await expectBrunosHome(page)
  })

  // /core/api-server/general/viewer
  // /planning/ui/page-schedule/new-day
  // /common/ui/general/signed-out
  test('the Schedule leads to `/` once today changes', async ({ page, request }) => {
    const bruno = await createAccount(request, 'Bruno')
    await page.clock.install()
    await signedIn(page, request)
    await openAlicesSchedule(page, bruno)
    await brunoSignsInElsewhere(page, bruno)

    await nextDay(page)

    await expectBrunosHome(page)
  })
})
