import { expect, test, type APIRequestContext, type Locator, type Page } from '@playwright/test'
import {
  PASSWORD,
  actionsEnded,
  addClosure,
  addSlot,
  continueWith,
  createAccount,
  createAssociation,
  datastarReady,
  signUpFor,
  signedIn,
  uniqueEmail,
  watchActions,
} from './helpers'

type Failure = 'network' | 'server'
const FAILURES: Failure[] = ['network', 'server']

/** Makes every send of an action to a path matching `path` fail, on the network or on the
 * server, and counts them. Loading the page itself (GET) goes through. */
async function failEverySend(page: Page, path: RegExp, failure: Failure) {
  await watchActions(page)
  const sends = { count: 0 }
  await page.route(
    (url) => path.test(url.pathname),
    (route) => {
      if (route.request().method() !== 'POST') return route.continue()
      sends.count += 1
      return failure === 'network' ? route.abort() : route.fulfill({ status: 500, body: '' })
    },
  )
  return sends
}

/** Waits for `expected` sends and for the actions to end, then checks that no other followed. */
async function expectSends(page: Page, sends: { count: number }, expected = 1) {
  await expect.poll(() => sends.count).toBeGreaterThanOrEqual(expected)
  await actionsEnded(page)
  expect(sends.count).toBe(expected)
}

/** Opens Sign in on `page` and reaches the password step of a user with a password, `password`
 * typed. */
async function passwordStep(page: Page, request: APIRequestContext, password = PASSWORD) {
  const email = await createAccount(request)
  await page.goto('/')
  await datastarReady(page)
  await continueWith(page, email)
  await page.getByLabel('Password', { exact: true }).fill(password)
}

/** Opens Sign in on `page` and reaches the code step of an email without an account. */
async function codeStep(page: Page) {
  const email = uniqueEmail('Bruno')
  await page.goto('/')
  await datastarReady(page)
  await continueWith(page, email)
  await page.getByRole('button', { name: 'Send me a code' }).click()
  await expect(page.getByLabel('Code', { exact: true })).toBeVisible()
  await page.getByLabel('Display name', { exact: true }).fill('Bruno')
  await page.getByLabel('Code', { exact: true }).fill('000000')
}

/** Alice signs in on `page` and creates an association with a Thursday slot; returns its slug. */
async function associationWithSlot(page: Page, request: APIRequestContext) {
  await signedIn(page, request)
  const slug = await createAssociation(page.request)
  await addSlot(page.request, slug, 'thursday', '10:00', '13:00')
  return slug
}

/** Each trigger: how to reach it, the path its action posts to, and how to fire it. */
type Trigger = {
  name: string
  open: (page: Page, request: APIRequestContext) => Promise<RegExp>
  fire: (page: Page) => Promise<unknown>
}

const TRIGGERS: Trigger[] = [
  {
    name: 'Sign in, on the password step',
    open: async (page, request) => {
      await passwordStep(page, request)
      return /^\/sign-in$/
    },
    fire: (page) => page.getByRole('button', { name: 'Sign in' }).click(),
  },
  {
    name: 'Continue',
    open: async (page) => {
      await page.goto('/')
      await datastarReady(page)
      await page.getByLabel('Email', { exact: true }).fill(uniqueEmail('Nobody'))
      return /^\/sign-in\/email$/
    },
    fire: (page) => page.getByRole('button', { name: 'Continue' }).click(),
  },
  {
    name: 'Send me a code',
    open: async (page) => {
      const email = uniqueEmail('Nobody')
      await page.goto('/')
      await datastarReady(page)
      await continueWith(page, email)
      await expect(page.getByText(`No account uses ${email} yet.`)).toBeVisible()
      return /^\/sign-in\/send-code$/
    },
    fire: (page) => page.getByRole('button', { name: 'Send me a code' }).click(),
  },
  {
    name: 'Sign in, on the code step',
    open: async (page) => {
      await codeStep(page)
      return /^\/sign-in\/code$/
    },
    fire: (page) => page.getByRole('button', { name: 'Sign in' }).click(),
  },
  {
    name: 'Sign out',
    open: async (page, request) => {
      await signedIn(page, request)
      return /^\/sign-out$/
    },
    fire: async (page) => {
      await page.locator('header').getByRole('button', { name: 'Alice' }).click()
      await page.getByRole('button', { name: 'Sign out' }).click()
    },
  },
  {
    name: 'the language selector',
    open: async (page) => {
      await page.goto('/')
      await datastarReady(page)
      return /^\/language$/
    },
    fire: (page) => page.getByLabel('Language').selectOption({ label: 'Français' }),
  },
  {
    name: 'My preferences: a selector',
    open: async (page, request) => {
      const slug = await associationWithSlot(page, request)
      await page.goto(`/association/${slug}/availability`)
      await datastarReady(page)
      return new RegExp(`^/association/${slug}/availability/preferences/`)
    },
    fire: (page) =>
      page
        .locator('main')
        .getByRole('listitem')
        .filter({ hasText: 'Thursday' })
        .getByRole('combobox')
        .selectOption({ label: 'Preferred' }),
  },
  // The triggers below already send their operation once; one of each kind stands for the others.
  {
    name: "Members' preferences: a selector",
    open: async (page, request) => {
      const slug = await associationWithSlot(page, request)
      await page.goto(`/association/${slug}/slots`)
      await datastarReady(page)
      return new RegExp(`^/association/${slug}/slots/preferences/`)
    },
    fire: (page) =>
      page
        .locator('main section')
        .filter({ has: page.getByRole('heading', { name: "Members' preferences" }) })
        .getByRole('row')
        .filter({ hasText: 'Alice' })
        .getByRole('combobox')
        .first()
        .selectOption({ label: 'Preferred' }),
  },
  {
    name: 'Add an absence, in its dialog',
    open: async (page, request) => {
      await signedIn(page, request)
      const slug = await createAssociation(page.request)
      await page.goto(`/association/${slug}/availability`)
      await datastarReady(page)
      await page.getByRole('button', { name: 'Add an absence' }).click()
      const dialog = page.getByRole('dialog', { name: 'Add an absence' })
      await dialog.getByLabel('From', { exact: true }).fill('2099-03-02')
      await dialog.getByLabel('To', { exact: true }).fill('2099-03-06')
      return new RegExp(`^/association/${slug}/availability/absences$`)
    },
    fire: (page) =>
      page
        .getByRole('dialog', { name: 'Add an absence' })
        .getByRole('button', { name: 'Add absence' })
        .click(),
  },
  {
    name: 'Delete my account, in its confirmation',
    open: async (page, request) => {
      await signedIn(page, request)
      await page.locator('header').getByRole('button', { name: 'Alice' }).click()
      await page.getByRole('button', { name: 'Delete my account' }).click()
      return /^\/delete-account$/
    },
    fire: (page) =>
      page.getByRole('dialog').getByRole('button', { name: 'Delete my account' }).click(),
  },
]

test.describe('Errors: a trigger sends its operation once', () => {
  for (const trigger of TRIGGERS) {
    for (const failure of FAILURES) {
      // /common/ui/general/once
      test(`${trigger.name}, after a failure on the ${failure}`, async ({ page, request }) => {
        const path = await trigger.open(page, request)
        const sends = await failEverySend(page, path, failure)

        await trigger.fire(page)

        await expectSends(page, sends)
      })
    }
  }

  // /common/ui/general/once
  test('Sign in, after a refusal', async ({ page, request }) => {
    let sends = 0
    page.on('request', (sent) => {
      if (sent.method() === 'POST' && new URL(sent.url()).pathname === '/sign-in') sends += 1
    })
    await passwordStep(page, request, 'not the password')
    await watchActions(page)

    await page.getByRole('button', { name: 'Sign in' }).click()

    await expect(page.getByText('Wrong password.')).toBeVisible()
    await actionsEnded(page)
    expect(sends).toBe(1)
  })

  // /common/ui/general/once
  test('Send me a code, after a failure on the network, opened before Continue ended', async ({
    page,
  }) => {
    const email = uniqueEmail('Nobody')
    await page.goto('/')
    await datastarReady(page)
    await page.evaluate(() => {
      const w = window as unknown as { continueEnded?: Promise<void>; continueDone?: boolean }
      w.continueDone = false
      // The first action started from here on is Continue's.
      let continueEl: Element | undefined
      w.continueEnded = new Promise((resolve) => {
        document.addEventListener('datastar-fetch', (event) => {
          const { type, el } = (event as CustomEvent<{ type: string; el: Element }>).detail
          if (type === 'started' && !continueEl) continueEl = el
          if (type === 'finished' && el === continueEl) {
            w.continueDone = true
            resolve()
          }
        })
      })
    })
    await page.setExtraHTTPHeaders({ 'X-Test-Hold-End': '0.5' })
    await continueWith(page, email)
    await expect(page.getByText(`No account uses ${email} yet.`)).toBeVisible()
    await page.setExtraHTTPHeaders({})
    const sends = await failEverySend(page, /^\/sign-in\/send-code$/, 'network')
    expect(
      await page.evaluate(() => (window as unknown as { continueDone: boolean }).continueDone),
    ).toBe(false)

    await page.getByRole('button', { name: 'Send me a code' }).click()
    await expect.poll(() => sends.count).toBe(1)
    await page.evaluate(() => (window as unknown as { continueEnded: Promise<void> }).continueEnded)

    await expectSends(page, sends)
  })

  // /common/ui/general/once
  test('Sign in, triggered again after a failure, sends again', async ({ page, request }) => {
    await passwordStep(page, request)
    const sends = await failEverySend(page, /^\/sign-in$/, 'network')
    await page.getByRole('button', { name: 'Sign in' }).click()
    await expectSends(page, sends)

    await page.getByRole('button', { name: 'Sign in' }).click()

    await expectSends(page, sends, 2)
  })
})

/** Holds each send of an action to a path matching `path` until `release`, which has the server
 * answer those held and every later one; `fail`, instead, answers with a failure of the server. */
async function holdSends(page: Page, path: RegExp) {
  const sends = { count: 0 }
  let end: (fails: boolean) => void = () => {}
  const ended = new Promise<boolean>((resolve) => (end = resolve))
  await page.route(
    (url) => path.test(url.pathname),
    async (route) => {
      if (route.request().method() !== 'POST') return route.continue()
      sends.count += 1
      if (await ended) return route.fulfill({ status: 500, body: '' })
      return route.continue()
    },
  )
  return { sends, release: () => end(false), fail: () => end(true) }
}

/** A Thursday in the coming days, or `weeksLater` weeks after it, as the actions take it. */
function nextThursday(weeksLater = 0) {
  const day = new Date()
  day.setHours(12, 0, 0, 0)
  day.setDate(day.getDate() + 10 + 7 * weeksLater - ((day.getDay() + 6) % 7))
  const month = String(day.getMonth() + 1).padStart(2, '0')
  return `${day.getFullYear()}-${month}-${String(day.getDate()).padStart(2, '0')}`
}

/** Each button whose click, or submit, sends a run: how to reach it, as its trigger above. */
const BUTTONS: (Pick<Trigger, 'name' | 'open'> & { button: (page: Page) => Locator })[] = [
  ...(
    [
      ['Sign in, on the password step', (page) => page.getByRole('button', { name: 'Sign in' })],
      ['Continue', (page) => page.getByRole('button', { name: 'Continue' })],
      ['Send me a code', (page) => page.getByRole('button', { name: 'Send me a code' })],
      ['Sign in, on the code step', (page) => page.getByRole('button', { name: 'Sign in' })],
      [
        'Add an absence, in its dialog',
        (page) =>
          page
            .getByRole('dialog', { name: 'Add an absence' })
            .getByRole('button', { name: 'Add absence' }),
      ],
      [
        'Delete my account, in its confirmation',
        (page) => page.getByRole('dialog').getByRole('button', { name: 'Delete my account' }),
      ],
    ] as [string, (page: Page) => Locator][]
  ).map(([name, button]) => {
    const trigger = TRIGGERS.find((found) => found.name === name)
    if (!trigger) throw new Error(`no trigger ${name}`)
    return { name, open: trigger.open, button }
  }),
  {
    name: 'OK, on My associations',
    open: async (page, request) => {
      const slug = await associationWithSlot(page, request)
      await signUpFor(page.request, slug, nextThursday(), '10:00', '13:00')
      await addClosure(page.request, slug, nextThursday(), nextThursday())
      await page.goto('/')
      await datastarReady(page)
      return new RegExp(`^/association/${slug}/summary/`)
    },
    button: (page) => page.locator('main').getByRole('button', { name: 'OK', exact: true }),
  },
]

test.describe('A button waits for the answer', () => {
  for (const { name, open, button } of BUTTONS) {
    // /common/ui/general/waiting
    test(`${name} is disabled until the answer, a failure`, async ({ page, request }) => {
      const path = await open(page, request)
      const { sends, fail } = await holdSends(page, path)
      await expect(button(page)).toBeEnabled()

      await button(page).click()

      await expect.poll(() => sends.count).toBe(1)
      await expect(button(page)).toBeDisabled()
      fail()
      await expect(button(page)).toBeEnabled()
      expect(sends.count).toBe(1)
    })
  }

  // /common/ui/general/waiting
  test('Sign in is disabled until a refusal, its form submitted by Enter', async ({
    page,
    request,
  }) => {
    await passwordStep(page, request, 'not the password')
    const { sends, release } = await holdSends(page, /^\/sign-in$/)
    const signIn = page.getByRole('button', { name: 'Sign in' })

    await page.getByLabel('Password', { exact: true }).press('Enter')

    await expect.poll(() => sends.count).toBe(1)
    await expect(signIn).toBeDisabled()
    release()
    await expect(page.getByText('Wrong password.')).toBeVisible()
    await expect(signIn).toBeEnabled()
  })

  // /common/ui/general/waiting
  test('Send me a code, clicked twice before the answer, sends once', async ({ page }) => {
    const email = uniqueEmail('Nobody')
    await page.goto('/')
    await datastarReady(page)
    await continueWith(page, email)
    await expect(page.getByText(`No account uses ${email} yet.`)).toBeVisible()
    const { sends, release } = await holdSends(page, /^\/sign-in\/send-code$/)

    await page.getByRole('button', { name: 'Send me a code' }).dblclick()

    await expect.poll(() => sends.count).toBeGreaterThanOrEqual(1)
    release()
    await expect(page.getByLabel('Code', { exact: true })).toBeVisible()
    expect(sends.count).toBe(1)
  })
})

test.describe('A button waits for its own answer only', () => {
  // /common/ui/general/waiting
  // /home/ui/page-my-associations/acknowledge-click/cancel
  test('an OK stays disabled when the answer to another OK loads the list again', async ({
    page,
    request,
  }) => {
    const slug = await associationWithSlot(page, request)
    for (const day of [nextThursday(), nextThursday(1)]) {
      await signUpFor(page.request, slug, day, '10:00', '13:00')
      await addClosure(page.request, slug, day, day)
    }
    await page.goto('/')
    await datastarReady(page)
    const ok = page.locator('main').getByRole('button', { name: 'OK', exact: true })
    await expect(ok).toHaveCount(2)
    let sent = 0
    let release: () => void = () => {}
    const released = new Promise<void>((resolve) => (release = resolve))
    await page.route('**/summary/**', async (route) => {
      sent += 1
      // Only the first send is held.
      if (sent === 1) await released
      return route.continue()
    })

    await ok.last().click()
    await expect.poll(() => sent).toBe(1)
    await ok.first().click()

    await expect(ok).toHaveCount(1)
    await expect(ok).toBeDisabled()
    release()
    await expect(ok).toHaveCount(0)
    await expect(page.getByText('Something went wrong.').filter({ visible: true })).toHaveCount(0)
    expect(sent).toBe(2)
  })

  // /common/ui/general/waiting
  test('Sign in of the code step is enabled while that of the password step waits', async ({
    page,
    request,
  }) => {
    await passwordStep(page, request, 'not the password')
    const { sends, release } = await holdSends(page, /^\/sign-in$/)
    const signIn = page.getByRole('button', { name: 'Sign in' })
    await signIn.click()
    await expect.poll(() => sends.count).toBe(1)
    await expect(signIn).toBeDisabled()

    await page.getByRole('button', { name: 'Forgot your password?' }).click()

    await expect(page.getByLabel('Code', { exact: true })).toBeVisible()
    await expect(signIn).toBeEnabled()
    release()
  })
})

test.describe('The message of a failed try leaves a dialog at the next try', () => {
  /** Opens "Change my password", its fields filled, the current password wrong. */
  async function wrongCurrentPassword(page: Page, request: APIRequestContext) {
    await signedIn(page, request)
    await page.locator('header').getByRole('button', { name: 'Alice' }).click()
    await page.getByRole('button', { name: 'Change my password' }).click()
    const dialog = page.getByRole('dialog', { name: 'Change my password' })
    await dialog.getByLabel('Current password', { exact: true }).fill('not the password')
    await dialog.getByLabel('New password', { exact: true }).fill('battery staple')
    return dialog
  }

  // /common/ui/general/fresh
  test('the message of a refusal', async ({ page, request }) => {
    const dialog = await wrongCurrentPassword(page, request)
    const save = dialog.getByRole('button', { name: 'Save' })
    const message = dialog.getByText('Wrong password.').filter({ visible: true })
    await save.click()
    await expect(message).toBeVisible()
    const { sends, release } = await holdSends(page, /^\/set-password$/)

    await save.click()

    await expect.poll(() => sends.count).toBe(1)
    await expect(message).toHaveCount(0)
    release()
    await expect(message).toBeVisible()
  })

  // /common/ui/general/fresh
  test('the message of an answer that did not come', async ({ page, request }) => {
    const dialog = await wrongCurrentPassword(page, request)
    const save = dialog.getByRole('button', { name: 'Save' })
    const message = dialog.getByText('Something went wrong. Try again.').filter({ visible: true })
    await page.route('**/set-password', (route) => route.abort())
    await save.click()
    await expect(message).toBeVisible()
    await page.unroute('**/set-password')
    const { sends, release } = await holdSends(page, /^\/set-password$/)

    await save.click()

    await expect.poll(() => sends.count).toBe(1)
    await expect(message).toHaveCount(0)
    release()
    await expect(dialog.getByText('Wrong password.').filter({ visible: true })).toBeVisible()
  })
})
