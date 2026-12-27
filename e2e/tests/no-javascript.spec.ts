import { expect, test, type Page } from '@playwright/test'
import { createAccount, datastarReady } from './helpers'

const NOTICE = 'Gilda needs JavaScript to work. Please enable it in your browser.'
const NOT_STARTED =
  'Gilda could not start. Reload the page; if this keeps happening, check that nothing in your browser blocks its scripts.'
const NOT_STARTED_FR =
  "Gilda n'a pas pu démarrer. Rechargez la page ; si cela se reproduit, vérifiez que rien dans votre navigateur ne bloque ses scripts."

/** The notice, with scripts disabled: inside a noscript, whose content `getByText` never matches. */
const noticeOf = (page: Page) =>
  page.getByRole('paragraph').filter({ hasText: NOTICE }).filter({ visible: true })

/** The visible paragraphs of `page` that hold `text`. */
const paragraphOf = (page: Page, text: string) =>
  page.getByRole('paragraph').filter({ hasText: text }).filter({ visible: true })

/** Checks that `notice` shows on `page`, above its header. */
async function aboveTheHeader(page: Page, notice: ReturnType<typeof paragraphOf>) {
  await expect(notice).toBeVisible()
  await expect(page.locator('header')).toBeVisible()
  const noticeBox = await notice.boundingBox()
  const headerBox = await page.locator('header').boundingBox()
  expect(noticeBox!.y + noticeBox!.height).toBeLessThanOrEqual(headerBox!.y)
}

test.describe('No JavaScript', () => {
  test.describe('scripts disabled', () => {
    test.use({ javaScriptEnabled: false })

    // /common/ui/general/no-javascript
    test('the notice shows above the header', async ({ page }) => {
      await page.goto('/nothing-here')

      await aboveTheHeader(page, noticeOf(page))
    })
  })

  // /common/ui/general/no-javascript
  // /common/ui/general/not-started
  test('with scripts running, no notice shows', async ({ page }) => {
    await page.goto('/nothing-here')
    await datastarReady(page)

    await expect(page.locator('header')).toBeVisible()
    await expect(page.locator('noscript')).toBeAttached()
    await expect(page.locator('noscript')).toBeHidden()
    const shown = await page.locator('body').innerText()
    expect(shown).not.toContain(NOTICE)
    expect(shown).not.toContain(NOT_STARTED)
  })

  // /common/ui/general/not-started
  test('while Datastar is late, before the page has loaded, no notice shows', async ({ page }) => {
    let release: () => void = () => {}
    const released = new Promise<void>((resolve) => (release = resolve))
    await page.route('**/static/datastar.js', async (route) => {
      await released
      await route.continue()
    })
    await page.goto('/nothing-here', { waitUntil: 'commit' })
    await expect(page.getByRole('heading', { name: 'Page not found' })).toBeVisible()
    await expect(page.locator('body[data-ready]')).toHaveCount(0)

    // Nothing shows that the notice will not come while loading: a short wait lets it come.
    await page.waitForTimeout(1000)
    expect(await page.locator('body').innerText()).not.toContain(NOT_STARTED)

    release()
    await datastarReady(page)
    await expect(page.getByRole('heading', { name: 'Page not found' })).toBeVisible()
    expect(await page.locator('body').innerText()).not.toContain(NOT_STARTED)
  })

  for (const path of ['/', '/nothing-here']) {
    // /common/ui/general/not-started
    test(`when the Datastar script fails to download, the notice shows above the header of ${path}`, async ({
      page,
    }) => {
      await page.route('**/static/datastar.js', (route) => route.abort())
      await page.goto(path)

      await aboveTheHeader(page, paragraphOf(page, NOT_STARTED))
    })
  }

  // /common/ui/general/not-started
  test('when the Datastar script fails to download, the notice shows on a signed-in page', async ({
    page,
  }) => {
    await createAccount(page.request)
    await page.route('**/static/datastar.js', (route) => route.abort())
    await page.goto('/association/new')
    await expect(page.locator('header').getByText('My associations')).toBeVisible()

    await aboveTheHeader(page, paragraphOf(page, NOT_STARTED))
  })

  // /common/ui/general/not-started
  test('when the Datastar script fails to run, the notice shows', async ({ page }) => {
    await page.route('**/static/datastar.js', (route) =>
      route.fulfill({ contentType: 'text/javascript', body: 'throw new Error("broken")' }),
    )
    await page.goto('/nothing-here')

    await expect(paragraphOf(page, NOT_STARTED)).toBeVisible()
  })

  // /common/ui/general/not-started
  test('the notice is in the interface language', async ({ page }) => {
    await page
      .context()
      .addCookies([{ name: 'language', value: 'fr', url: test.info().project.use.baseURL! }])
    await page.route('**/static/datastar.js', (route) => route.abort())
    await page.goto('/nothing-here')

    await expect(paragraphOf(page, NOT_STARTED_FR)).toBeVisible()
  })
})
