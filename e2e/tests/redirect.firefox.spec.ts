import { expect, test, type Page } from '@playwright/test'
import {
  PASSWORD,
  continueWith,
  createAccount,
  datastarReady,
  signedIn,
  uniqueSlug,
} from './helpers'

/** Seconds the server holds back the last part of the action's response, as a slow proxy does. */
const HOLD = '2'

/** Holds back the end of every response from now on, the action's included, and the page the
 * browser then loads at `next`, until `release()`. `leaving()` waits for the browser to ask for that
 * page. */
async function slowRedirect(page: Page, next: RegExp) {
  await page.setExtraHTTPHeaders({ 'X-Test-Hold-End': HOLD })
  const asked = { next: false }
  let open = () => {}
  const released = new Promise<void>((resolve) => (open = resolve))
  await page.route(
    (url) => next.test(url.pathname),
    async (route) => {
      if (route.request().method() !== 'GET') return route.continue()
      asked.next = true
      await released
      return route.continue()
    },
  )
  const leaving = () => expect.poll(() => asked.next).toBe(true)
  const release = async () => {
    await page.setExtraHTTPHeaders({})
    open()
  }
  return { leaving, release }
}

const GENERIC = 'Something went wrong. Try again.'

/** Records whether the generic error shows on the page `page` shows now. Watched from within the
 * page: Playwright's own queries wait for the page being left to be gone. */
async function watchGeneric(page: Page) {
  const seen = { shown: false }
  await page.exposeBinding('gildaGenericShown', () => {
    seen.shown = true
  })
  await page.evaluate((text) => {
    const main = document.querySelector('main')!
    const check = () => {
      const shown = [...main.querySelectorAll('p')].some(
        (p) => p.textContent?.trim() === text && p.checkVisibility(),
      )
      if (shown) (window as unknown as { gildaGenericShown: () => void }).gildaGenericShown()
    }
    new MutationObserver(check).observe(main, { attributes: true, childList: true, subtree: true })
  }, GENERIC)
  return seen
}

/** Waits while the page is leaving, and checks that the generic error did not show meanwhile. */
async function noErrorWhileLeaving(page: Page, seen: { shown: boolean }) {
  // Nothing on the page tells that the error will not show: wait a fixed time.
  await page.waitForTimeout(1000)
  expect(seen.shown).toBe(false)
}

test.describe('Errors: a success that leads to another page shows no generic error', () => {
  // /common/ui/general/failed
  test('Sign in, which reloads the page', async ({ page, request }) => {
    const email = await createAccount(request)
    await page.goto('/')
    await datastarReady(page)
    await continueWith(page, email)
    await page.getByLabel('Password', { exact: true }).fill(PASSWORD)
    const seen = await watchGeneric(page)
    const { leaving, release } = await slowRedirect(page, /^\/$/)

    await page.getByRole('button', { name: 'Sign in' }).click()

    await leaving()
    await noErrorWhileLeaving(page, seen)
    await release()
    await expect(page.locator('header').getByText('My associations')).toBeVisible()
  })

  // /common/ui/general/failed
  test('Create association', async ({ page, request }) => {
    await signedIn(page, request)
    const slug = uniqueSlug()
    await page.goto('/association/new')
    await datastarReady(page)
    await page.getByLabel('Name', { exact: true }).fill('Jardin partagé')
    await page.getByLabel('Association identifier').fill(slug)
    const seen = await watchGeneric(page)
    const { leaving, release } = await slowRedirect(page, new RegExp(`^/association/${slug}$`))

    await page.getByRole('button', { name: 'Create association' }).click()

    await leaving()
    await noErrorWhileLeaving(page, seen)
    await release()
    await expect(page.locator('header').getByText('Jardin partagé')).toBeVisible()
  })
})
