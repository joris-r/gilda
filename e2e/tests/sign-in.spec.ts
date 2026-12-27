import { expect, test, type APIRequestContext, type Page } from '@playwright/test'
import {
  DATASTAR,
  PASSWORD,
  addMember,
  continueWith,
  createAccount,
  createAssociation,
  datastarReady,
  emailCount,
  newCode,
  uniqueEmail,
} from './helpers'

const TITLE = 'Sign in or create an account'
const GENERIC = 'Something went wrong. Try again.'
const SHARED = 'Shared computer (temporary sign-in)'

/** Whether the `session` cookie of `page`'s browser lasts only until the browser closes. */
async function sessionCookieEndsWithTheBrowser(page: Page) {
  const cookies = await page.context().cookies()
  const session = cookies.find((cookie) => cookie.name === 'session')
  expect(session).toBeDefined()
  return session?.expires === -1
}

async function openSignIn(page: Page, path = '/') {
  await page.goto(path)
  await datastarReady(page)
}

/** Continues on Sign in with the email of a user with a password, and types `password`. */
async function submitPassword(page: Page, email: string, password: string) {
  await continueWith(page, email)
  await page.getByLabel('Password', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Sign in' }).click()
}

/** Alice, with a password, manages an association where she added Chloé, who has never signed
 * in; returns Chloé's email. */
async function chloeAdded(request: APIRequestContext) {
  await createAccount(request, 'Alice')
  const slug = await createAssociation(request)
  const chloe = uniqueEmail('Chloe')
  await addMember(request, slug, 'Chloé', chloe)
  return chloe
}

/** On the code step for `email`, types the code that `before` emails were sent before, and signs
 * in; waits for the page it leads to. */
async function typeTheCode(page: Page, email: string, before: number) {
  await expect(page.getByLabel('Code', { exact: true })).toBeVisible()
  await page.getByLabel('Code', { exact: true }).fill(await newCode(email, before))
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.locator('header').getByText('My associations')).toBeVisible()
  await datastarReady(page)
}

test.describe('Sign in', () => {
  // /core/ui/page-sign-in/email-step
  test("the URL's email parameter fills Email", async ({ page }) => {
    const email = uniqueEmail('Chloe')

    await openSignIn(page, `/association/jardin?email=${encodeURIComponent(email)}`)

    await expect(page.getByRole('heading', { name: TITLE })).toBeVisible()
    await expect(page.getByLabel('Email', { exact: true })).toHaveValue(email)
  })

  // /core/ui/page-sign-in/password-submit/wrong
  // /common/ui/general/kept
  // /core/operations/sign-in/wrong
  test('a wrong password shows the message, on the same page', async ({ page, request }) => {
    const email = await createAccount(request, 'Alice')
    await openSignIn(page)

    await submitPassword(page, email, 'not the password')

    await expect(page.getByText('Wrong password.')).toBeVisible()
    await expect(page.getByLabel('Password', { exact: true })).toHaveValue('not the password')
  })

  // /core/ui/page-sign-in/password-submit/signed-in
  // /core/ui/component-header/sign-out-click
  test('success leads to My associations, and Sign out to Sign in', async ({ page, request }) => {
    const email = await createAccount(request, 'Alice')
    await openSignIn(page)

    await submitPassword(page, email, PASSWORD)

    await expect(page.getByText('My associations')).toBeVisible()
    await expect(page.getByText('Alice')).toBeVisible()
    await datastarReady(page)

    await page.locator('header').getByRole('button', { name: 'Alice' }).click()
    await page.getByRole('button', { name: 'Sign out' }).click()

    await expect(page.getByRole('heading', { name: TITLE })).toBeVisible()
  })

  // /core/ui/page-sign-in/password-submit/wrong
  // /core/ui/page-sign-in/password-submit/signed-in
  test('a wrong try, then the right password, signs in', async ({ page, request }) => {
    const email = await createAccount(request, 'Alice')
    await openSignIn(page)

    await submitPassword(page, email, 'not the password')
    await expect(page.getByText('Wrong password.')).toBeVisible()
    await page.getByLabel('Password', { exact: true }).fill(PASSWORD)
    await page.getByRole('button', { name: 'Sign in' }).click()

    await expect(page.getByText('My associations')).toBeVisible()
  })

  // /core/ui/page-sign-in/email-step
  test('"Shared computer (temporary sign-in)" starts unchecked', async ({ page }) => {
    await openSignIn(page)

    await expect(page.getByRole('heading', { name: TITLE })).toBeVisible()
    await expect(page.getByLabel(SHARED, { exact: true })).not.toBeChecked()
  })

  // /core/ui/page-sign-in/password-step
  // /core/ui/page-sign-in/change-click
  test('"Change" leads back to the email step, the email and the box kept', async ({
    page,
    request,
  }) => {
    const email = await createAccount(request, 'Alice')
    await openSignIn(page)
    await page.getByLabel(SHARED, { exact: true }).check()
    await continueWith(page, email)
    await expect(page.getByLabel('Password', { exact: true })).toBeVisible()

    await page.getByText('Change', { exact: true }).click()

    await expect(page.getByLabel('Email', { exact: true })).toHaveValue(email)
    await expect(page.getByLabel(SHARED, { exact: true })).toBeChecked()
    await expect(page.getByRole('button', { name: 'Continue' })).toBeVisible()
    await expect(page.getByLabel('Password', { exact: true })).toBeHidden()
  })

  // /core/ui/page-sign-in/code-step
  // /core/ui/page-sign-in/password-step
  // /core/ui/page-sign-in/change-click
  test('"Change" on the code step leads back to the email step, the email and the box kept', async ({
    page,
    request,
  }) => {
    const chloe = await chloeAdded(request)
    await openSignIn(page)
    await page.getByLabel(SHARED, { exact: true }).check()
    await continueWith(page, chloe)
    await expect(page.getByLabel('Code', { exact: true })).toBeVisible()

    await page.getByText('Change', { exact: true }).click()

    await expect(page.getByLabel('Email', { exact: true })).toHaveValue(chloe)
    await expect(page.getByLabel(SHARED, { exact: true })).toBeChecked()
    await expect(page.getByRole('button', { name: 'Continue' })).toBeVisible()
    await expect(page.getByLabel('Code', { exact: true })).toBeHidden()
  })

  // /core/ui/page-sign-in/email-change
  test('a change of Email hides the offer of an account, and shows Continue again', async ({
    page,
  }) => {
    const email = page.getByLabel('Email', { exact: true })
    const continueButton = page.getByRole('button', { name: 'Continue' })
    const first = uniqueEmail('Bruno')
    await openSignIn(page)
    await continueWith(page, first)
    await expect(page.getByText(`No account uses ${first} yet.`)).toBeVisible()
    await expect(continueButton).toBeHidden()

    await email.fill(uniqueEmail('Chloe'))

    await expect(continueButton).toBeVisible()
    await expect(page.getByText(/^No account uses/).filter({ visible: true })).toHaveCount(0)
  })

  // /core/ui/page-sign-in/email-change
  test('a change of Email hides the error', async ({ page }) => {
    const email = page.getByLabel('Email', { exact: true })
    const error = page.getByText(GENERIC).filter({ visible: true })
    await openSignIn(page)
    await page.route('**/sign-in/email', (route) => route.abort())
    await continueWith(page, uniqueEmail('Bruno'))
    await expect(error).toHaveCount(1)

    await email.fill(uniqueEmail('David'))

    await expect(error).toHaveCount(0)
    await expect(page.getByRole('button', { name: 'Continue' })).toBeVisible()
  })

  // /core/ui/page-sign-in/password-submit/signed-in
  test('signing in shows the page of its URL', async ({ page, request }) => {
    const email = await createAccount(request, 'Alice')
    const slug = await createAssociation(request)
    await openSignIn(page, `/association/${slug}/association`)
    await expect(page.getByRole('heading', { name: TITLE })).toBeVisible()

    await submitPassword(page, email, PASSWORD)

    await expect(page.getByRole('button', { name: 'Add a member' })).toBeVisible()
    await expect(page).toHaveURL(new RegExp(`/association/${slug}/association$`))
  })

  // /core/ui/page-sign-in/code-submit/existing
  test('signing in by code shows the page of its URL', async ({ page, request }) => {
    const chloe = await chloeAdded(request)
    await openSignIn(page, '/association/new')

    const before = await emailCount(chloe)
    await continueWith(page, chloe)
    await typeTheCode(page, chloe, before)

    await expect(page).toHaveURL(/\/association\/new$/)
    await expect(page.getByRole('button', { name: 'Create association' })).toBeVisible()
  })
})

test.describe('Shared computer', () => {
  // /core/ui/page-sign-in/password-submit
  // /core/operations/sign-in/signed-in
  test('a password sign-in sends the box: checked, a shared session', async ({ page, request }) => {
    const email = await createAccount(request, 'Alice')
    await openSignIn(page)

    await page.getByLabel(SHARED, { exact: true }).check()
    await submitPassword(page, email, PASSWORD)

    await expect(page.locator('header').getByText('My associations')).toBeVisible()
    expect(await sessionCookieEndsWithTheBrowser(page)).toBe(true)
  })

  // /core/ui/page-sign-in/password-submit
  // /core/operations/sign-in/signed-in
  test('a password sign-in sends the box: unchecked, a session not shared', async ({
    page,
    request,
  }) => {
    const email = await createAccount(request, 'Alice')
    await openSignIn(page)

    await submitPassword(page, email, PASSWORD)

    await expect(page.locator('header').getByText('My associations')).toBeVisible()
    expect(await sessionCookieEndsWithTheBrowser(page)).toBe(false)
  })

  // /core/ui/page-sign-in/code-submit
  // /core/operations/sign-in-by-code/existing
  test('a sign-in by code sends the box: checked, a shared session', async ({ page, request }) => {
    const chloe = await chloeAdded(request)
    await openSignIn(page)
    const before = await emailCount(chloe)

    await page.getByLabel(SHARED, { exact: true }).check()
    await continueWith(page, chloe)
    await typeTheCode(page, chloe, before)

    expect(await sessionCookieEndsWithTheBrowser(page)).toBe(true)
  })

  // /core/ui/page-sign-in/code-submit
  // /core/operations/sign-in-by-code/existing
  test('a sign-in by code sends the box: unchecked, a session not shared', async ({
    page,
    request,
  }) => {
    const chloe = await chloeAdded(request)
    await openSignIn(page)
    const before = await emailCount(chloe)

    await continueWith(page, chloe)
    await typeTheCode(page, chloe, before)

    expect(await sessionCookieEndsWithTheBrowser(page)).toBe(false)
  })
})

test.describe('Sign in by code', () => {
  // /core/ui/page-sign-in/send-code
  // /core/ui/page-sign-in/send-code/sent
  // /core/ui/page-sign-in/resent
  test('"Send a new code" sends one, and says so', async ({ page, request }) => {
    const chloe = await chloeAdded(request)
    await openSignIn(page)
    const before = await emailCount(chloe)
    await continueWith(page, chloe)
    await expect(page.getByText(`We are sending a 6-digit code to ${chloe}.`)).toBeVisible()
    await expect.poll(() => emailCount(chloe)).toBe(before + 1)
    await expect(page.getByText('We are sending you a new code.')).toBeHidden()

    await page.getByText('Send a new code', { exact: true }).click()

    await expect(page.getByText('We are sending you a new code.')).toBeVisible()
    await expect.poll(() => emailCount(chloe)).toBe(before + 2)
  })

  // /core/ui/page-sign-in/email-submit/open
  // /core/ui/page-sign-in/send-code
  // /core/ui/page-sign-in/code-submit
  // /core/ui/component-header/offer
  // /core/operations/sign-in-by-code/created
  // /core/ui/dialog-password/cancel
  test('a new account is offered a password, "Not now" closing the dialog', async ({ page }) => {
    const email = uniqueEmail('Bruno')
    await openSignIn(page)
    await continueWith(page, email)
    await expect(page.getByText(`No account uses ${email} yet.`)).toBeVisible()

    await page.getByRole('button', { name: 'Send me a code' }).click()
    await page.getByLabel('Display name', { exact: true }).fill('Bruno')
    await typeTheCode(page, email, 0)

    const dialog = page.getByRole('dialog', { name: 'Set a password' })
    await expect(dialog).toBeVisible()
    await expect(dialog.getByRole('button', { name: 'Cancel' })).toHaveCount(0)
    await dialog.getByRole('button', { name: 'Not now' }).click()
    await expect(dialog).toBeHidden()
    await expect(page.locator('header').getByRole('button', { name: 'Bruno' })).toBeVisible()
  })

  // /core/ui/component-header/offer
  // /core/operations/sign-in-by-code/existing
  test('a later sign-in by code, still without a password, offers nothing', async ({
    page,
    request,
  }) => {
    const chloe = await chloeAdded(request)
    await openSignIn(page)
    let before = await emailCount(chloe)
    await continueWith(page, chloe)
    await typeTheCode(page, chloe, before)
    await page.getByRole('dialog', { name: 'Set a password' }).getByText('Not now').click()
    await page.locator('header').getByRole('button', { name: 'Chloé' }).click()
    await page.getByRole('button', { name: 'Sign out' }).click()
    await expect(page.getByRole('heading', { name: TITLE })).toBeVisible()
    await datastarReady(page)

    before = await emailCount(chloe)
    await continueWith(page, chloe)
    await typeTheCode(page, chloe, before)

    await expect(page.locator('header').getByRole('button', { name: 'Chloé' })).toBeVisible()
    // Nothing shows that the dialog will not open: give it the time to.
    await page.waitForTimeout(500)
    await expect(page.getByRole('dialog', { name: 'Set a password' })).toBeHidden()
  })

  // /core/ui/component-header/offer
  // /core/operations/sign-in-by-code/existing
  // /core/ui/page-sign-in/send-code
  test('a user with a password, signing in by code, is offered to change it', async ({
    page,
    request,
  }) => {
    const email = await createAccount(request, 'Alice')
    await openSignIn(page)
    await continueWith(page, email)
    const before = await emailCount(email)

    await page.getByText('Forgot your password? Get a code by email.', { exact: true }).click()
    await typeTheCode(page, email, before)

    const dialog = page.getByRole('dialog', { name: 'Change my password' })
    await expect(dialog).toBeVisible()
    await dialog.getByRole('button', { name: 'Not now' }).click()
    await expect(dialog).toBeHidden()
  })

  // /core/ui/page-sign-in/code-submit/no-name
  test('an account deleted meanwhile: Display name shows, with its message, and creates one', async ({
    page,
    request,
  }) => {
    const email = await createAccount(request, 'Alice')
    await openSignIn(page)
    await continueWith(page, email)
    const before = await emailCount(email)
    await page.getByText('Forgot your password? Get a code by email.', { exact: true }).click()
    await expect(page.getByLabel('Code', { exact: true })).toBeVisible()
    await expect(page.getByLabel('Display name', { exact: true })).toBeHidden()
    await expect.poll(() => emailCount(email)).toBe(before + 1)
    await request.post('/delete-account', { headers: DATASTAR, data: {} })
    await request.post('/sign-in/send-code', { headers: DATASTAR, data: { email } })
    await page.getByLabel('Code', { exact: true }).fill(await newCode(email, before + 1))

    await page.getByRole('button', { name: 'Sign in' }).click()

    await expect(page.getByText('Give your display name.').filter({ visible: true })).toBeVisible()
    await expect(page.getByLabel('Display name', { exact: true })).toBeVisible()
    await page.getByLabel('Display name', { exact: true }).fill('Alicia')
    await page.getByRole('button', { name: 'Sign in' }).click()
    await expect(page.locator('header').getByRole('button', { name: 'Alicia' })).toBeVisible()
  })
})

test.describe('Language', () => {
  // /core/ui/component-header/language-change
  test('the language selector switches the language, and the choice is kept', async ({ page }) => {
    await openSignIn(page)

    await page.getByLabel('Language').selectOption({ label: 'Français' })

    await expect(page.getByRole('heading', { name: /^Se connecter/ })).toBeVisible()
    await page.reload()
    await datastarReady(page)
    await expect(page.getByRole('heading', { name: /^Se connecter/ })).toBeVisible()
    await expect(page.getByLabel('Langue')).toHaveValue('fr')

    await page.getByLabel('Langue').selectOption({ label: 'English' })

    await expect(page.getByRole('heading', { name: TITLE })).toBeVisible()
  })

  test.describe('in a browser that prefers French', () => {
    test.use({ locale: 'fr-FR' })

    // /common/ui/general/language
    test('opens in French', async ({ page }) => {
      await openSignIn(page)

      await expect(page.getByRole('heading', { name: /^Se connecter/ })).toBeVisible()
    })

    // /core/ui/component-header/language-change
    test('the choice wins over the browser', async ({ page }) => {
      await openSignIn(page)

      await page.getByLabel('Langue').selectOption({ label: 'English' })
      await expect(page.getByRole('heading', { name: TITLE })).toBeVisible()

      await page.reload()

      await datastarReady(page)
      await expect(page.getByRole('heading', { name: TITLE })).toBeVisible()
    })
  })
})
