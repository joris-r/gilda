import { expect, test, type APIRequestContext, type Page } from '@playwright/test'
import {
  addAbsence,
  addMember,
  addSlot,
  createAccount,
  createAssociation,
  actionsEnded,
  nameInMenu,
  saveNote,
  signUpFor,
  propose,
  signedIn,
  watchActions,
  signIn,
  uniqueEmail,
  userIdOf,
  datastarReady,
  CLOCK_SHIFT,
  secondsToNoonInParis,
  setPeriod,
} from './helpers'

const GENERIC = 'Something went wrong. Try again.'
const TAKEN = 'Someone took this slot in the meantime.'
const PAST = 'This day is past.'
const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** A day of the week `weeksAhead` weeks after the current one (0 = Sunday … 6 = Saturday). */
function dayOfWeek(weekday: number, weeksAhead: number) {
  const day = new Date()
  day.setHours(12, 0, 0, 0)
  day.setDate(day.getDate() - ((day.getDay() + 6) % 7) + 7 * weeksAhead + ((weekday + 6) % 7))
  const iso = `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`
  return {
    iso,
    label: `${WEEKDAYS[day.getDay()]} ${day.getDate()} ${MONTHS[day.getMonth()]}`,
  }
}

/** Alice signs in on `page`, creates an association open on Thursdays from 10:00 to 13:00, signs
 * up for next week's Thursday, and opens its Schedule. */
async function openSchedule(page: Page, request: APIRequestContext) {
  await signedIn(page, request)
  const slug = await createAssociation(page.request)
  await addSlot(page.request, slug, 'thursday', '10:00', '13:00')
  await signUpFor(page.request, slug, dayOfWeek(4, 1).iso, '10:00', '13:00')
  await page.goto(`/association/${slug}`)
  await datastarReady(page)
  await expect(
    page
      .locator('main')
      .getByRole('heading', { name: /^Week \d+$/ })
      .first(),
  ).toBeVisible()
  return slug
}

function weekHeadings(page: Page) {
  return page.locator('main').getByRole('heading', { name: /^Week \d+$/ })
}

test.describe('Schedule', () => {
  for (const [tab, rest] of [
    ['My availability', '/availability'],
    ['Slots', '/slots'],
    ['Association', '/association'],
  ]) {
    // /core/ui/component-header/tabs
    test(`the "${tab}" tab leads to its screen, and "Schedule" back`, async ({ page, request }) => {
      const slug = await openSchedule(page, request)
      const tabs = page.locator('header nav').filter({ visible: true })

      await tabs.getByRole('link', { name: tab, exact: true }).click()

      await expect(page).toHaveURL(new RegExp(`/association/${slug}${rest}$`))
      await expect(tabs.getByRole('link', { name: tab, exact: true })).toHaveAttribute(
        'aria-current',
        'page',
      )

      await tabs.getByRole('link', { name: 'Schedule', exact: true }).click()

      await expect(page).toHaveURL(new RegExp(`/association/${slug}$`))
      await expect(tabs.getByRole('link', { name: 'Schedule', exact: true })).toHaveAttribute(
        'aria-current',
        'page',
      )
    })
  }

  // /planning/ui/page-schedule/more-weeks
  // /planning/ui/page-schedule/more-weeks/schedule
  // /planning/ui/page-schedule/weeks
  // /planning/ui/component-weeks/more-click
  test('"More weeks", at the end, adds four more', async ({ page, request }) => {
    await openSchedule(page, request)
    const last = await weekHeadings(page).last().textContent()

    await page.getByRole('button', { name: 'More weeks' }).click()

    await expect(weekHeadings(page)).toHaveCount(10)
    await expect(weekHeadings(page).nth(6)).not.toHaveText(last ?? '')
    await expect(
      page.getByRole('group', { name: dayOfWeek(4, 8).label, exact: true }),
    ).toBeVisible()
  })

  // /planning/ui/page-schedule/more-weeks
  // /planning/ui/page-schedule/more-weeks/schedule
  test('"More weeks" adds four more each time', async ({ page, request }) => {
    await openSchedule(page, request)

    await page.getByRole('button', { name: 'More weeks' }).click()
    await expect(weekHeadings(page)).toHaveCount(10)
    await page.getByRole('button', { name: 'More weeks' }).click()

    await expect(weekHeadings(page)).toHaveCount(14)
    await expect(
      page.getByRole('group', { name: dayOfWeek(4, 12).label, exact: true }),
    ).toBeVisible()
  })

  // /planning/ui/page-schedule/more-weeks
  // /planning/ui/page-schedule/more-weeks/schedule
  test('the weeks added keep the occurrences shown', async ({ page, request }) => {
    await openSchedule(page, request)

    await page.getByRole('button', { name: 'More weeks' }).click()

    await expect(weekHeadings(page)).toHaveCount(10)
    const day = page.getByRole('group', { name: dayOfWeek(4, 1).label, exact: true })
    await expect(day.getByRole('listitem')).toHaveText('Alice')
  })

  // /common/ui/general/failed
  // /planning/ui/page-schedule/error
  test('"More weeks" when the server fails: the generic error', async ({ page, request }) => {
    await openSchedule(page, request)
    await page.route('**/weeks', (route) => route.fulfill({ status: 500, body: 'failure' }))

    await page.getByRole('button', { name: 'More weeks' }).click()

    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(weekHeadings(page)).toHaveCount(6)
  })
})

test.describe('Schedule: opening at today', () => {
  test.beforeEach(async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 400 })
  })

  /** How far the top of the Today line is below the bottom of the header, in pixels. */
  async function todayBelowHeader(page: Page) {
    const line = await page
      .locator('main')
      .getByText(/^Today · /)
      .filter({ visible: true })
      .boundingBox()
    const header = await page.getByRole('banner').boundingBox()
    expect(line).not.toBeNull()
    expect(header).not.toBeNull()
    return line!.y - (header!.y + header!.height)
  }

  // /planning/ui/page-schedule/scroll-today
  test('it opens scrolled so that the Today line is at the top, below the header', async ({
    page,
    request,
  }) => {
    await openSchedule(page, request)

    await expect.poll(async () => Math.abs(await todayBelowHeader(page))).toBeLessThanOrEqual(1)
    expect(await page.evaluate(() => window.scrollY)).toBeGreaterThan(0)
  })

  // /planning/ui/page-schedule/scroll-today
  test('without a Today line, it opens at its top', async ({ page, request }) => {
    await signedIn(page, request)
    const slug = await createAssociation(page.request)

    await page.goto(`/association/${slug}`)
    await datastarReady(page)

    await expect(
      page.locator('main').getByText('No openings in these weeks.').filter({ visible: true }),
    ).toBeVisible()
    await expect(page.locator('main').getByText(/^Today · /)).toHaveCount(0)
    expect(await page.evaluate(() => window.scrollY)).toBe(0)
  })
})

function dayGroup(page: Page, weeksAhead: number) {
  return page.getByRole('group', { name: dayOfWeek(4, weeksAhead).label, exact: true })
}

function menuTitle(page: Page, weeksAhead: number) {
  return page.getByText(`${dayOfWeek(4, weeksAhead).label} · 10–13`, { exact: true })
}

test.describe('Schedule menu', () => {
  // /planning/ui/component-weeks/occurrence-click
  test('clicking an occurrence before today opens nothing', async ({ page, request }) => {
    await openSchedule(page, request)

    await dayGroup(page, -1).getByRole('listitem').click()

    await expect(menuTitle(page, -1)).toBeHidden()
    await expect(page.getByRole('button', { name: 'Sign up' })).toBeHidden()
  })

  // /common/ui/general/close
  test('Escape closes the menu', async ({ page, request }) => {
    await openSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()
    await expect(menuTitle(page, 2)).toBeVisible()

    await page.keyboard.press('Escape')

    await expect(menuTitle(page, 2)).toBeHidden()
  })

  // /planning/ui/dialog-occurrence-menu/close
  test('its close button closes the menu', async ({ page, request }) => {
    await openSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()
    await expect(menuTitle(page, 2)).toBeVisible()

    await menu(page).getByRole('button', { name: 'Close' }).click()

    await expect(menuTitle(page, 2)).toBeHidden()
  })

  // /planning/ui/dialog-occurrence-menu/outside
  test('a click outside the menu closes it', async ({ page, request }) => {
    await openSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()
    await expect(menuTitle(page, 2)).toBeVisible()

    await weekHeadings(page).last().click()

    await expect(menuTitle(page, 2)).toBeHidden()
  })

  // /planning/ui/dialog-occurrence-menu/outside
  test('a click outside "Cancel this registration?" leaves the menu open', async ({
    page,
    request,
  }) => {
    await openSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()
    await page.getByRole('button', { name: 'Cancel registration…' }).click()
    const dialog = page.getByRole('dialog').filter({ hasText: 'Cancel this registration?' })
    await expect(dialog).toBeVisible()

    await page.mouse.click(5, 5)

    await expect(menuTitle(page, 1)).toBeVisible()
  })

  // /planning/ui/dialog-occurrence-menu/register-click
  // /planning/ui/dialog-occurrence-menu/register-click/self
  // /planning/ui/page-schedule/again
  // /planning/ui/page-schedule/again/schedule
  // /planning/operations/register/self
  // /planning/ui/page-schedule/menu
  test('"Sign up" closes the menu and the occurrence shows the user', async ({ page, request }) => {
    await openSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()

    await page.getByRole('button', { name: 'Sign up' }).click()

    await expect(dayGroup(page, 2).getByRole('listitem')).toHaveText('Alice')
    await expect(menuTitle(page, 2)).toBeHidden()
    await page.reload()
    await datastarReady(page)
    await expect(dayGroup(page, 2).getByRole('listitem')).toHaveText('Alice')
  })

  // /planning/ui/page-schedule/again/schedule
  test('"Sign up" keeps the weeks shown', async ({ page, request }) => {
    await openSchedule(page, request)
    await page.getByRole('button', { name: 'More weeks' }).click()
    await expect(weekHeadings(page)).toHaveCount(10)
    await dayGroup(page, 8).getByRole('listitem').click()

    await page.getByRole('button', { name: 'Sign up' }).click()

    await expect(dayGroup(page, 8).getByRole('listitem')).toHaveText('Alice')
    await expect(weekHeadings(page)).toHaveCount(10)
  })

  // /common/ui/general/failed
  // /planning/ui/dialog-occurrence-menu/error
  test('"Sign up" when the server fails: the generic error, and the menu stays', async ({
    page,
    request,
  }) => {
    await openSchedule(page, request)
    await page.route('**/sign-up', (route) => route.fulfill({ status: 500, body: 'failure' }))
    await dayGroup(page, 2).getByRole('listitem').click()

    await page.getByRole('button', { name: 'Sign up' }).click()

    await expect(page.getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(menuTitle(page, 2)).toBeVisible()
    await expect(dayGroup(page, 2).getByRole('listitem')).toHaveText('')
  })

  // /planning/ui/dialog-occurrence-menu/cancel
  // /planning/ui/dialog-occurrence-menu/cancel-click
  // /planning/ui/dialog-cancel-the-registration/question
  // /planning/ui/dialog-cancel-the-registration/keep
  test('"Cancel registration…" asks first; "Keep it" changes nothing', async ({
    page,
    request,
  }) => {
    await openSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()

    await page.getByRole('button', { name: 'Cancel registration…' }).click()
    const dialog = page.getByRole('dialog').filter({ hasText: 'Cancel this registration?' })
    await expect(dialog).toBeVisible()
    await dialog.getByRole('button', { name: 'Keep it' }).click()

    await expect(dialog).toBeHidden()
    await expect(menuTitle(page, 1)).toBeVisible()
    await page.reload()
    await datastarReady(page)
    await dayGroup(page, 1).getByRole('listitem').click()
    await expect(page.getByRole('button', { name: 'Cancel registration…' })).toBeVisible()
  })

  // /planning/ui/dialog-cancel-the-registration/confirm-click
  // /planning/ui/dialog-cancel-the-registration/confirm-click/cancel
  // /planning/operations/change-registration/cancel
  // /planning/ui/dialog-occurrence-menu/done
  // /planning/ui/dialog-occurrence-menu/sign-up
  test('"Yes, cancel" cancels the registration and closes the dialog', async ({
    page,
    request,
  }) => {
    await openSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()

    await page.getByRole('button', { name: 'Cancel registration…' }).click()
    const dialog = page.getByRole('dialog').filter({ hasText: 'Cancel this registration?' })
    await dialog.getByRole('button', { name: 'Yes, cancel' }).click()

    await expect(dialog).toBeHidden()
    await expect(menuTitle(page, 1)).toBeHidden()
    await dayGroup(page, 1).getByRole('listitem').click()
    await expect(page.getByRole('button', { name: 'Sign up' })).toBeVisible()
  })

  // /planning/ui/dialog-cancel-the-registration/confirm-click/past
  // /planning/ui/dialog-occurrence-menu/refused
  // /planning/ui/dialog-occurrence-menu/show/past
  test('a cancellation refused as past closes the confirmation, and the menu shows only its title and the message', async ({
    page,
    request,
  }) => {
    await openSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()
    await page.getByRole('button', { name: 'Cancel registration…' }).click()
    const dialog = page.getByRole('dialog').filter({ hasText: 'Cancel this registration?' })
    // Noon in Paris two weeks on: next week's Thursday is past.
    await page.setExtraHTTPHeaders({
      [CLOCK_SHIFT]: String(secondsToNoonInParis() + 14 * 24 * 3600),
    })

    await dialog.getByRole('button', { name: 'Yes, cancel' }).click()

    await expect(menu(page).getByText(PAST).filter({ visible: true })).toBeVisible()
    await expect(dialog).toBeHidden()
    await expect(menuTitle(page, 1)).toBeVisible()
    await expect(
      menu(page).getByRole('button', { name: 'Cancel registration…' }).filter({ visible: true }),
    ).toHaveCount(0)
  })
})

const NOTE = 'Always group my registrations in pairs.'

/** The Schedule's menu, wherever it is open. */
function menu(page: Page) {
  return page.locator('#occurrence-menu')
}

/** The Schedule of `openSchedule`, where Bruno also volunteers, and Alice is absent the whole
 * week two weeks ahead, with a note for the managers. */
async function openManagersSchedule(page: Page, request: APIRequestContext) {
  const slug = await openSchedule(page, request)
  await addMember(page.request, slug, 'Bruno', uniqueEmail('Bruno'))
  await addAbsence(page.request, slug, dayOfWeek(1, 2).iso, dayOfWeek(0, 2).iso)
  await saveNote(page.request, slug, NOTE)
  await page.reload()
  await datastarReady(page)
  await expect(weekHeadings(page).first()).toBeVisible()
  return slug
}

/** The text of Alice's absence icon: the week two weeks ahead, from Monday to Sunday. */
function absenceText() {
  const monday = dayOfWeek(1, 2)
  const sunday = dayOfWeek(0, 2)
  return `Absent ${monday.label} ${monday.iso.slice(0, 4)} – ${sunday.label} ${sunday.iso.slice(0, 4)}`
}

/** The Schedule of `openSchedule`, opened by Bruno, a volunteer, Alice holding next week's
 * Thursday. */
async function openVolunteersSchedule(page: Page, request: APIRequestContext) {
  const slug = await openSchedule(page, request)
  const email = uniqueEmail('Bruno')
  await addMember(page.request, slug, 'Bruno', email)
  await createAccount(request, 'Bruno', email)
  await page.context().clearCookies()
  await signIn(page, email)
  await page.goto(`/association/${slug}`)
  await datastarReady(page)
  await expect(weekHeadings(page).first()).toBeVisible()
  return slug
}

/** On the Schedule of `openManagersSchedule`, opens the menu of the Thursday two weeks ahead,
 * which Bruno is meanwhile proposed, and clicks Alice: "Someone took this slot in the meantime."
 * shows in the menu, which now offers to give Bruno's slot to Alice. */
async function takenInMenu(page: Page, slug: string) {
  await dayGroup(page, 2).getByRole('listitem').click()
  await expect(menuTitle(page, 2)).toBeVisible()
  await propose(
    page.request,
    slug,
    await userIdOf(page.request, slug, 'Bruno'),
    dayOfWeek(4, 2).iso,
    '10:00',
    '13:00',
  )
  await nameInMenu(page, 'Alice').click()
  await expect(menu(page).getByText(TAKEN).filter({ visible: true })).toBeVisible()
}

test.describe('Schedule menu: taking over a slot', () => {
  // /planning/ui/dialog-occurrence-menu/take-over-click
  // /planning/ui/dialog-replace-the-registration/question
  // /planning/ui/dialog-replace-the-registration/keep
  test('"Take over this slot…" asks first; "Keep it" changes nothing', async ({
    page,
    request,
  }) => {
    await openVolunteersSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()

    await menu(page).getByRole('button', { name: 'Take over this slot…' }).click()
    const dialog = page.getByRole('dialog').filter({ hasText: 'Take this slot from Alice?' })
    await expect(dialog).toBeVisible()
    await dialog.getByRole('button', { name: 'Keep it' }).click()

    await expect(dialog).toBeHidden()
    await page.reload()
    await datastarReady(page)
    await expect(dayGroup(page, 1).getByRole('listitem')).toHaveText('Alice')
  })

  // /planning/ui/dialog-occurrence-menu/outside
  test('a click outside "Take this slot from Alice?" leaves the menu open', async ({
    page,
    request,
  }) => {
    await openVolunteersSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()
    await menu(page).getByRole('button', { name: 'Take over this slot…' }).click()
    const dialog = page.getByRole('dialog').filter({ hasText: 'Take this slot from Alice?' })
    await expect(dialog).toBeVisible()

    await page.mouse.click(5, 5)

    await expect(menuTitle(page, 1)).toBeVisible()
  })

  // /planning/ui/dialog-replace-the-registration/confirm-click
  // /planning/ui/dialog-replace-the-registration/confirm-click/self
  // /planning/ui/dialog-occurrence-menu/done
  // /planning/ui/page-schedule/again
  test('"Yes, take it" closes the menu and the occurrence shows the volunteer', async ({
    page,
    request,
  }) => {
    await openVolunteersSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()

    await menu(page).getByRole('button', { name: 'Take over this slot…' }).click()
    const dialog = page.getByRole('dialog').filter({ hasText: 'Take this slot from Alice?' })
    await dialog.getByRole('button', { name: 'Yes, take it' }).click()

    await expect(dialog).toBeHidden()
    await expect(menuTitle(page, 1)).toBeHidden()
    await expect(dayGroup(page, 1).getByRole('listitem')).toHaveText('Bruno')
    await page.reload()
    await datastarReady(page)
    await expect(dayGroup(page, 1).getByRole('listitem')).toHaveText('Bruno')
  })
})

test.describe("Schedule menu: the manager's part", () => {
  // /planning/ui/dialog-occurrence-menu/register-click
  // /planning/operations/register/proposed
  // /planning/ui/component-weeks/occurrence
  // /planning/ui/dialog-occurrence-menu/register-click/proposed
  // /planning/ui/page-schedule/again
  test('a name proposes the occurrence to that member and closes the menu', async ({
    page,
    request,
  }) => {
    await openManagersSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()

    await nameInMenu(page, 'Bruno').click()

    await expect(dayGroup(page, 2).getByRole('listitem')).toHaveText(/^\s*Bruno\s*\?\s*$/)
    await expect(menuTitle(page, 2)).toBeHidden()
    await page.reload()
    await datastarReady(page)
    await expect(dayGroup(page, 2).getByRole('listitem')).toHaveText(/^\s*Bruno\s*\?\s*$/)
  })

  // /planning/ui/dialog-occurrence-menu/confirm-click
  // /planning/ui/dialog-occurrence-menu/confirm-click/confirm
  test('"Confirm" closes the menu and the occurrence shows the registration confirmed', async ({
    page,
    request,
  }) => {
    const slug = await openManagersSchedule(page, request)
    await propose(
      page.request,
      slug,
      await userIdOf(page.request, slug, 'Bruno'),
      dayOfWeek(4, 2).iso,
      '10:00',
      '13:00',
    )
    await page.reload()
    await datastarReady(page)
    await expect(dayGroup(page, 2).getByRole('listitem')).toHaveText(/^\s*Bruno\s*\?\s*$/)
    await dayGroup(page, 2).getByRole('listitem').click()

    await menu(page).getByRole('button', { name: 'Confirm', exact: true }).click()

    await expect(dayGroup(page, 2).getByRole('listitem')).toHaveText(/^\s*Bruno\s*$/)
    await expect(menuTitle(page, 2)).toBeHidden()
  })

  // /common/ui/general/failed
  // /planning/ui/dialog-occurrence-menu/error
  test('proposing when the server fails: the generic error, and the menu stays', async ({
    page,
    request,
  }) => {
    await openManagersSchedule(page, request)
    await page.route('**/propose', (route) => route.fulfill({ status: 500, body: 'failure' }))
    await dayGroup(page, 2).getByRole('listitem').click()

    await nameInMenu(page, 'Bruno').click()

    await expect(page.getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(menuTitle(page, 2)).toBeVisible()
    await expect(dayGroup(page, 2).getByRole('listitem')).toHaveText('')
  })

  // /planning/ui/dialog-occurrence-menu/hover
  // /planning/ui/dialog-occurrence-menu/note
  // /planning/ui/dialog-occurrence-menu/absent
  test('hovering an icon shows its text', async ({ page, request }) => {
    await openManagersSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()

    await expect(menu(page).getByRole('button', { name: 'Note', exact: true })).toHaveAttribute(
      'title',
      NOTE,
    )
    await expect(
      menu(page).getByRole('button', { name: absenceText(), exact: true }),
    ).toHaveAttribute('title', absenceText())
  })

  // /planning/ui/dialog-occurrence-menu/icon-click
  // /planning/ui/dialog-occurrence-menu/note
  // /planning/ui/dialog-occurrence-menu/text
  test('clicking an icon shows its text under the names, and proposes nothing', async ({
    page,
    request,
  }) => {
    await openManagersSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()

    await menu(page).getByRole('button', { name: 'Note', exact: true }).click()

    await expect(page.getByText(NOTE, { exact: true })).toBeVisible()
    await expect(menuTitle(page, 2)).toBeVisible()
    await expect(dayGroup(page, 2).getByRole('listitem')).toHaveText('')
  })

  // /planning/ui/dialog-occurrence-menu/icon-click
  // /planning/ui/dialog-occurrence-menu/text
  test('clicking the icon again hides its text', async ({ page, request }) => {
    await openManagersSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()
    const icon = menu(page).getByRole('button', { name: 'Note', exact: true })

    await icon.click()
    await expect(page.getByText(NOTE, { exact: true })).toBeVisible()
    await icon.click()

    await expect(page.getByText(NOTE, { exact: true })).toBeHidden()
    await expect(menuTitle(page, 2)).toBeVisible()
  })

  // /planning/ui/dialog-occurrence-menu/icon-click
  // /planning/ui/dialog-occurrence-menu/absent
  test('clicking another icon shows its text in place of the one shown', async ({
    page,
    request,
  }) => {
    await openManagersSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()

    await menu(page).getByRole('button', { name: 'Note', exact: true }).click()
    await menu(page).getByRole('button', { name: absenceText(), exact: true }).click()

    await expect(page.getByText(absenceText(), { exact: true })).toBeVisible()
    await expect(page.getByText(NOTE, { exact: true })).toBeHidden()
  })

  // /planning/ui/dialog-occurrence-menu/show/manager
  test('the text shown leaves when the menu opens on another occurrence', async ({
    page,
    request,
  }) => {
    await openManagersSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()
    await menu(page).getByRole('button', { name: 'Note', exact: true }).click()
    await expect(page.getByText(NOTE, { exact: true })).toBeVisible()
    await page.keyboard.press('Escape')

    await dayGroup(page, 3).getByRole('listitem').click()

    await expect(menuTitle(page, 3)).toBeVisible()
    await expect(page.getByText(NOTE, { exact: true })).toBeHidden()
  })
})

test.describe('Schedule menu: the Occurrence menu of a manager', () => {
  // /planning/ui/dialog-occurrence-menu/note
  test('the note icon is named "Note" and its description is the note', async ({
    page,
    request,
  }) => {
    await openManagersSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()

    const icon = menu(page).getByRole('button', { name: 'Note', exact: true })

    await expect(icon).toHaveAccessibleName('Note')
    await expect(icon).toHaveAccessibleDescription(NOTE)
  })

  // /planning/ui/dialog-occurrence-menu/names
  test('a taken occurrence offers the names of the other members', async ({ page, request }) => {
    await openManagersSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()

    await expect(menu(page).getByRole('button', { name: 'Cancel registration…' })).toBeVisible()
    await expect(nameInMenu(page, 'Bruno')).toBeVisible()
    await expect(nameInMenu(page, 'Alice')).toBeHidden()
  })

  // /planning/ui/dialog-occurrence-menu/move-click
  // /planning/ui/dialog-replace-the-registration/question
  // /planning/ui/dialog-replace-the-registration/keep
  test('a name on a taken occurrence asks to give the slot; "Keep it" changes nothing', async ({
    page,
    request,
  }) => {
    await openManagersSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()

    await nameInMenu(page, 'Bruno').click()
    const dialog = page
      .getByRole('dialog')
      .filter({ hasText: 'Give this slot to Bruno instead of Alice?' })
    await expect(dialog).toBeVisible()
    await dialog.getByRole('button', { name: 'Keep it' }).click()

    await expect(dialog).toBeHidden()
    await expect(dayGroup(page, 1).getByRole('listitem')).toHaveText('Alice')
    await page.reload()
    await datastarReady(page)
    await expect(dayGroup(page, 1).getByRole('listitem')).toHaveText('Alice')
  })

  // /planning/ui/dialog-replace-the-registration/confirm-click
  // /planning/ui/dialog-replace-the-registration/confirm-click/proposed
  // /planning/ui/dialog-occurrence-menu/done
  // /planning/operations/register/proposed
  test('"Yes, give it" gives the slot to that member, proposed', async ({ page, request }) => {
    await openManagersSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()

    await nameInMenu(page, 'Bruno').click()
    const dialog = page
      .getByRole('dialog')
      .filter({ hasText: 'Give this slot to Bruno instead of Alice?' })
    await dialog.getByRole('button', { name: 'Yes, give it' }).click()

    await expect(dayGroup(page, 1).getByRole('listitem')).toHaveText(/^\s*Bruno\s*\?\s*$/)
    await expect(menuTitle(page, 1)).toBeHidden()
    await page.reload()
    await datastarReady(page)
    await expect(dayGroup(page, 1).getByRole('listitem')).toHaveText(/^\s*Bruno\s*\?\s*$/)
  })

  // /planning/ui/dialog-replace-the-registration/confirm-click/taken
  // /planning/ui/dialog-occurrence-menu/refused
  // /planning/operations/register/taken
  test('"Someone took this slot in the meantime." closes the confirmation and shows in the menu', async ({
    page,
    request,
  }) => {
    await openManagersSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()
    await nameInMenu(page, 'Bruno').click()
    const dialog = page
      .getByRole('dialog')
      .filter({ hasText: 'Give this slot to Bruno instead of Alice?' })
    await expect(dialog).toBeVisible()
    const other = await page.context().newPage()
    await other.goto(page.url())
    await datastarReady(other)
    await other
      .locator('main')
      .getByRole('group', { name: dayOfWeek(4, 1).label, exact: true })
      .getByRole('listitem')
      .click()
    await other.getByRole('button', { name: 'Cancel registration…' }).click()
    await other.getByRole('button', { name: 'Yes, cancel' }).click()
    await other
      .locator('main')
      .getByRole('group', { name: dayOfWeek(4, 1).label, exact: true })
      .getByRole('listitem')
      .click()
    await other.getByRole('button', { name: 'Sign up' }).click()
    await expect(
      other
        .locator('main')
        .getByRole('group', { name: dayOfWeek(4, 1).label, exact: true })
        .getByRole('listitem'),
    ).toHaveText('Alice')

    await dialog.getByRole('button', { name: 'Yes, give it' }).click()

    await expect(menu(page).getByText(TAKEN).filter({ visible: true })).toBeVisible()
    await expect(dialog).toBeHidden()
    await expect(menuTitle(page, 1)).toBeVisible()
    await expect(page.getByText(GENERIC).filter({ visible: true })).toHaveCount(0)
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /planning/ui/dialog-replace-the-registration/error
  test('the generic error of a failed give-the-slot shows in its dialog only', async ({
    page,
    request,
  }) => {
    await openManagersSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()
    await page.route('**/propose', (route) => route.fulfill({ status: 500, body: 'failure' }))
    await nameInMenu(page, 'Bruno').click()
    const dialog = page
      .getByRole('dialog')
      .filter({ hasText: 'Give this slot to Bruno instead of Alice?' })

    await dialog.getByRole('button', { name: 'Yes, give it' }).click()

    await expect(dialog.getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(page.getByText(GENERIC).filter({ visible: true })).toHaveCount(1)
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /planning/ui/dialog-cancel-the-registration/error
  test('the generic error of a failed cancellation shows in its dialog only', async ({
    page,
    request,
  }) => {
    await openSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()
    await page.route('**/cancel', (route) => route.fulfill({ status: 500, body: 'failure' }))
    await page.getByRole('button', { name: 'Cancel registration…' }).click()
    const dialog = page.getByRole('dialog').filter({ hasText: 'Cancel this registration?' })

    await dialog.getByRole('button', { name: 'Yes, cancel' }).click()

    await expect(dialog.getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(page.getByText(GENERIC).filter({ visible: true })).toHaveCount(1)
  })

  // /common/ui/general/failure
  test('closing a failed cancellation leaves no generic error on the schedule', async ({
    page,
    request,
  }) => {
    await openSchedule(page, request)
    await dayGroup(page, 1).getByRole('listitem').click()
    await page.route('**/cancel', (route) => route.fulfill({ status: 500, body: 'failure' }))
    await page.getByRole('button', { name: 'Cancel registration…' }).click()
    const dialog = page.getByRole('dialog').filter({ hasText: 'Cancel this registration?' })
    await dialog.getByRole('button', { name: 'Yes, cancel' }).click()
    await expect(dialog.getByText(GENERIC).filter({ visible: true })).toBeVisible()

    await dialog.getByRole('button', { name: 'Keep it' }).click()
    await expect(dialog).toBeHidden()

    await expect(dayGroup(page, 1).getByRole('listitem')).toBeVisible()
    await expect(page.getByText(GENERIC).filter({ visible: true })).toHaveCount(0)
  })

  // /planning/ui/dialog-occurrence-menu/error
  test('opened again, the menu shows no message of an earlier try', async ({ page, request }) => {
    const slug = await openManagersSchedule(page, request)
    await takenInMenu(page, slug)
    await page.keyboard.press('Escape')

    await dayGroup(page, 2).getByRole('listitem').click()

    await expect(menuTitle(page, 2)).toBeVisible()
    await expect(page.getByText(TAKEN).filter({ visible: true })).toHaveCount(0)
  })
})

/** Holds the answers of the menu's loads until the test releases them, in the order of the
 * clicks. */
async function holdMenuLoads(page: Page) {
  const held: (() => void)[] = []
  await page.route('**/menu', async (route) => {
    await new Promise<void>((resolve) => held.push(resolve))
    await route.continue()
  })
  return {
    pending: () => held.length,
    release: (n: number) => held[n](),
  }
}

test.describe('Schedule menu: its load', () => {
  // /planning/ui/page-schedule/open-menu
  // /planning/ui/dialog-occurrence-menu/title
  // /planning/ui/dialog-occurrence-menu/loading
  // /planning/ui/dialog-occurrence-menu/show
  // /planning/ui/dialog-occurrence-menu/show/manager
  // /planning/ui/dialog-occurrence-menu/content
  // /planning/ui/dialog-occurrence-menu/choices
  test('the menu opens at once with its title; the rest shows when the load ends', async ({
    page,
    request,
  }) => {
    await openSchedule(page, request)
    const loads = await holdMenuLoads(page)

    await dayGroup(page, 2).getByRole('listitem').click()

    await expect(menuTitle(page, 2)).toBeVisible()
    await expect.poll(() => loads.pending()).toBe(1)
    await expect(page.getByRole('button', { name: 'Sign up' })).toHaveCount(0)
    loads.release(0)
    await expect(page.getByRole('button', { name: 'Sign up' })).toBeVisible()
    await expect(menuTitle(page, 2)).toBeVisible()
  })

  // /planning/ui/dialog-occurrence-menu/show
  test('the load of an earlier click changes nothing once a later click opened the menu', async ({
    page,
    request,
  }) => {
    await openSchedule(page, request)
    await watchActions(page)
    const loads = await holdMenuLoads(page)
    await dayGroup(page, 2).getByRole('listitem').click()
    await expect.poll(() => loads.pending()).toBe(1)
    await page.keyboard.press('Escape')
    await expect(menuTitle(page, 2)).toBeHidden()
    await dayGroup(page, 3).getByRole('listitem').click()
    await expect.poll(() => loads.pending()).toBe(2)

    loads.release(1)
    await expect(page.getByRole('button', { name: 'Sign up' })).toBeVisible()
    loads.release(0)
    await actionsEnded(page)

    await expect(menuTitle(page, 3)).toBeVisible()
    await expect(menuTitle(page, 2)).toBeHidden()
    await expect(page.getByRole('button', { name: 'Sign up' })).toHaveCount(1)
  })

  // /planning/ui/dialog-occurrence-menu/show
  test('the load of a click ending after the menu closed shows nothing', async ({
    page,
    request,
  }) => {
    await openSchedule(page, request)
    await watchActions(page)
    const loads = await holdMenuLoads(page)
    await dayGroup(page, 2).getByRole('listitem').click()
    await expect.poll(() => loads.pending()).toBe(1)
    await page.keyboard.press('Escape')
    await expect(menuTitle(page, 2)).toBeHidden()

    loads.release(0)
    await actionsEnded(page)

    await expect(menuTitle(page, 2)).toBeHidden()
    await expect(page.getByRole('button', { name: 'Sign up' })).toBeHidden()
  })

  // /planning/ui/dialog-occurrence-menu/show/failed
  // /planning/ui/dialog-occurrence-menu/content
  test('a load that fails shows only its title and the generic error', async ({
    page,
    request,
  }) => {
    await openSchedule(page, request)
    await page.route('**/menu', (route) => route.fulfill({ status: 500, body: 'failure' }))

    await dayGroup(page, 2).getByRole('listitem').click()

    await expect(menuTitle(page, 2)).toBeVisible()
    await expect(menu(page).getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Sign up' })).toBeHidden()
  })

  // /common/ui/general/signed-out
  test('signed out meanwhile, it leads to Sign in', async ({ page, request }) => {
    await openSchedule(page, request)
    const other = await page.context().newPage()
    await other.goto('/')
    await datastarReady(other)
    await other.locator('header').getByRole('button', { name: 'Alice' }).click()
    await other.getByRole('button', { name: 'Sign out' }).click()
    await expect(other.getByRole('heading', { name: 'Sign in or create an account' })).toBeVisible()
    await other.close()

    await dayGroup(page, 2).getByRole('listitem').click()

    await expect(page.getByRole('heading', { name: 'Sign in or create an account' })).toBeVisible()
  })
})

test.describe('Schedule menu: taken', () => {
  // /planning/ui/page-schedule/new-day
  // /planning/ui/dialog-occurrence-menu/register-click/taken
  test('after "Someone took this slot in the meantime." the Schedule shows who took it, the menu staying open', async ({
    page,
    request,
  }) => {
    const slug = await openManagersSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()
    await expect(menuTitle(page, 2)).toBeVisible()
    await propose(
      page.request,
      slug,
      await userIdOf(page.request, slug, 'Bruno'),
      dayOfWeek(4, 2).iso,
      '10:00',
      '13:00',
    )
    await expect(dayGroup(page, 2).getByRole('listitem')).toHaveText('')

    await nameInMenu(page, 'Alice').click()

    await expect(menu(page).getByText(TAKEN).filter({ visible: true })).toBeVisible()
    await expect(dayGroup(page, 2).getByRole('listitem')).toHaveText(/^\s*Bruno\s*\?\s*$/)
    await expect(menuTitle(page, 2)).toBeVisible()
  })

  // /planning/ui/dialog-occurrence-menu/show/manager
  // /planning/ui/dialog-occurrence-menu/register-click/taken
  test('after "Someone took this slot in the meantime." the open menu shows the occurrence as it now is', async ({
    page,
    request,
  }) => {
    const slug = await openManagersSchedule(page, request)
    await dayGroup(page, 2).getByRole('listitem').click()
    await expect(menuTitle(page, 2)).toBeVisible()
    await propose(
      page.request,
      slug,
      await userIdOf(page.request, slug, 'Bruno'),
      dayOfWeek(4, 2).iso,
      '10:00',
      '13:00',
    )

    await nameInMenu(page, 'Alice').click()

    await expect(menu(page).getByText(TAKEN).filter({ visible: true })).toBeVisible()
    await expect(
      menu(page).getByRole('button', { name: 'Cancel registration…' }).filter({ visible: true }),
    ).toBeVisible()
    await expect(
      menu(page).getByRole('button', { name: 'Sign up' }).filter({ visible: true }),
    ).toHaveCount(0)
  })
})

/** Loses the answer of the first action of `page` whose URL matches `url`: the server runs it, and
 * the page gets no answer. */
async function loseFirstAnswer(page: Page, url: string) {
  let lost = false
  await page.route(url, async (route) => {
    if (lost) return route.continue()
    lost = true
    await route.fetch()
    return route.abort()
  })
}

test.describe('Schedule menu: tried again after an answer lost', () => {
  // /planning/ui/dialog-occurrence-menu/register-click/held
  // /planning/operations/register/held
  test('"Sign up" closes the menu, the slot being theirs', async ({ page, request }) => {
    await openSchedule(page, request)
    await loseFirstAnswer(page, '**/sign-up')
    await dayGroup(page, 2).getByRole('listitem').click()
    const signUp = menu(page).getByRole('button', { name: 'Sign up' })
    await signUp.click()
    await expect(menu(page).getByText(GENERIC).filter({ visible: true })).toBeVisible()

    await signUp.click()

    await expect(menuTitle(page, 2)).toBeHidden()
    await expect(dayGroup(page, 2).getByRole('listitem')).toHaveText('Alice')
  })

  // /planning/ui/dialog-cancel-the-registration/confirm-click/already
  // /planning/ui/dialog-occurrence-menu/done
  // /planning/operations/change-registration/already
  test('"Yes, cancel" closes the confirmation and the menu', async ({ page, request }) => {
    await openSchedule(page, request)
    await loseFirstAnswer(page, '**/cancel')
    await dayGroup(page, 1).getByRole('listitem').click()
    await menu(page).getByRole('button', { name: 'Cancel registration…' }).click()
    const dialog = page.getByRole('dialog').filter({ hasText: 'Cancel this registration?' })
    const confirm = dialog.getByRole('button', { name: 'Yes, cancel' })
    await confirm.click()
    await expect(dialog.getByText(GENERIC).filter({ visible: true })).toBeVisible()

    await confirm.click()

    await expect(dialog).toBeHidden()
    await expect(menuTitle(page, 1)).toBeHidden()
    await expect(dayGroup(page, 1).getByRole('listitem').locator('s')).toHaveText('Alice')
  })
})

test.describe('Schedule menu: a try from a confirmation after a message in the menu', () => {
  // /planning/ui/dialog-occurrence-menu/fresh
  test('a confirmation closed without a try leaves the message of the menu', async ({
    page,
    request,
  }) => {
    const slug = await openManagersSchedule(page, request)
    await takenInMenu(page, slug)
    await nameInMenu(page, 'Alice').click()
    const dialog = page
      .getByRole('dialog')
      .filter({ hasText: 'Give this slot to Alice instead of Bruno?' })
    await expect(dialog).toBeVisible()

    await dialog.getByRole('button', { name: 'Keep it' }).click()

    await expect(dialog).toBeHidden()
    await expect(menu(page).getByText(TAKEN).filter({ visible: true })).toBeVisible()
  })

  // /planning/ui/dialog-replace-the-registration/confirm-click/past
  // /planning/ui/dialog-occurrence-menu/refused
  // /planning/ui/dialog-occurrence-menu/show/past
  test('a give-the-slot refused as past closes the confirmation, and the menu shows only its title and the message', async ({
    page,
    request,
  }) => {
    const slug = await openManagersSchedule(page, request)
    await takenInMenu(page, slug)
    await nameInMenu(page, 'Alice').click()
    const dialog = page
      .getByRole('dialog')
      .filter({ hasText: 'Give this slot to Alice instead of Bruno?' })
    // Noon in Paris three weeks on: the Thursday two weeks ahead is past.
    await page.setExtraHTTPHeaders({
      [CLOCK_SHIFT]: String(secondsToNoonInParis() + 21 * 24 * 3600),
    })

    await dialog.getByRole('button', { name: 'Yes, give it' }).click()

    await expect(menu(page).getByText(PAST).filter({ visible: true })).toBeVisible()
    await expect(dialog).toBeHidden()
    await expect(menuTitle(page, 2)).toBeVisible()
    await expect(page.getByText(TAKEN).filter({ visible: true })).toHaveCount(0)
    await expect(menu(page).getByText('Propose to:').filter({ visible: true })).toHaveCount(0)
  })

  // /planning/ui/dialog-occurrence-menu/fresh
  test('a failed give-the-slot clears the earlier message of the menu', async ({
    page,
    request,
  }) => {
    const slug = await openManagersSchedule(page, request)
    await takenInMenu(page, slug)
    await nameInMenu(page, 'Alice').click()
    const dialog = page
      .getByRole('dialog')
      .filter({ hasText: 'Give this slot to Alice instead of Bruno?' })
    await page.route('**/propose', (route) => route.fulfill({ status: 500, body: 'failure' }))

    await dialog.getByRole('button', { name: 'Yes, give it' }).click()

    await expect(dialog.getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await dialog.getByRole('button', { name: 'Keep it' }).click()
    await expect(dialog).toBeHidden()
    await expect(menuTitle(page, 2)).toBeVisible()
    await expect(page.getByText(TAKEN).filter({ visible: true })).toHaveCount(0)
  })

  // /planning/ui/dialog-occurrence-menu/fresh
  test('a failed take-over clears the earlier message of the menu', async ({
    page,
    request,
    browser,
  }) => {
    await signedIn(page, request)
    const slug = await createAssociation(page.request)
    await addSlot(page.request, slug, 'thursday', '10:00', '13:00')
    const email = uniqueEmail('Bruno')
    await addMember(page.request, slug, 'Bruno', email)
    await createAccount(request, 'Bruno', email)
    const context = await browser.newContext()
    const bruno = await context.newPage()
    await signIn(bruno, email)
    await bruno.goto(`/association/${slug}`)
    await datastarReady(bruno)
    await dayGroup(bruno, 2).getByRole('listitem').click()
    await expect(menuTitle(bruno, 2)).toBeVisible()
    await signUpFor(page.request, slug, dayOfWeek(4, 2).iso, '10:00', '13:00')
    await bruno.getByRole('button', { name: 'Sign up' }).click()
    await expect(menu(bruno).getByText(TAKEN).filter({ visible: true })).toBeVisible()
    await menu(bruno).getByRole('button', { name: 'Take over this slot…' }).click()
    const dialog = bruno.getByRole('dialog').filter({ hasText: 'Take this slot from Alice?' })
    await bruno.route('**/propose', (route) => route.fulfill({ status: 500, body: 'failure' }))

    await dialog.getByRole('button', { name: 'Yes, take it' }).click()

    await expect(dialog.getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await dialog.getByRole('button', { name: 'Keep it' }).click()
    await expect(dialog).toBeHidden()
    await expect(menuTitle(bruno, 2)).toBeVisible()
    await expect(bruno.getByText(TAKEN).filter({ visible: true })).toHaveCount(0)
    await context.close()
  })
})

/** Moves the browser's clock two days on and lets a minute pass, as a page left open past
 * midnight. The page must have been loaded after `page.clock.install()`. */
async function nextDay(page: Page) {
  await page.clock.fastForward('48:00:00')
  await page.clock.runFor(60_000)
}

/** Simulates a screen hidden, then shown again. */
async function setHidden(page: Page, hidden: boolean) {
  await page.evaluate((value) => {
    Object.defineProperty(document, 'hidden', { configurable: true, get: () => value })
    Object.defineProperty(document, 'visibilityState', {
      configurable: true,
      get: () => (value ? 'hidden' : 'visible'),
    })
    document.dispatchEvent(new Event('visibilitychange'))
  }, hidden)
}

/** The Schedule of `openManagersSchedule`, opened with a clock that the test moves. */
async function openScheduleWithClock(page: Page, request: APIRequestContext) {
  await page.clock.install()
  return await openManagersSchedule(page, request)
}

test.describe('Schedule: once today changes', () => {
  // /planning/ui/page-schedule/new-day
  test('it shows what changed elsewhere without a reload, an open menu staying open', async ({
    page,
    request,
  }) => {
    const slug = await openScheduleWithClock(page, request)
    await page.evaluate(
      () => ((window as unknown as { sameDocument: boolean }).sameDocument = true),
    )
    await dayGroup(page, 2).getByRole('listitem').click()
    await expect(menuTitle(page, 2)).toBeVisible()
    await signUpFor(page.request, slug, dayOfWeek(4, 3).iso, '10:00', '13:00')
    await expect(dayGroup(page, 3).getByRole('listitem')).toHaveText('')

    await nextDay(page)

    await expect(dayGroup(page, 3).getByRole('listitem')).toHaveText('Alice')
    await expect(menuTitle(page, 2)).toBeVisible()
    await expect(page.getByRole('button', { name: 'Sign up' })).toBeVisible()
    expect(
      await page.evaluate(() => (window as unknown as { sameDocument?: boolean }).sameDocument),
    ).toBe(true)
  })

  // /planning/ui/page-schedule/new-day
  test('it keeps the weeks shown, More weeks included', async ({ page, request }) => {
    const slug = await openScheduleWithClock(page, request)
    await page.getByRole('button', { name: 'More weeks' }).click()
    await expect(weekHeadings(page)).toHaveCount(10)
    await signUpFor(page.request, slug, dayOfWeek(4, 8).iso, '10:00', '13:00')

    await nextDay(page)

    await expect(dayGroup(page, 8).getByRole('listitem')).toHaveText('Alice')
    await expect(weekHeadings(page)).toHaveCount(10)
  })

  // /common/ui/general/waiting
  // /planning/ui/page-schedule/new-day
  test('More weeks stays disabled until its answer, today changing before it', async ({
    page,
    request,
  }) => {
    const slug = await openScheduleWithClock(page, request)
    let release: () => void = () => {}
    const released = new Promise<void>((resolve) => (release = resolve))
    await page.route(`**/association/${slug}/weeks`, async (route) => {
      await released
      return route.continue()
    })
    const more = page.getByRole('button', { name: 'More weeks' })
    await more.click()
    await expect(more).toBeDisabled()

    await nextDay(page)
    // Nothing shows that the weeks are not loaded again, so this waits a while.
    await page.waitForTimeout(500)

    await expect(more).toBeDisabled()
    await expect(weekHeadings(page)).toHaveCount(6)
    release()
    await expect(weekHeadings(page)).toHaveCount(10)
    await expect(more).toBeEnabled()
  })

  // /planning/ui/page-schedule/new-day
  // /planning/ui/page-schedule/more-weeks/schedule
  test('it keeps the weeks that More weeks added while it was loading', async ({
    page,
    request,
  }) => {
    const slug = await openScheduleWithClock(page, request)
    let release: () => void = () => {}
    const released = new Promise<void>((resolve) => (release = resolve))
    let loads = 0
    await page.route(/\/weeks-again\?/, async (route) => {
      loads += 1
      // Only the first load is held.
      if (loads === 1) await released
      return route.continue()
    })
    await nextDay(page)
    await expect.poll(() => loads).toBe(1)
    await page.getByRole('button', { name: 'More weeks' }).click()
    await expect(weekHeadings(page)).toHaveCount(10)
    await signUpFor(page.request, slug, dayOfWeek(4, 8).iso, '10:00', '13:00')

    const answered = page.waitForResponse(/\/weeks-again\?/)
    release()
    await answered
    // Nothing shows that the page is done with the late answer, so this waits a while.
    await page.waitForTimeout(500)
    await expect(weekHeadings(page)).toHaveCount(10)
    await page.clock.runFor(60_000)

    await expect(dayGroup(page, 8).getByRole('listitem')).toHaveText('Alice')
    await expect(weekHeadings(page)).toHaveCount(10)
  })

  // /planning/ui/page-schedule/new-day
  // /planning/ui/page-schedule/day
  test('a hidden tab asks nothing once today changes, then shows it as soon as it shows again', async ({
    page,
    request,
  }) => {
    const slug = await openScheduleWithClock(page, request)
    let asked = 0
    await page.route(/\/weeks-again\?/, (route) => {
      asked += 1
      return route.continue()
    })
    await setHidden(page, true)
    await signUpFor(page.request, slug, dayOfWeek(4, 3).iso, '10:00', '13:00')
    await nextDay(page)
    await page.clock.pauseAt((await page.evaluate(() => Date.now())) + 1000)
    // Nothing shows that nothing is asked, so this waits a while.
    await page.waitForTimeout(500)
    expect(asked).toBe(0)

    await setHidden(page, false)

    await expect(dayGroup(page, 3).getByRole('listitem')).toHaveText('Alice')
    expect(asked).toBe(1)
  })

  // /planning/ui/page-schedule/day
  // /planning/ui/page-schedule/new-day
  test('the weeks show again once, at midnight in Paris, wherever the browser is', async ({
    browser,
    request,
  }) => {
    const context = await browser.newContext({ timezoneId: 'America/New_York' })
    const page = await context.newPage()
    // Ten minutes before the midnight that follows the next noon in Paris.
    const beforeMidnight = Date.now() + (secondsToNoonInParis() + (11 * 60 + 50) * 60) * 1000
    await page.clock.install({ time: beforeMidnight })
    await openManagersSchedule(page, request)
    let asked = 0
    await page.route(/\/weeks-again\?/, (route) => {
      asked += 1
      return route.continue()
    })

    await page.clock.runFor(5 * 60_000)
    expect(asked).toBe(0)
    const answered = page.waitForResponse(/\/weeks-again\?/)
    await page.clock.runFor(6 * 60_000)
    await answered
    await page.clock.runFor(10 * 60_000)

    expect(asked).toBe(1)
    await context.close()
  })

  // /common/ui/general/signed-out
  test('signed out meanwhile, it leads to Sign in', async ({ page, request }) => {
    await openScheduleWithClock(page, request)
    const other = await page.context().newPage()
    await other.goto('/')
    await datastarReady(other)
    await other.locator('header').getByRole('button', { name: 'Alice' }).click()
    await other.getByRole('button', { name: 'Sign out' }).click()
    await expect(other.getByRole('heading', { name: 'Sign in or create an account' })).toBeVisible()
    await other.close()

    await nextDay(page)

    await expect(page.getByRole('heading', { name: 'Sign in or create an account' })).toBeVisible()
  })

  // /planning/ui/page-schedule/new-day/failed
  test('when it fails, the Schedule stays as it was, with no message', async ({
    page,
    request,
  }) => {
    const slug = await openScheduleWithClock(page, request)
    let refreshes = 0
    await page.route(/\/weeks-again\?/, (route) => {
      if (route.request().method() !== 'GET') return route.continue()
      refreshes += 1
      return route.fulfill({ status: 500, body: 'failure' })
    })
    await signUpFor(page.request, slug, dayOfWeek(4, 3).iso, '10:00', '13:00')
    const answered = page.waitForResponse(/\/weeks-again\?/)

    await nextDay(page)
    await answered
    // Nothing shows that the page is done with the failed answer, so this waits a while.
    await page.waitForTimeout(500)

    expect(refreshes).toBeGreaterThan(0)
    await expect(dayGroup(page, 3).getByRole('listitem')).toHaveText('')
    await expect(weekHeadings(page)).toHaveCount(6)
    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toHaveCount(0)
  })
})

/** The Schedule on a narrow screen, opened at noon in Paris on a day shifted to fall on `weekday`
 * (1 = Monday … 7 = Sunday). `day(weeksAhead, weekday)` gives a date relative to that day's
 * week. */
async function openNarrowOn(
  page: Page,
  request: APIRequestContext,
  weekday: number,
  slots: string[],
  period?: (day: NarrowDay) => [string, string],
) {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Paris',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(new Date())
  const part = (type: string) => Number(parts.find((p) => p.type === type)?.value)
  const parisToday = new Date(Date.UTC(part('year'), part('month') - 1, part('day'), 12))
  const isoWeekday = (date: Date) => ((date.getUTCDay() + 6) % 7) + 1
  const shiftDays = (weekday - isoWeekday(parisToday) + 7) % 7
  const today = new Date(parisToday.getTime() + shiftDays * 24 * 3600 * 1000)
  const day: NarrowDay = (weeksAhead, wd) => {
    const date = new Date(
      today.getTime() + (7 * weeksAhead + wd - isoWeekday(today)) * 24 * 3600 * 1000,
    )
    return {
      iso: date.toISOString().slice(0, 10),
      label: `${WEEKDAYS[date.getUTCDay()]} ${date.getUTCDate()} ${MONTHS[date.getUTCMonth()]}`,
    }
  }

  await page.setViewportSize({ width: 400, height: 900 })
  await signedIn(page, request)
  const slug = await createAssociation(page.request)
  for (const slot of slots) await addSlot(page.request, slug, slot, '10:00', '13:00')
  if (period) await setPeriod(page.request, slug, ...period(day))
  await page.setExtraHTTPHeaders({
    [CLOCK_SHIFT]: String(secondsToNoonInParis() + shiftDays * 24 * 3600),
  })
  await page.goto(`/association/${slug}`)
  await datastarReady(page)
  await expect(weekHeadings(page).first()).toBeVisible()
  return day
}

type NarrowDay = (weeksAhead: number, weekday: number) => { iso: string; label: string }

/** The one line shown whose text starts with `start`, and its box. */
async function lineBox(page: Page, start: string) {
  const line = page
    .locator('main')
    .getByText(new RegExp(`^${start} · `))
    .filter({ visible: true })
  await expect(line).toHaveCount(1)
  return (await line.boundingBox())!
}

async function rowBox(page: Page, label: string) {
  const row = page.getByRole('group', { name: label, exact: true })
  await expect(row).toBeVisible()
  return (await row.boundingBox())!
}

/** The title of the week that holds the row of `label`. */
async function weekTitleBox(page: Page, label: string) {
  const row = await rowBox(page, label)
  const boxes = await Promise.all(
    (await weekHeadings(page).all()).map(async (heading) => (await heading.boundingBox())!),
  )
  return boxes.filter((box) => box.y < row.y).at(-1)!
}

type Box = { y: number; height: number }

/** `upper` ends above where `lower` starts. */
function above(upper: Box, lower: Box) {
  expect(upper.y + upper.height).toBeLessThanOrEqual(lower.y)
}

test.describe('Schedule on a narrow screen', () => {
  // /planning/ui/component-weeks/narrow-lines
  test('the Today line sits before the first day of the current week dated today or later', async ({
    page,
    request,
  }) => {
    const day = await openNarrowOn(page, request, 3, ['monday', 'wednesday', 'friday'])

    const line = await lineBox(page, 'Today')

    above(await rowBox(page, day(0, 1).label), line)
    above(line, await rowBox(page, day(0, 3).label))
  })

  // /planning/ui/component-weeks/narrow-lines
  test('the Today line sits before the next day when today has none', async ({ page, request }) => {
    const day = await openNarrowOn(page, request, 4, ['monday', 'friday'])

    const line = await lineBox(page, 'Today')

    above(await rowBox(page, day(0, 1).label), line)
    above(line, await rowBox(page, day(0, 5).label))
  })

  // /planning/ui/component-weeks/narrow-lines
  test('with no day left in the current week, the Today line sits after its last day', async ({
    page,
    request,
  }) => {
    const day = await openNarrowOn(page, request, 6, ['monday', 'wednesday'])

    const line = await lineBox(page, 'Today')

    above(await rowBox(page, day(0, 3).label), line)
    above(line, await weekTitleBox(page, day(1, 1).label))
  })

  // /planning/ui/component-weeks/narrow-lines
  test('the Planning start line sits before the first day of its week from the first date on', async ({
    page,
    request,
  }) => {
    const day = await openNarrowOn(page, request, 3, ['monday', 'friday'], (d) => [
      d(1, 3).iso,
      d(3, 7).iso,
    ])

    const line = await lineBox(page, 'Planning start')

    above(await rowBox(page, day(1, 1).label), line)
    above(line, await rowBox(page, day(1, 5).label))
  })

  // /planning/ui/component-weeks/narrow-lines
  test('with no day of its week from the first date on, the Planning start line sits after its last day', async ({
    page,
    request,
  }) => {
    const day = await openNarrowOn(page, request, 3, ['monday', 'friday'], (d) => [
      d(1, 6).iso,
      d(3, 7).iso,
    ])

    const line = await lineBox(page, 'Planning start')

    above(await rowBox(page, day(1, 5).label), line)
    above(line, await weekTitleBox(page, day(2, 1).label))
  })

  // /planning/ui/component-weeks/narrow-lines
  test('the Planning end line sits after the last day of its week up to the last date', async ({
    page,
    request,
  }) => {
    const day = await openNarrowOn(page, request, 3, ['monday', 'friday'], (d) => [
      d(1, 1).iso,
      d(2, 3).iso,
    ])

    const line = await lineBox(page, 'Planning end')

    above(await rowBox(page, day(2, 1).label), line)
    above(line, await rowBox(page, day(2, 5).label))
  })

  // /planning/ui/component-weeks/narrow-lines
  test('with no day of its week up to the last date, the Planning end line sits before its first day, below its title', async ({
    page,
    request,
  }) => {
    const day = await openNarrowOn(page, request, 3, ['wednesday', 'friday'], (d) => [
      d(1, 1).iso,
      d(2, 2).iso,
    ])

    const line = await lineBox(page, 'Planning end')

    above(await weekTitleBox(page, day(2, 3).label), line)
    above(line, await rowBox(page, day(2, 3).label))
  })

  // /planning/ui/component-weeks/narrow-order
  test('lines at the same place come in the order of their dates', async ({ page, request }) => {
    const day = await openNarrowOn(page, request, 3, ['thursday', 'friday'], (d) => [
      d(1, 1).iso,
      d(1, 2).iso,
    ])

    const start = await lineBox(page, 'Planning start')
    const end = await lineBox(page, 'Planning end')

    above(await weekTitleBox(page, day(1, 4).label), start)
    above(start, end)
    above(end, await rowBox(page, day(1, 4).label))
  })

  // /planning/ui/component-weeks/narrow-order
  test('the Today line comes first among lines of the same date', async ({ page, request }) => {
    const day = await openNarrowOn(page, request, 3, ['monday', 'friday'], (d) => [
      d(-1, 1).iso,
      d(0, 3).iso,
    ])

    const today = await lineBox(page, 'Today')
    const end = await lineBox(page, 'Planning end')

    above(await rowBox(page, day(0, 1).label), today)
    above(today, end)
    above(end, await rowBox(page, day(0, 5).label))
  })
})
