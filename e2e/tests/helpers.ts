import { expect, type APIRequestContext, type Locator, type Page } from '@playwright/test'

export const PASSWORD = 'correct horse'

/** The header Datastar sends with each action of a page of the application. */
export const DATASTAR = { 'Datastar-Request': 'true' }

const MAILPIT_URL = process.env.MAILPIT_URL ?? 'http://localhost:18025'

export function uniqueEmail(name: string) {
  return `${name.toLowerCase()}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@example.org`
}

/** The text of the latest email Mailpit caught for `email`, waiting for one. */
async function latestText(email: string, timeout = 5000): Promise<string> {
  const deadline = Date.now() + timeout
  while (true) {
    const search = await fetch(
      `${MAILPIT_URL}/api/v1/search?query=${encodeURIComponent(`to:${email}`)}`,
    )
    const { messages } = (await search.json()) as { messages: { ID: string; Created: string }[] }
    if (messages.length > 0) {
      // Mailpit IDs are not ordered by time; Created has millisecond precision.
      const latest = messages.reduce((a, b) =>
        Date.parse(a.Created) > Date.parse(b.Created) ? a : b,
      )
      const message = await fetch(`${MAILPIT_URL}/api/v1/message/${latest.ID}`)
      const { Text: text } = (await message.json()) as { Text: string }
      return text
    }
    if (Date.now() > deadline) throw new Error(`no email was sent to ${email}`)
    await new Promise((resolve) => setTimeout(resolve, 200))
  }
}

/** Reads the latest email Mailpit caught for `email`, and returns the path and query of its first
 * link. */
export async function latestLink(email: string, timeout = 5000): Promise<string> {
  const match = /https?:\/\/\S+/.exec(await latestText(email, timeout))
  if (!match) throw new Error(`no link in the email sent to ${email}`)
  const url = new URL(match[0])
  return url.pathname + url.search
}

/** Reads the latest sign-in code Mailpit caught for `email`: the line of six digits alone. */
export async function latestCode(email: string, timeout = 5000): Promise<string> {
  const match = /^\s*(\d{6})\s*$/m.exec(await latestText(email, timeout))
  if (!match) throw new Error(`no code in the email sent to ${email}`)
  return match[1]
}

/** How many emails Mailpit caught for `email`. */
export async function emailCount(email: string): Promise<number> {
  const search = await fetch(
    `${MAILPIT_URL}/api/v1/search?query=${encodeURIComponent(`to:${email}`)}`,
  )
  const { messages } = (await search.json()) as { messages: unknown[] }
  return messages.length
}

/** Waits for a new email to `email`, once `before` were caught, and returns the code it gives. */
export async function newCode(email: string, before: number): Promise<string> {
  await expect.poll(() => emailCount(email)).toBeGreaterThan(before)
  return latestCode(email)
}

/** The button of the display name `name` in the Schedule's menu (`#occurrence-menu`): the
 * occurrences of the Schedule are buttons too, named after their registrations, so a name is
 * looked up within the menu. */
export function nameInMenu(page: Page, name: string) {
  return page.locator('#occurrence-menu').getByRole('button', { name, exact: true })
}

/** Waits for Datastar to have started on `page`, so that what the test does next is not lost. */
export async function datastarReady(page: Page) {
  await page.locator('body[data-ready]').waitFor({ state: 'attached' })
}

/** Runs `action`, which leads `page` to another page, and waits for Datastar to have started on
 * that page. */
export async function leadsElsewhere(page: Page, action: () => Promise<unknown>) {
  const navigated = page.waitForEvent('framenavigated', (frame) => frame === page.mainFrame())
  await action()
  await navigated
  await datastarReady(page)
}

/** Follows `link`, and waits for Datastar to have started on the page it opens. */
export async function follow(link: Locator) {
  await leadsElsewhere(link.page(), () => link.click())
}

/** Counts, on every page `page` loads from now on, the actions Datastar starts, ends and retries.
 * Counts only the actions started from now on: an action already running when it is called (its
 * result shown before its response ended) is left out. */
export async function watchActions(page: Page) {
  const install = () => {
    const w = window as unknown as { gildaActions?: Record<string, number> }
    if (w.gildaActions) return
    const actions = { started: 0, finished: 0, retrying: 0 }
    w.gildaActions = actions
    // The actions started and not yet finished, by the element that started them.
    const open = new Map<Element, number>()
    document.addEventListener('datastar-fetch', (event) => {
      const { type, el } = (event as CustomEvent<{ type: string; el: Element }>).detail
      if (!(type in actions)) return
      if (type === 'started') {
        open.set(el, (open.get(el) ?? 0) + 1)
      } else {
        const running = open.get(el) ?? 0
        if (running === 0) return
        if (type === 'finished') open.set(el, running - 1)
      }
      actions[type as keyof typeof actions] += 1
    })
  }
  await page.addInitScript(install)
  await page.evaluate(install)
}

/** Waits until no action Datastar started on `page` can be sent again: each one has ended and,
 * unless `retries` allows them, none was waiting for a retry. Needs `watchActions(page)` first. */
export async function actionsEnded(page: Page, { retries = false } = {}) {
  const actions = () =>
    page.evaluate(
      () => (window as unknown as { gildaActions: Record<string, number> }).gildaActions,
    )
  await expect
    .poll(async () => {
      const { started, finished, retrying } = await actions()
      return (!retries && retrying > 0) || started === finished
    })
    .toBe(true)
  if (!retries) expect((await actions()).retrying).toBe(0)
}

const GENERIC = 'Something went wrong. Try again.'

export function uniqueSlug() {
  return `e2e-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
}

/** Creates the account of `displayName` with a sign-in code, then sets its password to PASSWORD,
 * and returns the email; `request` is then signed in as that user. */
export async function createAccount(
  request: APIRequestContext,
  displayName = 'Alice',
  email = uniqueEmail(displayName),
) {
  expect(
    (await request.post('/sign-in/send-code', { headers: DATASTAR, data: { email } })).status(),
  ).toBe(200)
  const code = await latestCode(email)
  const signedIn = await request.post('/sign-in/code', {
    headers: DATASTAR,
    data: { email, code, displayName, shared: false },
  })
  expect(await signedIn.text()).toContain('window.location')
  const set = await request.post('/set-password', {
    headers: DATASTAR,
    data: { password: PASSWORD },
  })
  expect(await set.text()).toContain('Your password is set.')
  return email
}

/** Continues on the email step of the Sign in that `page` shows, with `email`. */
export async function continueWith(page: Page, email: string) {
  await page.getByLabel('Email', { exact: true }).fill(email)
  await page.getByRole('button', { name: 'Continue' }).click()
}

/** Signs in on `page` with Sign in, and waits for My associations. */
export async function signIn(page: Page, email: string, password = PASSWORD) {
  await page.goto('/')
  await datastarReady(page)
  await continueWith(page, email)
  await page.getByLabel('Password', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.locator('header').getByText('My associations')).toBeVisible()
  await datastarReady(page)
}

/** Signs in on `page` with Sign in, as a user without a password, with the code sent to `email`;
 * chooses "Not now" in the dialog "Set a password" it then offers, and waits for My
 * associations. */
export async function signInByCode(page: Page, email: string) {
  await page.goto('/')
  await datastarReady(page)
  const before = await emailCount(email)
  await continueWith(page, email)
  await expect(page.getByLabel('Code', { exact: true })).toBeVisible()
  await page.getByLabel('Code', { exact: true }).fill(await newCode(email, before))
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.locator('header').getByText('My associations')).toBeVisible()
  await datastarReady(page)
  await page.getByRole('dialog', { name: 'Set a password' }).getByText('Not now').click()
}

/** Creates Alice's account and signs her in on `page`; returns her email. */
export async function signedIn(page: Page, request: APIRequestContext) {
  const email = await createAccount(request)
  await signIn(page, email)
  return email
}

/** Runs a screen's action with `signals`, as its page does, and returns its response. */
async function run(api: APIRequestContext, path: string, signals: object) {
  const response = await api.post(path, { headers: DATASTAR, data: signals })
  expect(response.status()).toBe(200)
  return response.text()
}

/** Runs a screen's action with `signals`, and checks that it shows no generic error. */
async function act(api: APIRequestContext, path: string, signals: object) {
  const text = await run(api, path, signals)
  expect(text).not.toContain(GENERIC)
  return text
}

/** Creates an association on New association; returns its slug. */
export async function createAssociation(
  api: APIRequestContext,
  name = 'Jardin partagé',
  slug = uniqueSlug(),
) {
  expect(await act(api, '/association/new', { name, slug })).toContain(`/association/${slug}`)
  return slug
}

/** Another tab of the association's manager changes its identifier, as Association does, and the
 * `page` already open keeps showing the former one; returns the new identifier. */
export async function changeIdentifierElsewhere(page: Page, slug: string) {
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

/** Adds a member with "Add a member" on Association. */
export async function addMember(
  api: APIRequestContext,
  slug: string,
  displayName: string,
  email = uniqueEmail('Member'),
  role = 'volunteer',
) {
  // Association sends back its list, whose dialogs hold hidden copies of the generic error.
  expect(
    await run(api, `/association/${slug}/association/members`, { displayName, email, role }),
  ).toContain(' added.')
}

/** The user id of the member `displayName`, as the edit icon of their line on Association holds it. */
export async function userIdOf(api: APIRequestContext, slug: string, displayName: string) {
  const page = await (await api.get(`/association/${slug}/association`)).text()
  const match = new RegExp(`aria-label="Edit ${displayName}"[^>]*commandfor="edit-([\\w-]+)"`).exec(
    page,
  )
  if (!match) throw new Error(`no member ${displayName} on Association`)
  return match[1]
}

/** Adds a slot with "Add a slot" on Slots. */
export async function addSlot(
  api: APIRequestContext,
  slug: string,
  weekday: string,
  start: string,
  end: string,
) {
  await act(api, `/association/${slug}/slots/slots`, { weekday, start, end })
}

/** Adds a closure with "Add a closure" on Slots. */
export async function addClosure(
  api: APIRequestContext,
  slug: string,
  first: string,
  last: string,
  label = '',
) {
  await act(api, `/association/${slug}/slots/closures`, { first, last, label })
}

/** Saves the dialog "Planning period" on Slots. */
export async function setPeriod(api: APIRequestContext, slug: string, first: string, last: string) {
  await act(api, `/association/${slug}/slots/period`, { first, last })
}

/** Confirms "Clear the planning period?" on Slots. */
export async function clearPeriod(api: APIRequestContext, slug: string) {
  await act(api, `/association/${slug}/slots/period/clear`, {})
}

/** Adds an absence of the user's own with "Add an absence" on My availability. */
export async function addAbsence(
  api: APIRequestContext,
  slug: string,
  first: string,
  last: string,
) {
  await act(api, `/association/${slug}/availability/absences`, { first, last })
}

/** Saves the user's own "Note for the managers" on My availability. */
export async function saveNote(api: APIRequestContext, slug: string, text: string) {
  await act(api, `/association/${slug}/availability/note`, { text })
}

/** Clicks "Sign up" in the menu of the occurrence of `date` on the Schedule. */
export async function signUpFor(
  api: APIRequestContext,
  slug: string,
  date: string,
  start: string,
  end: string,
) {
  await act(api, `/association/${slug}/sign-up`, { date, start, end, from: date, to: date })
}

/** Clicks the display name of the member `userId` in the menu of the occurrence of `date` on the
 * Schedule. */
export async function propose(
  api: APIRequestContext,
  slug: string,
  userId: string,
  date: string,
  start: string,
  end: string,
) {
  await act(api, `/association/${slug}/propose`, {
    user_id: userId,
    date,
    start,
    end,
    from: date,
    to: date,
  })
}

/** Lets `page` copy, and read back what it copied: Chromium needs the permissions; WebKit reads
 * no clipboard, so `copied` gives the last text it copied, from the page's next load on. */
export async function allowClipboard(page: Page) {
  const browser = page.context().browser()?.browserType().name()
  if (browser === 'chromium') {
    await page.context().grantPermissions(['clipboard-read', 'clipboard-write'])
  }
  if (browser === 'webkit') {
    await page.addInitScript(() => {
      const clipboard = navigator.clipboard
      const writeText = clipboard.writeText.bind(clipboard)
      clipboard.writeText = async (text: string) => {
        await writeText(text)
        ;(window as unknown as { copiedText: string }).copiedText = text
      }
    })
  }
}

/** The text `page` copied last, once `allowClipboard` let it. */
export async function copied(page: Page): Promise<string> {
  if (page.context().browser()?.browserType().name() === 'webkit') {
    return page.evaluate(() => (window as unknown as { copiedText: string }).copiedText)
  }
  return page.evaluate(() => navigator.clipboard.readText())
}

/** The header by which the server of the end-to-end tests shifts its clock, in seconds, for the
 * requests of the browser that sends it. */
export const CLOCK_SHIFT = 'X-Test-Clock-Shift'

/** The seconds from now to noon today in Paris. */
export function secondsToNoonInParis() {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Paris',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(new Date())
  const part = (type: string) => Number(parts.find((p) => p.type === type)?.value)
  return 12 * 3600 - (part('hour') * 3600 + part('minute') * 60 + part('second'))
}
