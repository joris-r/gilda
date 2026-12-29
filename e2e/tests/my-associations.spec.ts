import { expect, test, type APIRequestContext, type Page } from '@playwright/test'
import {
  addClosure,
  addSlot,
  changeIdentifierElsewhere,
  clearPeriod,
  createAssociation,
  setPeriod,
  signUpFor,
  signedIn,
  uniqueSlug,
  datastarReady,
} from './helpers'

const GENERIC = 'Something went wrong. Try again.'
const MALFORMED =
  'Use only lowercase letters, digits and hyphens, starting and ending with a letter or a digit.'
const TAKEN = 'This association identifier is already taken.'

function nameField(page: Page) {
  return page.getByLabel('Name', { exact: true })
}

function identifierField(page: Page) {
  return page.getByLabel('Association identifier')
}

function createButton(page: Page) {
  return page.getByRole('button', { name: 'Create association' })
}

const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** Next week's Thursday, as the actions take it and as My associations shows it. */
function nextThursday() {
  const day = new Date()
  day.setHours(12, 0, 0, 0)
  day.setDate(day.getDate() - ((day.getDay() + 6) % 7) + 7 + 3)
  const iso = `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`
  return {
    iso,
    label: `${WEEKDAYS[day.getDay()]} ${day.getDate()} ${MONTHS[day.getMonth()]} ${day.getFullYear()}`,
  }
}

/** Alice, signed in on `page`, manages Jardin partagé, open on Thursdays from 10:00 to 13:00. */
async function withAssociation(page: Page, request: APIRequestContext) {
  await signedIn(page, request)
  const slug = await createAssociation(page.request)
  await addSlot(page.request, slug, 'thursday', '10:00', '13:00')
  return slug
}

function jardin(page: Page) {
  return page.locator('main').getByRole('listitem').filter({ hasText: 'Jardin partagé' })
}

test.describe('My associations', () => {
  // /home/ui/page-my-associations/new-click
  // /core/ui/page-new-association/cancel-click
  // /core/ui/component-header/path
  // /core/ui/component-header/new
  // /home/ui/page-my-associations/none
  test('New association leads to its screen, and Cancel back', async ({ page, request }) => {
    await signedIn(page, request)

    await page.getByRole('link', { name: 'New association' }).click()
    await expect(page).toHaveURL(/\/association\/new$/)
    await expect(page.locator('header').getByText('New association')).toBeVisible()
    await expect(page.locator('main').getByRole('heading')).toHaveCount(0)
    await datastarReady(page)

    await page.getByRole('link', { name: 'Cancel' }).click()
    await expect(page).toHaveURL(/\/$/)
    await expect(page.getByText('You are not a member of any association yet.')).toBeVisible()
  })

  // /core/ui/component-header/home
  // /core/ui/component-header/home-click
  test("the header's My associations leads back from New association", async ({
    page,
    request,
  }) => {
    await signedIn(page, request)
    await page.goto('/association/new')
    await datastarReady(page)

    await page.locator('header').getByRole('link', { name: 'My associations' }).click()

    await expect(page).toHaveURL(/\/$/)
  })

  // /home/ui/page-my-associations/schedule-click
  test("a name leads to the association's Schedule", async ({ page, request }) => {
    await signedIn(page, request)
    const slug = uniqueSlug()
    await page.goto('/association/new')
    await datastarReady(page)
    await nameField(page).fill('Jardin partagé')
    await identifierField(page).fill(slug)
    await createButton(page).click()
    await expect(page).toHaveURL(new RegExp(`/association/${slug}$`))
    await page.goto('/')
    await datastarReady(page)

    await page.getByRole('link', { name: 'Jardin partagé' }).click()

    await expect(page).toHaveURL(new RegExp(`/association/${slug}$`))
  })
})

test.describe('Registrations summary', () => {
  // /home/ui/page-my-associations/acknowledge-click/cancel
  // /home/ui/page-my-associations/registration-click
  // /home/operations/list-my-associations/obsolete
  test('OK cancels the obsolete registration, which no longer shows', async ({ page, request }) => {
    const slug = await withAssociation(page, request)
    const thursday = nextThursday().iso
    await signUpFor(page.request, slug, thursday, '10:00', '13:00')
    await addClosure(page.request, slug, thursday, thursday)
    await page.goto('/')
    await datastarReady(page)
    await expect(jardin(page)).toContainText('this slot no longer takes place.')

    await jardin(page).getByRole('button', { name: 'OK', exact: true }).click()

    await expect(jardin(page)).not.toContainText('this slot no longer takes place.')
    await expect(jardin(page)).not.toContainText(nextThursday().label)
    await expect(jardin(page).getByRole('button', { name: 'OK', exact: true })).toHaveCount(0)
    await expect(page).toHaveURL(/\/$/)
  })

  // /common/ui/general/failed
  // /home/ui/page-my-associations/error
  // /home/ui/page-my-associations/acknowledge-click/cancel
  test('when the server fails, OK shows the generic error below New association, until OK works', async ({
    page,
    request,
  }) => {
    const slug = await withAssociation(page, request)
    const thursday = nextThursday().iso
    await signUpFor(page.request, slug, thursday, '10:00', '13:00')
    await addClosure(page.request, slug, thursday, thursday)
    await page.goto('/')
    await datastarReady(page)
    const ok = jardin(page).getByRole('button', { name: 'OK', exact: true })
    const error = page.locator('main').getByText(GENERIC).filter({ visible: true })
    await expect(ok).toBeVisible()
    await expect(error).toHaveCount(0)
    await page.route('**/summary/**', (route) => route.fulfill({ status: 500, body: 'failure' }))

    await ok.click()

    await expect(error).toHaveCount(1)
    await expect(jardin(page)).toContainText('this slot no longer takes place.')
    const link = await page.getByRole('link', { name: 'New association' }).boundingBox()
    const message = await error.boundingBox()
    expect(message!.y).toBeGreaterThanOrEqual(link!.y + link!.height)

    await page.unroute('**/summary/**')
    await ok.click()

    await expect(jardin(page)).not.toContainText('this slot no longer takes place.')
    await expect(error).toHaveCount(0)
  })

  // /home/ui/page-my-associations/acknowledge-click/member
  // /home/ui/page-my-associations/acknowledge-click/cancel
  // /home/ui/page-my-associations/show/listed
  test('the error of an OK refused in an association goes once OK works in another', async ({
    page,
    request,
  }) => {
    await signedIn(page, request)
    const thursday = nextThursday().iso
    const slugs: Record<string, string> = {}
    for (const name of ['Jardin partagé', 'Repair Café']) {
      const slug = await createAssociation(page.request, name)
      slugs[name] = slug
      await addSlot(page.request, slug, 'thursday', '10:00', '13:00')
      await signUpFor(page.request, slug, thursday, '10:00', '13:00')
      await addClosure(page.request, slug, thursday, thursday)
    }
    const okIn = (name: string) =>
      page
        .locator('main')
        .getByRole('listitem')
        .filter({ hasText: name })
        .getByRole('button', { name: 'OK', exact: true })
    await page.goto('/')
    await datastarReady(page)
    // The page keeps the former identifier, so that its OK is refused.
    await changeIdentifierElsewhere(page, slugs['Jardin partagé'])
    const error = jardin(page).getByText(GENERIC).filter({ visible: true })
    await okIn('Jardin partagé').click()
    await expect(error).toBeVisible()

    await okIn('Repair Café').click()

    await expect(okIn('Repair Café')).toHaveCount(0)
    await expect(jardin(page)).toBeVisible()
    await expect(error).toHaveCount(0)

    // Shown again with its new identifier, its OK works.
    await okIn('Jardin partagé').click()

    await expect(okIn('Jardin partagé')).toHaveCount(0)
  })
})

test.describe('Registrations summary: to the Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 400 })
  })

  /** The Thursday `weeksAhead` weeks after the current week's, as the actions take it, as My
   * associations shows it, and as the Schedule names its day. */
  function thursday(weeksAhead: number) {
    const day = new Date()
    day.setHours(12, 0, 0, 0)
    day.setDate(day.getDate() - ((day.getDay() + 6) % 7) + 7 * weeksAhead + 3)
    const iso = `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`
    const short = `${WEEKDAYS[day.getDay()]} ${day.getDate()} ${MONTHS[day.getMonth()]}`
    return { iso, label: `${short} ${day.getFullYear()}`, day: short }
  }

  function registration(page: Page, label: string) {
    return jardin(page).getByRole('listitem').filter({ hasText: label })
  }

  function occurrenceOn(page: Page, day: string, times = '10–13') {
    const labelled = `[aria-label*="${times}"]`
    return page
      .getByRole('group', { name: day, exact: true })
      .locator(`li${labelled}, li:has(${labelled})`)
  }

  /** How far the top of the Today line is below the bottom of the header, in pixels. */
  async function todayBelowHeader(page: Page) {
    const line = await page
      .locator('main')
      .getByText(/^Today · /)
      .filter({ visible: true })
      .boundingBox()
    const header = await page.locator('header').boundingBox()
    expect(line).not.toBeNull()
    expect(header).not.toBeNull()
    return line!.y - (header!.y + header!.height)
  }

  // /home/ui/page-my-associations/registration-click
  // /planning/ui/page-schedule/arrive
  test('a registration leads to the Schedule, scrolled to its occurrence', async ({
    page,
    request,
  }) => {
    const slug = await withAssociation(page, request)
    await addSlot(page.request, slug, 'thursday', '14:00', '16:00')
    const far = thursday(4)
    await signUpFor(page.request, slug, thursday(1).iso, '10:00', '13:00')
    await signUpFor(page.request, slug, far.iso, '10:00', '13:00')
    await signUpFor(page.request, slug, far.iso, '14:00', '16:00')
    await page.goto('/')
    await datastarReady(page)

    await registration(page, `${far.label}, 14:00–16:00`).getByRole('link').click()

    await expect(page).toHaveURL(new RegExp(`/association/${slug}(?:[?#/].*)?$`))
    await datastarReady(page)
    await expect(occurrenceOn(page, far.day, '14–16')).toBeInViewport()
  })

  // /home/ui/page-my-associations/registration-click
  // /planning/ui/page-schedule/arrive
  test('an obsolete registration leads to the Schedule, scrolled to it', async ({
    page,
    request,
  }) => {
    const slug = await withAssociation(page, request)
    const far = thursday(4)
    await signUpFor(page.request, slug, far.iso, '10:00', '13:00')
    await addClosure(page.request, slug, far.iso, far.iso)
    await page.goto('/')
    await datastarReady(page)
    await expect(registration(page, far.label)).toContainText('this slot no longer takes place.')

    await registration(page, far.label).getByRole('link').click()

    await expect(page).toHaveURL(new RegExp(`/association/${slug}(?:[?#/].*)?$`))
    await datastarReady(page)
    await expect(occurrenceOn(page, far.day)).toContainText('obsolete')
    await expect(occurrenceOn(page, far.day)).toBeInViewport()
  })

  /** How far the top of the Planning start line is below the bottom of the header, in pixels. */
  async function planningStartBelowHeader(page: Page) {
    const line = await page
      .locator('main')
      .getByText(/^Planning start · /)
      .filter({ visible: true })
      .boundingBox()
    const header = await page.locator('header').boundingBox()
    expect(line).not.toBeNull()
    expect(header).not.toBeNull()
    return line!.y - (header!.y + header!.height)
  }

  // /home/ui/page-my-associations/choose-click
  // /planning/ui/page-schedule/period
  test('Choose your slots leads to the Schedule, scrolled to the Planning start line', async ({
    page,
    request,
  }) => {
    const slug = await withAssociation(page, request)
    await setPeriod(page.request, slug, thursday(2).iso, thursday(6).iso)
    await page.goto('/')
    await datastarReady(page)

    await jardin(page).getByRole('link', { name: 'Choose your slots' }).click()

    await expect(page).toHaveURL(new RegExp(`/association/${slug}(?:[?#/].*)?$`))
    await datastarReady(page)
    await expect
      .poll(async () => Math.abs(await planningStartBelowHeader(page)))
      .toBeLessThanOrEqual(1)
  })

  // /planning/ui/page-schedule/period
  test('with the Planning start line out of the shown weeks, it opens at the Today line', async ({
    page,
    request,
  }) => {
    const slug = await withAssociation(page, request)
    await setPeriod(page.request, slug, thursday(-3).iso, thursday(1).iso)
    await page.goto('/')
    await datastarReady(page)

    await jardin(page).getByRole('link', { name: 'Choose your slots' }).click()

    await expect(page).toHaveURL(new RegExp(`/association/${slug}(?:[?#/].*)?$`))
    await datastarReady(page)
    await expect(occurrenceOn(page, thursday(1).day)).toBeVisible()
    await expect(page.locator('main').getByText(/^Planning end · /)).toBeAttached()
    await expect(page.locator('main').getByText(/^Planning start · /)).toHaveCount(0)
    await expect.poll(async () => Math.abs(await todayBelowHeader(page))).toBeLessThanOrEqual(1)
  })

  // /planning/ui/page-schedule/period
  test('with the planning period cleared since, it opens at the Today line', async ({
    page,
    request,
  }) => {
    const slug = await withAssociation(page, request)
    await setPeriod(page.request, slug, thursday(2).iso, thursday(6).iso)
    await page.goto('/')
    await datastarReady(page)
    const href = await jardin(page)
      .getByRole('link', { name: 'Choose your slots' })
      .getAttribute('href')
    expect(href).not.toBeNull()
    await clearPeriod(page.request, slug)

    await page.goto(href!)
    await datastarReady(page)

    await expect(occurrenceOn(page, thursday(1).day)).toBeVisible()
    await expect(page.locator('main').getByText(/^Planning start · /)).toHaveCount(0)
    await expect.poll(async () => Math.abs(await todayBelowHeader(page))).toBeLessThanOrEqual(1)
  })

  // /planning/ui/page-schedule/arrive
  test('with nothing left at that slot, it opens at the Today line', async ({ page, request }) => {
    const slug = await withAssociation(page, request)
    const far = thursday(4)
    await signUpFor(page.request, slug, thursday(1).iso, '10:00', '13:00')
    await signUpFor(page.request, slug, far.iso, '10:00', '13:00')
    await addClosure(page.request, slug, far.iso, far.iso)
    await page.goto('/')
    await datastarReady(page)
    const href = await registration(page, far.label).getByRole('link').getAttribute('href')
    expect(href).not.toBeNull()
    await registration(page, far.label).getByRole('button', { name: 'OK', exact: true }).click()
    await expect(jardin(page)).not.toContainText(far.label)

    await page.goto(href!)
    await datastarReady(page)

    await expect(occurrenceOn(page, thursday(1).day)).toBeVisible()
    await expect.poll(async () => Math.abs(await todayBelowHeader(page))).toBeLessThanOrEqual(1)
  })
})

test.describe('New association', () => {
  test.beforeEach(async ({ page, request }) => {
    await signedIn(page, request)
    await page.goto('/association/new')
    await datastarReady(page)
  })

  // /core/ui/page-new-association/slug
  // /core/model/slug/derived-slug
  test('Association identifier follows Name', async ({ page }) => {
    const examples = [
      ['Jardin partagé des Lilas', 'jardin-partage-des-lilas'],
      ['Repair Café  &  Co', 'repair-cafe-co'],
      ['  --Été à Noël!-- ', 'ete-a-noel'],
      ['CAPITALES 2026', 'capitales-2026'],
      ['a'.repeat(60), 'a'.repeat(50)],
      [`${'a'.repeat(49)} bcd`, 'a'.repeat(49)],
      ['!!!', ''],
    ]

    for (const [name, slug] of examples) {
      await nameField(page).fill(name)
      await expect(identifierField(page)).toHaveValue(slug)
    }
  })

  // /core/ui/page-new-association/slug
  test('once edited, Association identifier no longer follows Name', async ({ page }) => {
    await nameField(page).fill('Jardin')
    await identifierField(page).fill('mon-jardin')

    await nameField(page).fill('Jardin des Lilas')

    await expect(identifierField(page)).toHaveValue('mon-jardin')
  })

  // /core/ui/page-new-association/create
  test('Create association is enabled only when Name is not blank and Association identifier not empty', async ({
    page,
  }) => {
    await expect(createButton(page)).toBeDisabled()

    await nameField(page).fill('Jardin')
    await expect(createButton(page)).toBeEnabled()

    await identifierField(page).fill('')
    await expect(createButton(page)).toBeDisabled()

    await nameField(page).fill('')
    await identifierField(page).fill('jardin')
    await expect(createButton(page)).toBeDisabled()

    await nameField(page).fill(' \t ')
    await expect(createButton(page)).toBeDisabled()

    for (const blank of ['\u00a0', '\u200b', '\u200c', '\u200d', '\u2060', '\ufeff']) {
      await nameField(page).fill(blank)
      await expect(createButton(page)).toBeDisabled()
    }

    await nameField(page).fill(' Jardin ')
    await expect(createButton(page)).toBeEnabled()
  })

  // /core/ui/page-new-association/submit/created
  // /core/operations/create-association/created
  // /home/ui/page-my-associations/role
  test("creating leads to the new association's Schedule, and My associations lists it as manager", async ({
    page,
  }) => {
    const name = `Jardin ${uniqueSlug()}`
    const slug = name.toLowerCase().replace(' ', '-')

    await nameField(page).fill(name)
    await createButton(page).click()

    await expect(page).toHaveURL(new RegExp(`/association/${slug}$`))
    await page.goto('/')
    await datastarReady(page)
    const line = page.getByRole('listitem').filter({ hasText: name })
    await expect(line).toContainText(/manager/i)
  })

  // /core/ui/page-new-association/submit/slug
  // /common/ui/general/kept
  test('a malformed slug shows its message, and what was typed stays', async ({ page }) => {
    await nameField(page).fill('Jardin')
    await identifierField(page).fill('Not A Slug')
    await createButton(page).click()

    await expect(page.getByText(MALFORMED)).toBeVisible()
    await expect(page).toHaveURL(/\/association\/new$/)
    await expect(nameField(page)).toHaveValue('Jardin')
    await expect(identifierField(page)).toHaveValue('Not A Slug')
  })

  // /core/ui/page-new-association/submit/taken
  test('a taken slug shows its message', async ({ page }) => {
    await nameField(page).fill('Jardin')
    await identifierField(page).fill('new')
    await createButton(page).click()

    await expect(page.getByText(TAKEN)).toBeVisible()
    await expect(page).toHaveURL(/\/association\/new$/)
  })

  // /common/ui/general/failed
  // /common/ui/general/kept
  test('when the server fails: the generic error message, and what was typed stays', async ({
    page,
  }) => {
    await page.route('**/association/new', (route) =>
      route.request().method() === 'POST'
        ? route.fulfill({ status: 500, body: 'failure' })
        : route.continue(),
    )

    await nameField(page).fill('Jardin')
    await createButton(page).click()

    await expect(page.locator('main').getByText(GENERIC)).toBeVisible()
    await expect(nameField(page)).toHaveValue('Jardin')
    await expect(identifierField(page)).toHaveValue('jardin')
  })
})
