import { expect, test, type APIRequestContext, type Page } from '@playwright/test'
import {
  addMember as addMemberBy,
  continueWith,
  createAccount,
  createAssociation as createAssociationBy,
  datastarReady,
  emailCount,
  follow,
  latestCode,
  latestLink,
  nameInMenu,
  PASSWORD,
  newCode,
  signIn,
  uniqueEmail,
  DATASTAR,
} from './helpers'

/** On Sign in, continues with `email` and types the code from the email; with a display name,
 * the email has no account: it asks for the code and types the name too. With `offer`, the dialog
 * of that name opens, and the user chooses "Not now". */
async function signInByCode(
  page: Page,
  email: string,
  { displayName, offer }: { displayName?: string; offer?: string } = {},
) {
  await page.goto('/')
  await datastarReady(page)
  const before = await emailCount(email)
  await continueWith(page, email)
  if (displayName) {
    await page.getByRole('button', { name: 'Send me a code' }).click()
    await page.getByLabel('Display name', { exact: true }).fill(displayName)
  }
  await expect(page.getByText(`We sent a 6-digit code to ${email}.`)).toBeVisible()
  await page.getByLabel('Code', { exact: true }).fill(await newCode(email, before))
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.locator('header').getByText('My associations')).toBeVisible()
  await datastarReady(page)
  if (offer) {
    const dialog = page.getByRole('dialog', { name: offer })
    await expect(dialog).toBeVisible()
    await dialog.getByRole('button', { name: 'Not now' }).click()
    await expect(dialog).toBeHidden()
  }
}

/** Creates the account of `displayName` with a code, and chooses "Not now" in the dialog
 * "Set a password". */
async function signUp(page: Page, displayName: string, email: string) {
  await signInByCode(page, email, { displayName, offer: 'Set a password' })
}

/** Opens the menu of the signed-in user, in the header, then signs out. */
async function signOut(page: Page) {
  await page.locator('header').getByRole('button').first().click()
  await page.getByText('Sign out', { exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Sign in or create an account' })).toBeVisible()
  await datastarReady(page)
}

/** Sets or changes the password in the dialog the header's menu, or a sign-in, opened; with
 * `current`, types it as Current password. */
async function choosePassword(page: Page, dialogName: string, password: string, current?: string) {
  const dialog = page.getByRole('dialog', { name: dialogName })
  if (current) await dialog.getByLabel('Current password', { exact: true }).fill(current)
  await dialog.getByLabel('New password', { exact: true }).fill(password)
  await dialog.getByRole('button', { name: 'Save' }).click()
  await expect(
    page.getByText('Your password is set. Your other sessions are signed out.'),
  ).toBeVisible()
  await expect(dialog).toBeHidden()
}

/** Alice, with a password, manages `association`, where she added Chloé, who has never signed
 * in. */
async function chloeAddedBy(request: APIRequestContext, association: string, chloe: string) {
  await createAccount(request, 'Alice')
  const slug = await createAssociationBy(request, association)
  await addMemberBy(request, slug, 'Chloé', chloe)
}

async function addMember(page: Page, displayName: string, email: string, role: string) {
  await page.getByRole('button', { name: 'Add a member' }).click()
  const dialog = page.getByRole('dialog', { name: 'Add a member' })
  await dialog.getByLabel('Display name', { exact: true }).fill(displayName)
  await dialog.getByLabel('Email', { exact: true }).fill(email)
  await dialog.getByRole('combobox', { name: /^Role/ }).selectOption({ label: role })
  await dialog.getByRole('button', { name: 'Add member' }).click()
  await expect(page.getByText(`${displayName} added.`)).toBeVisible()
  await expect(dialog).toBeHidden()
}

/** Opens the edit dialog of the member `displayName` on Members. */
async function editMember(page: Page, displayName: string) {
  await page.getByRole('button', { name: `Edit ${displayName}`, exact: true }).click()
  return page.getByRole('dialog', { name: displayName, exact: true })
}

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

async function openSchedule(page: Page, association: string) {
  await follow(page.getByText(association, { exact: true }))
}

/** Opens Members from the Schedule, by its link. */
async function openMembers(page: Page) {
  await follow(page.getByRole('link', { name: 'Association', exact: true }))
  await expect(page).toHaveURL(/\/members$/)
}

async function createAssociation(page: Page, association: string) {
  await follow(page.getByRole('link', { name: 'New association' }))
  await page.getByLabel('Name', { exact: true }).fill(association)
  await page.getByRole('button', { name: 'Create association' }).click()
  await expect(page.locator('header').getByText(association)).toBeVisible()
  await datastarReady(page)
}

/** The occurrence of a day, by its times ("10–13"), which its aria-label or its body's holds. */
function occurrence(page: Page, dayLabel: string, times: string) {
  const labelled = `[aria-label*="${times}"]`
  return page
    .getByRole('group', { name: dayLabel, exact: true })
    .locator(`li${labelled}, li:has(${labelled})`)
}

/** The header by which the server of the end-to-end tests shifts its clock, in seconds, for the
 * requests of the browser that sends it. */
const CLOCK_SHIFT = 'X-Test-Clock-Shift'
const HOUR = 3600

/** The seconds from now to noon today in Paris. */
function secondsToNoonInParis() {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Paris',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(new Date())
  const part = (type: string) => Number(parts.find((p) => p.type === type)?.value)
  return 12 * HOUR - (part('hour') * HOUR + part('minute') * 60 + part('second'))
}

/** Creates the account of `displayName` with a code, without a password, on `request`'s own
 * session: the user has signed in before. */
async function signedUpBefore(request: APIRequestContext, displayName: string, email: string) {
  expect(
    (await request.post('/sign-in/send-code', { headers: DATASTAR, data: { email } })).status(),
  ).toBe(200)
  const code = await latestCode(email)
  const signedIn = await request.post('/sign-in/code', {
    headers: DATASTAR,
    data: { email, code, displayName, shared: false },
  })
  expect(await signedIn.text()).toContain('window.location')
}

test.describe('Scenarios', () => {
  // /scenarios/functional/a-volunteer-becomes-manager
  test('a volunteer becomes manager', async ({ page }) => {
    const association = `Jardin partagé ${Date.now()}`
    const bruno = uniqueEmail('Bruno')
    const chloe = uniqueEmail('Chloe')
    const myLine = page.getByRole('listitem').filter({ hasText: association })

    await test.step('1. Alice creates her account with a code, then the association', async () => {
      await signUp(page, 'Alice', uniqueEmail('Alice'))
      await follow(page.getByRole('link', { name: 'New association' }))
      await page.getByLabel('Name', { exact: true }).fill(association)
      await page.getByRole('button', { name: 'Create association' }).click()
      await expect(page).toHaveURL(/\/association\/(?!new$)[\w-]+$/)
      await datastarReady(page)
    })

    await test.step('2. Alice adds Bruno as manager, Chloé and David as volunteers', async () => {
      await openMembers(page)
      await addMember(page, 'Bruno', bruno, 'Manager')
      await addMember(page, 'Chloé', chloe, 'Volunteer')
      await addMember(page, 'David', uniqueEmail('David'), 'Volunteer')
      await signOut(page)
    })

    await test.step('3. Chloé signs in with a code and finds the association as volunteer', async () => {
      await signInByCode(page, chloe, { offer: 'Set a password' })
      await expect(myLine).toContainText(/volunteer/i)
      await signOut(page)
    })

    await test.step('4. Bruno signs in with a code and promotes Chloé', async () => {
      await signInByCode(page, bruno, { offer: 'Set a password' })
      await expect(myLine).toContainText(/manager/i)
      await openSchedule(page, association)
      await openMembers(page)
      const dialog = await editMember(page, 'Chloé')
      await dialog.getByRole('combobox', { name: /^Role/ }).selectOption({ label: 'Manager' })
      await dialog.getByRole('button', { name: 'Save' }).click()
      await expect(page.getByText('Chloé is now manager.')).toBeVisible()
      await signOut(page)
    })

    await test.step('5. Chloé signs in with a code and finds the association as manager', async () => {
      await signInByCode(page, chloe)
      await expect(myLine).toContainText(/manager/i)
      await signOut(page)
    })
  })

  // /scenarios/functional/the-schedule-is-filled
  test('the schedule is filled', async ({ page }) => {
    const association = `Jardin partagé ${Date.now()}`
    const chloe = uniqueEmail('Chloe')
    const david = uniqueEmail('David')
    const alice = uniqueEmail('Alice')
    const thursday = dayOfWeek(4, 1)
    const saturday = dayOfWeek(6, 1)
    const closed = dayOfWeek(6, 2)

    await test.step('1. Alice adds the slots and a closure', async () => {
      await signUp(page, 'Alice', alice)
      await createAssociation(page, association)
      await follow(page.getByRole('link', { name: 'Association', exact: true }))
      await addMember(page, 'Chloé', chloe, 'Volunteer')
      await addMember(page, 'David', david, 'Volunteer')
      await follow(page.locator('header').getByRole('link', { name: association }))
      await follow(page.getByRole('link', { name: 'Slots', exact: true }))

      const slotForm = page.getByRole('dialog', { name: 'Add a slot' })
      for (const weekday of ['Thursday', 'Saturday']) {
        await page.getByRole('button', { name: 'Add a slot' }).click()
        await slotForm.getByRole('combobox', { name: /^Day/ }).selectOption({ label: weekday })
        await slotForm.getByLabel('From').fill('10:00')
        await slotForm.getByLabel('To').fill('13:00')
        await slotForm.getByRole('button', { name: 'Add slot' }).click()
        await expect(page.getByRole('listitem').filter({ hasText: weekday })).toContainText(
          '10:00–13:00',
        )
      }

      await page.getByRole('button', { name: 'Add a closure' }).click()
      const closureForm = page.getByRole('dialog', { name: 'Add a closure' })
      await closureForm.getByLabel('From').fill(closed.iso)
      await closureForm.getByLabel('To').fill(closed.iso)
      await closureForm.getByLabel('Label').fill('Fête du quartier')
      await closureForm.getByRole('button', { name: 'Add closure' }).click()
      await expect(page.getByRole('listitem').filter({ hasText: 'Fête du quartier' })).toBeVisible()
      await signOut(page)
    })

    await test.step('2. Chloé sees the closure and signs up for Thursday', async () => {
      await signInByCode(page, chloe, { offer: 'Set a password' })
      await openSchedule(page, association)
      const closedDay = page.getByRole('group', {
        name: closed.label,
        exact: true,
      })
      await expect(closedDay).toContainText('Closed')
      await expect(closedDay).toContainText('Fête du quartier')

      await occurrence(page, thursday.label, '10–13').click()
      await page.getByRole('button', { name: 'Sign up', exact: true }).click()
      await expect(occurrence(page, thursday.label, '10–13')).toContainText('Chloé')
      await signOut(page)
    })

    await test.step('3. Alice proposes Saturday to Chloé', async () => {
      await signInByCode(page, alice)
      await openSchedule(page, association)
      await occurrence(page, saturday.label, '10–13').click()
      await nameInMenu(page, 'Chloé').click()
      await expect(occurrence(page, saturday.label, '10–13')).toContainText(/Chloé\s*\?/)
      await signOut(page)
    })

    await test.step('4. Chloé confirms Saturday and cancels Thursday', async () => {
      await signInByCode(page, chloe)
      await openSchedule(page, association)
      await occurrence(page, saturday.label, '10–13').click()
      await page.getByRole('button', { name: 'Confirm', exact: true }).click()
      await expect(occurrence(page, saturday.label, '10–13')).not.toContainText('?')
      await expect(occurrence(page, saturday.label, '10–13')).toContainText('Chloé')

      await occurrence(page, thursday.label, '10–13').click()
      await page.getByRole('button', { name: 'Cancel registration…', exact: true }).click()
      await page.getByRole('button', { name: 'Yes, cancel', exact: true }).click()
      await expect(occurrence(page, thursday.label, '10–13').locator('s')).toHaveText('Chloé')
      await signOut(page)
    })

    await test.step('5. David signs up for Thursday, replacing Chloé', async () => {
      await signInByCode(page, david, { offer: 'Set a password' })
      await openSchedule(page, association)
      await occurrence(page, thursday.label, '10–13').click()
      await page.getByRole('button', { name: 'Sign up', exact: true }).click()
      await expect(occurrence(page, thursday.label, '10–13')).toContainText('David')
      await expect(occurrence(page, thursday.label, '10–13').locator('s')).toHaveCount(0)
      await expect(occurrence(page, thursday.label, '10–13')).not.toContainText('Chloé')
    })
  })

  // /scenarios/functional/a-forgotten-password
  test('a forgotten password', async ({ page, request }) => {
    const alice = await createAccount(request, 'Alice')
    const newPassword = 'battery staple'

    await test.step('1. Alice gets a code and chooses a new password', async () => {
      await page.goto('/')
      await datastarReady(page)
      await continueWith(page, alice)
      const before = await emailCount(alice)
      await page.getByText('Forgot your password? Get a code by email.', { exact: true }).click()
      await expect(page.getByText(`We sent a 6-digit code to ${alice}.`)).toBeVisible()
      await page.getByLabel('Code', { exact: true }).fill(await newCode(alice, before))
      await page.getByRole('button', { name: 'Sign in' }).click()
      await expect(page.locator('header').getByText('My associations')).toBeVisible()
      await datastarReady(page)
      await choosePassword(page, 'Change my password', newPassword)
      await signOut(page)
    })

    await test.step('2. Alice signs in with her new password', async () => {
      await signIn(page, alice, newPassword)
    })
  })

  // /scenarios/functional/a-volunteer-is-invited
  test('a volunteer is invited', async ({ page }) => {
    const association = `Jardin partagé ${Date.now()}`
    const alice = uniqueEmail('Alice')
    const chloe = uniqueEmail('Chloe')
    const chloeLine = page.locator('main').getByRole('listitem').filter({ hasText: 'Chloé' })

    await test.step('1. Alice adds Chloé, who shows "not joined yet", and invites her', async () => {
      await signUp(page, 'Alice', alice)
      await createAssociation(page, association)
      await openMembers(page)
      await addMember(page, 'Chloé', chloe, 'Volunteer')
      await expect(chloeLine).toContainText('not joined yet')
      const dialog = await editMember(page, 'Chloé')
      await dialog.getByRole('button', { name: 'Send an invitation' }).click()
      await page.getByRole('button', { name: 'Send', exact: true }).click()
      await expect(page.getByText("Chloé's invitation is sent.")).toBeVisible()
      await signOut(page)
    })

    await test.step('2. Chloé opens the invitation and signs in with a code', async () => {
      await page.goto(await latestLink(chloe))
      await datastarReady(page)
      await expect(
        page.getByRole('heading', { name: 'Sign in or create an account' }),
      ).toBeVisible()
      await expect(page.getByLabel('Email', { exact: true })).toHaveValue(chloe)
      const before = await emailCount(chloe)
      await page.getByRole('button', { name: 'Continue' }).click()
      await expect(page.getByText(`We sent a 6-digit code to ${chloe}.`)).toBeVisible()
      await page.getByLabel('Code', { exact: true }).fill(await newCode(chloe, before))
      await page.getByRole('button', { name: 'Sign in' }).click()
      const offer = page.getByRole('dialog', { name: 'Set a password' })
      await expect(offer).toBeVisible()
      await datastarReady(page)
      await offer.getByRole('button', { name: 'Not now' }).click()
      await expect(offer).toBeHidden()
      await expect(page.locator('header').getByText(association, { exact: true })).toBeVisible()
      await expect(
        page.locator('header nav').getByRole('link', { name: 'Schedule', exact: true }),
      ).toHaveAttribute('aria-current', 'page')
      await signOut(page)
    })

    await test.step('3. Alice sees Chloé joined', async () => {
      await signInByCode(page, alice)
      await openSchedule(page, association)
      await openMembers(page)
      await expect(chloeLine).toContainText('chloe')
      await expect(chloeLine).not.toContainText('not joined yet')
    })
  })

  // /scenarios/functional/a-password-is-chosen
  // /core/ui/header/save
  test('a password is chosen', async ({ page, request }) => {
    const chloe = uniqueEmail('Chloe')
    const password = 'battery staple'
    const newPassword = 'horse battery'
    await chloeAddedBy(request, `Jardin partagé ${Date.now()}`, chloe)

    await test.step('1. She signs in with a code and sets a password', async () => {
      await page.goto('/')
      await datastarReady(page)
      const before = await emailCount(chloe)
      await continueWith(page, chloe)
      await expect(page.getByText(`We sent a 6-digit code to ${chloe}.`)).toBeVisible()
      await page.getByLabel('Code', { exact: true }).fill(await newCode(chloe, before))
      await page.getByRole('button', { name: 'Sign in' }).click()
      await expect(page.locator('header').getByText('My associations')).toBeVisible()
      await datastarReady(page)
      await choosePassword(page, 'Set a password', password)
      await signOut(page)
    })

    await test.step('2. The password step shows, and she signs in with her password', async () => {
      await continueWith(page, chloe)
      await expect(page.getByLabel('Password', { exact: true })).toBeVisible()
      await page.getByLabel('Password', { exact: true }).fill(password)
      await page.getByRole('button', { name: 'Sign in' }).click()
      await expect(page.locator('header').getByText('My associations')).toBeVisible()
      await datastarReady(page)
    })

    await test.step('3. From the menu, she changes her password, giving her current one', async () => {
      await page.locator('header').getByRole('button', { name: 'Chloé' }).click()
      await page.getByRole('button', { name: 'Change my password' }).click()
      await choosePassword(page, 'Change my password', newPassword, password)
      await signOut(page)
    })

    await test.step('4. Her old password is wrong, her new one signs her in', async () => {
      await continueWith(page, chloe)
      await page.getByLabel('Password', { exact: true }).fill(password)
      await page.getByRole('button', { name: 'Sign in' }).click()
      await expect(page.getByText('Wrong password.')).toBeVisible()
      await page.getByLabel('Password', { exact: true }).fill(newPassword)
      await page.getByRole('button', { name: 'Sign in' }).click()
      await expect(page.locator('header').getByText('My associations')).toBeVisible()
      await datastarReady(page)
      await signOut(page)
    })
  })

  // /scenarios/functional/a-password-set-later
  // /core/ui/header/save
  test('a password set later', async ({ page, request }) => {
    const alice = uniqueEmail('Alice')
    const password = 'battery staple'
    await createAccount(request, 'Bruno')
    const slug = await createAssociationBy(request, `Jardin partagé ${Date.now()}`)
    await addMemberBy(request, slug, 'Alice', alice)
    const noon = secondsToNoonInParis()

    await test.step('1. At noon, Alice signs in with a code and chooses "Not now"', async () => {
      await page.setExtraHTTPHeaders({ [CLOCK_SHIFT]: String(noon) })
      await signInByCode(page, alice, { offer: 'Set a password' })
    })

    await test.step('2. Twenty minutes later, she sets a password with a code', async () => {
      await page.setExtraHTTPHeaders({ [CLOCK_SHIFT]: String(noon + 20 * 60) })
      await page.reload()
      await datastarReady(page)
      await page.locator('header').getByRole('button', { name: 'Alice' }).click()
      await page.getByRole('button', { name: 'Set a password' }).click()
      const dialog = page.getByRole('dialog', { name: 'Set a password' })
      await expect(
        dialog.getByText(`To confirm it's you, we will send a code to ${alice}.`),
      ).toBeVisible()
      const before = await emailCount(alice)
      await dialog.getByRole('button', { name: 'Send me a code' }).click()
      await expect(dialog.getByText(`We sent a 6-digit code to ${alice}.`)).toBeVisible()
      await dialog.getByLabel('Code', { exact: true }).fill(await newCode(alice, before))
      await choosePassword(page, 'Set a password', password)
      await signOut(page)
    })

    await test.step('3. She signs in with her password', async () => {
      await signIn(page, alice, password)
    })
  })

  // /scenarios/functional/the-schedule-is-shared
  test('the schedule is shared', async ({ page, context }) => {
    const association = `Jardin partagé ${Date.now()}`
    const alice = uniqueEmail('Alice')
    const thursday = dayOfWeek(4, 1)
    let link = ''

    await test.step('1. Alice adds the slot Thursday 10–13 and signs up for it', async () => {
      await signUp(page, 'Alice', alice)
      await createAssociation(page, association)
      await follow(page.getByRole('link', { name: 'Slots', exact: true }))
      await page.getByRole('button', { name: 'Add a slot' }).click()
      const slotForm = page.getByRole('dialog', { name: 'Add a slot' })
      await slotForm.getByRole('combobox', { name: /^Day/ }).selectOption({ label: 'Thursday' })
      await slotForm.getByLabel('From').fill('10:00')
      await slotForm.getByLabel('To').fill('13:00')
      await slotForm.getByRole('button', { name: 'Add slot' }).click()
      await expect(page.getByRole('listitem').filter({ hasText: 'Thursday' })).toContainText(
        '10:00–13:00',
      )
      await follow(page.locator('header').getByRole('link', { name: association }))
      await occurrence(page, thursday.label, '10–13').click()
      await page.getByRole('button', { name: 'Sign up', exact: true }).click()
      await expect(occurrence(page, thursday.label, '10–13')).toContainText('Alice')
    })

    await test.step('2. Alice creates a share link and copies it', async () => {
      await context.grantPermissions(['clipboard-read', 'clipboard-write'])
      await follow(page.getByRole('link', { name: 'Slots', exact: true }))
      await page.getByRole('button', { name: 'Create a share link' }).click()
      await page.getByRole('button', { name: 'Copy', exact: true }).click()
      await expect(page.getByText('Link copied.')).toBeVisible()
      link = await page.evaluate(() => navigator.clipboard.readText())
      expect(link).toContain('/shared/')
      await signOut(page)
    })

    await test.step('3. Signed out, the link shows her name on Thursday', async () => {
      await page.goto(link)
      await datastarReady(page)
      await expect(page.locator('header')).toContainText(association)
      await expect(occurrence(page, thursday.label, '10–13')).toContainText('Alice')
    })

    await test.step('4. Alice revokes the share link', async () => {
      await signInByCode(page, alice)
      await openSchedule(page, association)
      await follow(page.getByRole('link', { name: 'Slots', exact: true }))
      await page.getByRole('button', { name: 'Revoke the share link' }).click()
      await page.getByRole('button', { name: 'Revoke', exact: true }).click()
      await expect(page.getByRole('button', { name: 'Copy', exact: true })).toBeHidden()
      await signOut(page)
    })

    await test.step('5. The link is no longer valid', async () => {
      await page.goto(link)
      await datastarReady(page)
      await expect(page.getByText('This link is no longer valid.')).toBeVisible()
    })
  })

  // /scenarios/functional/a-shared-computer
  test('a shared computer', async ({ page, request }) => {
    const alice = uniqueEmail('Alice')
    await signedUpBefore(request, 'Alice', alice)
    const noon = secondsToNoonInParis()

    await test.step('1. At noon, Alice signs in on a shared computer with a code', async () => {
      await page.setExtraHTTPHeaders({ [CLOCK_SHIFT]: String(noon) })
      await page.goto('/')
      await datastarReady(page)
      const before = await emailCount(alice)
      await page.getByLabel('Shared computer (temporary sign-in)', { exact: true }).check()
      await continueWith(page, alice)
      await expect(page.getByText(`We sent a 6-digit code to ${alice}.`)).toBeVisible()
      await page.getByLabel('Code', { exact: true }).fill(await newCode(alice, before))
      await page.getByRole('button', { name: 'Sign in' }).click()
      await expect(page.locator('header').getByText('My associations')).toBeVisible()
    })

    await test.step('2. Five hours later, My associations still shows', async () => {
      await page.setExtraHTTPHeaders({ [CLOCK_SHIFT]: String(noon + 5 * HOUR) })
      await page.reload()
      await datastarReady(page)
      await expect(page.locator('header').getByText('My associations')).toBeVisible()
    })

    await test.step('3. Two hours later, Sign in shows', async () => {
      await page.setExtraHTTPHeaders({ [CLOCK_SHIFT]: String(noon + 7 * HOUR) })
      await page.reload()
      await datastarReady(page)
      await expect(
        page.getByRole('heading', { name: 'Sign in or create an account' }),
      ).toBeVisible()
    })
  })
})

test.describe('Abuse scenarios', () => {
  // /scenarios/abuses/a-password-is-guessed
  test('a password is guessed', async ({ page, browser, request }) => {
    const alice = await createAccount(request, 'Alice')

    await test.step("1. Mallory types ten wrong passwords for Alice's email", async () => {
      await page.goto('/')
      await datastarReady(page)
      await continueWith(page, alice)
      for (let tries = 0; tries < 10; tries += 1) {
        await page.getByLabel('Password', { exact: true }).fill(`not the password ${tries}`)
        const answered = page.waitForResponse(
          (response) => new URL(response.url()).pathname === '/sign-in',
        )
        await page.getByRole('button', { name: 'Sign in' }).click()
        expect(await (await answered).text()).toContain('Wrong password.')
        await expect(page.getByText('Wrong password.').filter({ visible: true })).toBeVisible()
      }
    })

    await test.step("2. Mallory types Alice's password: sign-in is paused", async () => {
      await page.getByLabel('Password', { exact: true }).fill(PASSWORD)
      await page.getByRole('button', { name: 'Sign in' }).click()
      await expect(
        page
          .getByText('Too many wrong passwords. Sign in with a code, or try again in 15 minutes.')
          .filter({ visible: true }),
      ).toBeVisible()
      await expect(page.locator('header').getByText('My associations')).toBeHidden()
    })

    await test.step('3. Alice signs in with a code, and chooses "Not now"', async () => {
      const context = await browser.newContext()
      const alicePage = await context.newPage()
      await alicePage.goto('/')
      await datastarReady(alicePage)
      await continueWith(alicePage, alice)
      const before = await emailCount(alice)
      await alicePage
        .getByText('Forgot your password? Get a code by email.', { exact: true })
        .click()
      await expect(alicePage.getByText(`We sent a 6-digit code to ${alice}.`)).toBeVisible()
      await alicePage.getByLabel('Code', { exact: true }).fill(await newCode(alice, before))
      await alicePage.getByRole('button', { name: 'Sign in' }).click()
      await expect(alicePage.locator('header').getByText('My associations')).toBeVisible()
      await datastarReady(alicePage)
      await alicePage
        .getByRole('dialog', { name: 'Change my password' })
        .getByRole('button', { name: 'Not now' })
        .click()
      await expect(alicePage.getByRole('dialog', { name: 'Change my password' })).toBeHidden()
      await expect(alicePage.locator('header').getByText('My associations')).toBeVisible()
      await context.close()
    })
  })

  // /scenarios/abuses/a-session-left-open
  test('a session left open', async ({ page, request }) => {
    const alice = await createAccount(request, 'Alice')
    await signIn(page, alice)
    const dialog = page.getByRole('dialog', { name: 'Change my password' })

    await test.step('1. Mallory types ten wrong current passwords', async () => {
      await page.locator('header').getByRole('button', { name: 'Alice' }).click()
      await page.getByRole('button', { name: 'Change my password' }).click()
      for (let tries = 0; tries < 10; tries += 1) {
        await dialog.getByLabel('Current password', { exact: true }).fill(`not it ${tries}`)
        await dialog.getByLabel('New password', { exact: true }).fill('mallory owns it')
        const answered = page.waitForResponse(
          (response) => new URL(response.url()).pathname === '/set-password',
        )
        await dialog.getByRole('button', { name: 'Save' }).click()
        expect(await (await answered).text()).toContain('Wrong password.')
        await expect(dialog.getByText('Wrong password.').filter({ visible: true })).toBeVisible()
      }
    })

    await test.step('2. The right current password, as if guessed: the change is paused', async () => {
      await dialog.getByLabel('Current password', { exact: true }).fill(PASSWORD)
      await dialog.getByLabel('New password', { exact: true }).fill('mallory owns it')
      await dialog.getByRole('button', { name: 'Save' }).click()
      await expect(
        dialog
          .getByText(
            'Too many wrong passwords. Sign in again with a code, or try again in 15 minutes.',
          )
          .filter({ visible: true }),
      ).toBeVisible()
      await expect(
        page.getByText('Your password is set. Your other sessions are signed out.'),
      ).toBeHidden()
    })
  })

  // /scenarios/abuses/a-members-account-is-claimed
  test("a member's account is claimed", async ({ page }) => {
    const chloe = uniqueEmail('Chloe')

    await test.step('1. Alice adds Chloé as a volunteer and signs out', async () => {
      await signUp(page, 'Alice', uniqueEmail('Alice'))
      await createAssociation(page, `Jardin partagé ${Date.now()}`)
      await openMembers(page)
      await addMember(page, 'Chloé', chloe, 'Volunteer')
      await signOut(page)
    })

    let code = ''
    await test.step("2. Mallory continues with Chloé's email: a code is sent to Chloé", async () => {
      await page.goto('/')
      await datastarReady(page)
      const before = await emailCount(chloe)
      await continueWith(page, chloe)
      await expect(page.getByText(`We sent a 6-digit code to ${chloe}.`)).toBeVisible()
      code = await newCode(chloe, before)
    })

    await test.step('3. Mallory types five wrong codes', async () => {
      const wrong = code === '000000' ? '111111' : '000000'
      for (let tries = 0; tries < 5; tries += 1) {
        await page.getByLabel('Code', { exact: true }).fill(wrong)
        const answered = page.waitForResponse(
          (response) => new URL(response.url()).pathname === '/sign-in/code',
        )
        await page.getByRole('button', { name: 'Sign in' }).click()
        await answered
        await expect(page.getByText('Wrong code.')).toBeVisible()
      }
    })

    await test.step('4. The right code, as if guessed, is no longer valid', async () => {
      expect(await latestCode(chloe)).toBe(code)
      await page.getByLabel('Code', { exact: true }).fill(code)
      await page.getByRole('button', { name: 'Sign in' }).click()
      await expect(page.getByText('This code is no longer valid. Send a new code.')).toBeVisible()
      await expect(page.locator('header').getByText('My associations')).toBeHidden()
    })
  })
})
