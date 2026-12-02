import { expect, test, type Page } from '@playwright/test'
import { datastarReady } from './helpers'

const NOTICE = 'Gilda needs JavaScript to work. Please enable it in your browser.'

/** The notice, with scripts disabled: inside a noscript, whose content `getByText` never matches. */
const noticeOf = (page: Page) =>
  page.getByRole('paragraph').filter({ hasText: NOTICE }).filter({ visible: true })

test.describe('No JavaScript', () => {
  test.describe('scripts disabled', () => {
    test.use({ javaScriptEnabled: false })

    // /ui/no-javascript/notice
    test('the notice shows above the header', async ({ page }) => {
      await page.goto('/nothing-here')

      const notice = noticeOf(page)
      await expect(notice).toBeVisible()
      await expect(page.locator('header')).toBeVisible()
      const noticeBox = await notice.boundingBox()
      const headerBox = await page.locator('header').boundingBox()
      expect(noticeBox!.y + noticeBox!.height).toBeLessThanOrEqual(headerBox!.y)
    })
  })

  // /ui/no-javascript/absent
  test('with scripts running, no notice shows', async ({ page }) => {
    await page.goto('/nothing-here')
    await datastarReady(page)

    await expect(page.locator('header')).toBeVisible()
    await expect(page.locator('noscript')).toBeAttached()
    await expect(page.locator('noscript')).toBeHidden()
    expect(await page.locator('body').innerText()).not.toContain(NOTICE)
  })
})
