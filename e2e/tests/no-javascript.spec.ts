import { expect, test } from '@playwright/test'
import { datastarReady } from './helpers'

const NOTICE = 'Gilda needs JavaScript to work. Please enable it in your browser.'

test.describe('No JavaScript', () => {
  test.describe('scripts disabled', () => {
    test.use({ javaScriptEnabled: false })

    // /ui/no-javascript/notice
    test('the notice shows above the header', async ({ page }) => {
      await page.goto('/nothing-here')

      // @dev43:unsure
      const notice = page.getByText(NOTICE)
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
    await expect(page.getByText(NOTICE)).toBeHidden()
  })
})
