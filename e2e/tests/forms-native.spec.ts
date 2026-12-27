import { expect, test, type Page } from '@playwright/test'
import { datastarReady, uniqueEmail } from './helpers'

/** Counts the navigations of `page`'s main frame from now on. */
function countNavigations(page: Page) {
  const count = { value: 0 }
  page.on('framenavigated', (frame) => {
    if (frame === page.mainFrame()) count.value += 1
  })
  return count
}

/** Fills the email of the Sign in that `page` shows and sends its form, by Enter or by its button,
 * then checks that nothing happened: no navigation, the same URL without any field, and the email
 * still typed. */
async function sendsNothing(page: Page, by: 'Enter' | 'button' = 'Enter') {
  const email = uniqueEmail('Alice')
  const url = page.url()
  const navigations = countNavigations(page)
  const field = page.getByLabel('Email', { exact: true })
  await field.fill(email)

  if (by === 'Enter') await field.press('Enter')
  else await page.getByRole('button', { name: 'Continue' }).click()
  // Nothing shows that a native send will not come: a short wait lets it come if it would.
  await page.waitForTimeout(500)

  expect(navigations.value).toBe(0)
  expect(page.url()).toBe(url)
  expect(page.url()).not.toContain('?')
  await expect(field).toHaveValue(email)
}

test.describe('Forms: no native send', () => {
  test.describe('scripts disabled', () => {
    test.use({ javaScriptEnabled: false })

    // /common/ui/general/native
    test('sending a form does nothing', async ({ page }) => {
      await page.goto('/')
      await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()

      await sendsNothing(page, 'button')
    })
  })

  // /common/ui/general/native
  test('before Datastar starts, sending a form does nothing, and nothing is sent once it starts', async ({
    page,
  }) => {
    let release: () => void = () => {}
    const released = new Promise<void>((resolve) => (release = resolve))
    await page.route('**/static/datastar.js', async (route) => {
      await released
      await route.continue()
    })
    const posts: string[] = []
    page.on('request', (request) => {
      if (request.method() === 'POST') posts.push(request.url())
    })
    await page.goto('/', { waitUntil: 'commit' })
    await expect(page.getByLabel('Email', { exact: true })).toBeVisible()
    await expect(page.locator('body[data-ready]')).toHaveCount(0)

    await sendsNothing(page)

    release()
    await datastarReady(page)
    // Nothing shows that a replay will not come: a short wait lets it come if it would.
    await page.waitForTimeout(500)
    expect(posts).toEqual([])
    await expect(page.getByLabel('Password', { exact: true })).toHaveCount(0)
    await expect(page.getByRole('button', { name: 'Continue' })).toBeVisible()
  })

  for (const by of ['Enter', 'button'] as const) {
    // /common/ui/general/native
    test(`when Datastar never starts, sending a form by ${by} does nothing`, async ({ page }) => {
      await page.route('**/static/datastar.js', (route) => route.abort())
      await page.goto('/')
      await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()

      await sendsNothing(page, by)
    })
  }
})
