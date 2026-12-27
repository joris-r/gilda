import { expect, test, type APIRequestContext, type Locator, type Page } from '@playwright/test'
import {
  addAbsence,
  addClosure,
  addMember,
  addSlot,
  continueWith,
  createAccount,
  createAssociation,
  datastarReady,
  emailCount,
  nameInMenu,
  newCode,
  saveNote,
  setPeriod,
  signIn,
  signInByCode,
  signUpFor,
  signedIn,
  uniqueEmail,
} from './helpers'

const NAME = 'Jardin partagé'
const SENT_AGAIN = 'We are sending you a new code.'

const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** The date `days` days from today, as the actions take it. */
function inDays(days: number) {
  const day = new Date()
  day.setHours(12, 0, 0, 0)
  day.setDate(day.getDate() + days)
  const month = String(day.getMonth() + 1).padStart(2, '0')
  return `${day.getFullYear()}-${month}-${String(day.getDate()).padStart(2, '0')}`
}

/** Next week's Thursday: its date, and the name of its day on the Schedule. */
function nextThursday() {
  const today = new Date()
  const days = 10 - ((today.getDay() + 6) % 7)
  const day = new Date()
  day.setHours(12, 0, 0, 0)
  day.setDate(day.getDate() + days)
  return {
    iso: inDays(days),
    label: `${WEEKDAYS[day.getDay()]} ${day.getDate()} ${MONTHS[day.getMonth()]}`,
  }
}

async function open(page: Page, path: string) {
  await page.goto(path)
  await datastarReady(page)
}

/** Clicks `opener`, and returns the dialog named `name` it opens. */
async function opens(page: Page, opener: Locator, name: string) {
  await opener.click()
  const dialog = page.getByRole('dialog', { name, exact: true })
  await expect(dialog).toBeVisible()
  return dialog
}

function button(scope: Page | Locator, name: string) {
  return scope.getByRole('button', { name, exact: true })
}

/** The button named `name`, or the one "+" then `name` names, which creates. */
function opener(page: Page, name: string) {
  return button(page, name).or(button(page, `+ ${name}`))
}

function field(scope: Page | Locator, label: string) {
  return scope.getByLabel(label, { exact: true })
}

/** The field of `dialog` whose name starts with `label`: its options or its prefix follow. */
function fieldStarting(dialog: Locator, label: string) {
  return dialog.getByLabel(new RegExp(`^\\s*${label}`))
}

/** Closes `dialog` with the button `name`. */
async function close(dialog: Locator, name = 'Cancel') {
  await button(dialog, name).click()
  await expect(dialog).toBeHidden()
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

test.describe('Focus: the email and password steps of Sign in', () => {
  // /core/ui/page-sign-in/show
  for (const [how, path] of [
    ['without an email', '/'],
    ['with the email of its URL', '/?email=chloe%40example.org'],
  ]) {
    test(`the page opens on Email, ${how}`, async ({ page }) => {
      await open(page, path)

      await expect(field(page, 'Email')).toBeFocused()
    })
  }

  // /core/ui/page-sign-in/email-submit/password
  // /core/ui/page-sign-in/change-click
  test('Password, then Email after "Change", and Password again', async ({ page, request }) => {
    const email = await createAccount(request, 'Alice')
    await open(page, '/')

    await continueWith(page, email)
    await expect(field(page, 'Password')).toBeFocused()

    await page.getByText('Change', { exact: true }).click()
    await expect(field(page, 'Email')).toBeFocused()

    await button(page, 'Continue').click()
    await expect(field(page, 'Password')).toBeFocused()
  })
})

test.describe('Focus: the code step of Sign in', () => {
  // /core/ui/page-sign-in/send-code/sent
  // /core/ui/page-sign-in/change-click
  test('without a Display name: Code, also after a new one; Email after "Change"', async ({
    page,
    request,
  }) => {
    const chloe = await chloeAdded(request)
    await open(page, '/')

    await continueWith(page, chloe)
    await expect(field(page, 'Code')).toBeFocused()

    await button(page, 'Send a new code').click()
    await expect(page.getByText(SENT_AGAIN)).toBeVisible()
    await expect(field(page, 'Code')).toBeFocused()

    await page.getByText('Change', { exact: true }).click()
    await expect(field(page, 'Email')).toBeFocused()
  })

  // /core/ui/page-sign-in/send-code/sent
  test('with a Display name: on it, then Code once a new code is sent', async ({ page }) => {
    const email = uniqueEmail('Bruno')
    await open(page, '/')
    await continueWith(page, email)

    await button(page, 'Send me a code').click()
    await expect(field(page, 'Display name')).toBeFocused()

    await button(page, 'Send a new code').click()
    await expect(page.getByText(SENT_AGAIN)).toBeVisible()
    await expect(field(page, 'Code')).toBeFocused()
  })

  // /core/ui/page-sign-in/send-code/sent
  test('asked from the password step: Code', async ({ page, request }) => {
    const email = await createAccount(request, 'Alice')
    await open(page, '/')
    await continueWith(page, email)

    await button(page, 'Forgot your password? Get a code by email.').click()

    await expect(field(page, 'Code')).toBeFocused()
  })
})

test.describe('Focus: the dialogs of the header', () => {
  // /common/ui/general/form
  // /common/ui/general/confirmation
  // /core/ui/dialog-password/cancel
  test('with a password: their first field; Cancel on the deletion', async ({ page, request }) => {
    await signedIn(page, request)
    const menu = () => page.locator('header').getByRole('button', { name: 'Alice' }).click()

    await menu()
    let dialog = await opens(page, button(page, 'Change my name'), 'Change my name')
    await expect(field(dialog, 'Display name')).toBeFocused()
    await close(dialog)

    await menu()
    dialog = await opens(page, button(page, 'Change my password'), 'Change my password')
    await expect(field(dialog, 'Current password')).toBeFocused()
    await close(dialog)

    await menu()
    await button(page, 'Delete my account').click()
    dialog = page.getByRole('dialog')
    await expect(button(dialog, 'Cancel')).toBeFocused()
  })

  // /common/ui/general/form
  test('"Set a password" offered after a code, then opened from the menu: New password', async ({
    page,
    request,
  }) => {
    const chloe = await chloeAdded(request)
    await open(page, '/')
    const before = await emailCount(chloe)
    await continueWith(page, chloe)
    await field(page, 'Code').fill(await newCode(chloe, before))
    await button(page, 'Sign in').click()

    const offered = page.getByRole('dialog', { name: 'Set a password' })
    await expect(field(offered, 'New password')).toBeFocused()
    await close(offered, 'Not now')

    await page.locator('header').getByRole('button', { name: 'Chloé' }).click()
    const dialog = await opens(page, button(page, 'Set a password'), 'Set a password')
    await expect(field(dialog, 'New password')).toBeFocused()
  })

  // /common/ui/general/form
  test('"Change my password" offered after a code: New password', async ({ page, request }) => {
    const email = await createAccount(request, 'Alice')
    await open(page, '/')
    await continueWith(page, email)
    const before = await emailCount(email)
    await button(page, 'Forgot your password? Get a code by email.').click()
    await field(page, 'Code').fill(await newCode(email, before))

    await button(page, 'Sign in').click()

    const offered = page.getByRole('dialog', { name: 'Change my password' })
    await expect(field(offered, 'New password')).toBeFocused()
  })

  // /core/ui/dialog-password/focus
  // /core/ui/dialog-password/send-code/sent
  test('without a password nor a recent code: "Send me a code", then Code', async ({
    page,
    request,
  }) => {
    const chloe = await chloeAdded(request)
    await signInByCode(page, chloe)
    // An hour on, the sign-in by code no longer stands as a proof.
    await page.setExtraHTTPHeaders({ 'X-Test-Clock-Shift': '3600' })
    await open(page, '/')
    await page.locator('header').getByRole('button', { name: 'Chloé' }).click()

    const dialog = await opens(page, button(page, 'Set a password'), 'Set a password')
    await expect(button(dialog, 'Send me a code')).toBeFocused()

    await button(dialog, 'Send me a code').click()
    await expect(field(dialog, 'Code')).toBeFocused()

    await button(dialog, 'Send a new code').click()
    await expect(dialog.getByText(SENT_AGAIN)).toBeVisible()
    await expect(field(dialog, 'Code')).toBeFocused()
  })
})

/** Alice signs in on `page` and manages an association where Chloé volunteers; returns its
 * slug. */
async function association(page: Page, request: APIRequestContext) {
  await signedIn(page, request)
  const slug = await createAssociation(page.request, NAME)
  await addMember(page.request, slug, 'Chloé')
  return slug
}

test.describe('Focus: the dialogs of Association', () => {
  // /common/ui/general/form
  test('a form opens on its first field, and again when reopened', async ({ page, request }) => {
    const slug = await association(page, request)
    await open(page, `/association/${slug}/association`)

    for (const [name, title, label] of [
      ['Add a member', 'Add a member', 'Display name'],
      ['Rename the association', 'Rename the association', 'Name'],
      [
        'Change the association identifier',
        'Change the association identifier',
        'Association identifier',
      ],
      ['Change my name here', `My name in ${NAME}`, 'Name'],
    ]) {
      const dialog = await opens(page, opener(page, name), title)
      await expect(fieldStarting(dialog, label)).toBeFocused()
      await close(dialog)
    }

    for (let time = 0; time < 2; time++) {
      const dialog = await opens(page, button(page, 'Edit Chloé'), 'Chloé')
      await expect(dialog.getByRole('combobox', { name: /^Role/ })).toBeFocused()
      await close(dialog)
    }
  })

  // /common/ui/general/confirmation
  test('a confirmation asked from the edit dialog opens on Cancel', async ({ page, request }) => {
    const slug = await association(page, request)
    await open(page, `/association/${slug}/association`)
    const edit = await opens(page, button(page, 'Edit Chloé'), 'Chloé')

    for (const [action, question] of [
      ['Send an invitation', `Send Chloé an invitation to ${NAME} by email?`],
      [
        'Remove from the association',
        'Remove Chloé from the association? Their upcoming registrations are cancelled.',
      ],
    ]) {
      const confirmation = await opens(page, button(edit, action), question)
      await expect(button(confirmation, 'Cancel')).toBeFocused()
      await close(confirmation)
    }
  })

  // /core/ui/dialog-delete-the-association/focus
  test('"Delete the association" opens on the field of the name', async ({ page, request }) => {
    const slug = await association(page, request)
    await open(page, `/association/${slug}/association`)

    await button(page, 'Delete the association').click()

    const dialog = page.getByRole('dialog')
    await expect(field(dialog, "Type the association's name to confirm")).toBeFocused()
  })
})

test.describe('Focus: the dialogs of Slots', () => {
  async function openSlots(page: Page, request: APIRequestContext) {
    const slug = await association(page, request)
    await addSlot(page.request, slug, 'thursday', '10:00', '13:00')
    await addClosure(page.request, slug, inDays(30), inDays(31), 'Works')
    await setPeriod(page.request, slug, inDays(0), inDays(20))
    await open(page, `/association/${slug}/slots`)
  }

  // /common/ui/general/form
  test('a form opens on its first field', async ({ page, request }) => {
    await openSlots(page, request)

    for (const [name, title, label] of [
      ['Edit the period', 'Planning period', 'From'],
      ['Add a closure', 'Add a closure', 'From'],
      ['Edit the closure', 'Edit the closure', 'From'],
      ['Add a slot', 'Add a slot', 'Day'],
      ['Edit the slot', 'Edit the slot', 'Day'],
    ]) {
      const dialog = await opens(page, opener(page, name), title)
      await expect(fieldStarting(dialog, label)).toBeFocused()
      await close(dialog)
    }
  })

  // /common/ui/general/confirmation
  test('a confirmation opens on Cancel', async ({ page, request }) => {
    await openSlots(page, request)
    await opener(page, 'Create a share link').click()
    await expect(button(page, 'Revoke the share link')).toBeVisible()

    for (const name of [
      'Clear the period',
      'Delete the closure',
      'Delete the slot',
      'Create a share link',
      'Revoke the share link',
    ]) {
      await opener(page, name).click()
      const confirmation = page.getByRole('dialog')
      await expect(button(confirmation, 'Cancel')).toBeFocused()
      await close(confirmation)
    }
  })
})

test.describe('Focus: the dialogs of My availability', () => {
  // /common/ui/general/form
  // /common/ui/general/confirmation
  test('a form opens on its first field, a confirmation on Cancel', async ({ page, request }) => {
    const slug = await association(page, request)
    await addAbsence(page.request, slug, inDays(40), inDays(41))
    await saveNote(page.request, slug, 'Mornings only.')
    await open(page, `/association/${slug}/availability`)

    for (const [name, title, label] of [
      ['Add an absence', 'Add an absence', 'From'],
      ['Edit the absence', 'Edit the absence', 'From'],
      ['Edit the note', 'Note for the managers', 'Text'],
    ]) {
      const dialog = await opens(page, opener(page, name), title)
      await expect(fieldStarting(dialog, label)).toBeFocused()
      await close(dialog)
    }

    for (const name of ['Delete the absence', 'Delete the note']) {
      await opener(page, name).click()
      const confirmation = page.getByRole('dialog')
      await expect(button(confirmation, 'Cancel')).toBeFocused()
      await close(confirmation)
    }
  })

  // /common/ui/general/confirmation
  test('the registrations of a new absence: "Keep them"', async ({ page, request }) => {
    const slug = await association(page, request)
    const thursday = nextThursday().iso
    await addSlot(page.request, slug, 'thursday', '10:00', '13:00')
    await signUpFor(page.request, slug, thursday, '10:00', '13:00')
    await open(page, `/association/${slug}/availability`)
    const form = await opens(page, opener(page, 'Add an absence'), 'Add an absence')
    await field(form, 'From').fill(thursday)
    await field(form, 'To').fill(thursday)

    await button(form, 'Add absence').click()

    const confirmation = page.getByRole('dialog', { name: /^You are registered/ })
    await expect(button(confirmation, 'Keep them')).toBeFocused()
  })
})

test.describe('Focus: the confirmations of the Occurrence menu', () => {
  /** Opens the Schedule, then the menu of next week's Thursday. */
  async function openMenu(page: Page, slug: string) {
    await open(page, `/association/${slug}`)
    await page
      .getByRole('group', { name: nextThursday().label, exact: true })
      .getByRole('listitem')
      .click()
  }

  async function thursdayTaken(page: Page, request: APIRequestContext) {
    const slug = await association(page, request)
    await addSlot(page.request, slug, 'thursday', '10:00', '13:00')
    await signUpFor(page.request, slug, nextThursday().iso, '10:00', '13:00')
    return slug
  }

  // /common/ui/general/confirmation
  test('to a manager, cancelling and giving the slot: "Keep it"', async ({ page, request }) => {
    const slug = await thursdayTaken(page, request)

    for (const asks of [button(page, 'Cancel registration…'), nameInMenu(page, 'Chloé')]) {
      await openMenu(page, slug)
      await asks.click()
      const confirmation = page.getByRole('dialog').filter({ hasText: 'Keep it' })
      await expect(button(confirmation, 'Keep it')).toBeFocused()
      await close(confirmation, 'Keep it')
    }
  })

  // /common/ui/general/confirmation
  test('to a volunteer, taking the slot over: "Keep it"', async ({ page, request }) => {
    const slug = await thursdayTaken(page, request)
    const email = uniqueEmail('Bruno')
    await addMember(page.request, slug, 'Bruno', email)
    await createAccount(request, 'Bruno', email)
    await page.context().clearCookies()
    await signIn(page, email)
    await openMenu(page, slug)

    const confirmation = await opens(
      page,
      button(page, 'Take over this slot…'),
      'Take this slot from Alice?',
    )

    await expect(button(confirmation, 'Keep it')).toBeFocused()
  })
})
