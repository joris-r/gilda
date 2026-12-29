import { expect, test, type APIRequestContext, type Locator, type Page } from '@playwright/test'
import {
  actionsEnded,
  addAbsence,
  addSlot,
  createAssociation,
  saveNote,
  signUpFor,
  signedIn,
  datastarReady,
  watchActions,
} from './helpers'

const GENERIC = 'Something went wrong. Try again.'

type Setup = { absences?: [string, string][]; note?: string }

/** Alice signs in on `page`, creates an association with `slots` and `setup`, and opens its My availability. */
async function openAvailability(
  page: Page,
  request: APIRequestContext,
  slots: [string, string, string][],
  setup: Setup = {},
) {
  await signedIn(page, request)
  const slug = await createAssociation(page.request)
  for (const [weekday, start, end] of slots) await addSlot(page.request, slug, weekday, start, end)
  for (const [first, last] of setup.absences ?? [])
    await addAbsence(page.request, slug, first, last)
  if (setup.note !== undefined) await saveNote(page.request, slug, setup.note)
  await page.goto(`/association/${slug}/availability`)
  await datastarReady(page)
  await expect(
    page.locator('header nav').getByRole('link', { name: 'My availability', exact: true }),
  ).toHaveAttribute('aria-current', 'page')
  return slug
}

function selector(page: Page, text: string) {
  return page.locator('main').getByRole('listitem').filter({ hasText: text }).getByRole('combobox')
}

/** Waits for the preference saved on the only slot to be `value`, or none when `value` is null, as another page shows it. */
async function expectSaved(page: Page, slug: string, value: string | null) {
  const other = await page.context().newPage()
  await expect(async () => {
    await other.goto(`/association/${slug}/availability`)
    await datastarReady(other)
    await expect(other.locator('main').getByRole('combobox')).toHaveValue(value ?? '', {
      timeout: 1000,
    })
  }).toPass()
  await other.close()
}

test.describe('My availability: My preferences', () => {
  // /planning/ui/component-preference/choice-change
  // /planning/operations/set-preference/set
  test('choosing a value saves it at once', async ({ page, request }) => {
    const slug = await openAvailability(page, request, [['thursday', '10:00', '13:00']])

    await selector(page, 'Thursday').selectOption({ label: 'Preferred' })

    await expectSaved(page, slug, 'preferred')
    await page.reload()
    await datastarReady(page)
    await expect(selector(page, 'Thursday')).toHaveValue('preferred')
  })

  // /planning/ui/component-preference/choice-change
  // /planning/operations/set-preference/set
  test('choosing another value replaces it', async ({ page, request }) => {
    const slug = await openAvailability(page, request, [['thursday', '10:00', '13:00']])
    await selector(page, 'Thursday').selectOption({ label: 'Preferred' })
    await expectSaved(page, slug, 'preferred')

    await selector(page, 'Thursday').selectOption({ label: 'Unavailable' })

    await expectSaved(page, slug, 'unavailable')
  })

  // /planning/ui/component-preference/choice-change
  // /planning/operations/set-preference/deleted
  // /planning/ui/component-preference/choice-change/deleted
  test('"—" deletes it', async ({ page, request }) => {
    const slug = await openAvailability(page, request, [['thursday', '10:00', '13:00']])
    await selector(page, 'Thursday').selectOption({ label: 'Possible' })
    await expectSaved(page, slug, 'possible')

    await selector(page, 'Thursday').selectOption({ label: '—' })

    await expectSaved(page, slug, null)
    await page.reload()
    await datastarReady(page)
    await expect(selector(page, 'Thursday')).toHaveValue('')
  })

  // /planning/ui/component-preference/choice-change
  // /planning/operations/set-preference/set
  test('each selector saves its own slot', async ({ page, request }) => {
    await openAvailability(page, request, [
      ['thursday', '10:00', '13:00'],
      ['saturday', '10:00', '13:00'],
    ])
    await watchActions(page)

    await selector(page, 'Saturday').selectOption({ label: 'Possible' })
    await selector(page, 'Thursday').selectOption({ label: 'Unavailable' })

    await actionsEnded(page)
    await page.reload()
    await datastarReady(page)
    await expect(selector(page, 'Thursday')).toHaveValue('unavailable')
    await expect(selector(page, 'Saturday')).toHaveValue('possible')
  })

  // /planning/ui/component-preference/choice-change/failed
  // /planning/ui/page-my-availability/failed
  // /planning/ui/page-my-availability/error
  test('when the server fails: the generic error', async ({ page, request }) => {
    await openAvailability(page, request, [['thursday', '10:00', '13:00']])
    await page.route('**/availability/preferences/**', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )

    await selector(page, 'Thursday').selectOption({ label: 'Preferred' })

    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toBeVisible()
  })
})

const NOV = ['2037-11-09', '2037-11-15'] as [string, string]
const NOV_SHOWN = 'Mon 9 Nov 2037 – Sun 15 Nov 2037'
const DEC = ['2037-12-21', '2038-01-03'] as [string, string]
const DEC_SHOWN = 'Mon 21 Dec 2037 – Sun 3 Jan 2038'
const DELETE_NOV = `Delete the absence of ${NOV_SHOWN}?`
const NOTE = 'Always group my registrations in pairs.'

function line(page: Page, text: string) {
  return page.locator('main').getByRole('listitem').filter({ hasText: text })
}

function from(dialog: Locator) {
  return dialog.getByLabel('From', { exact: true })
}

function to(dialog: Locator) {
  return dialog.getByLabel('To', { exact: true })
}

function noteText(dialog: Locator) {
  return dialog.getByLabel('Text', { exact: true })
}

/** What the Note for the managers section shows of `text`. */
function inNote(page: Page, text: string) {
  return page
    .locator('main section')
    .filter({ has: page.getByRole('heading', { name: 'Note for the managers', exact: true }) })
    .getByText(text, { exact: true })
    .filter({ visible: true })
}

async function openAddAbsence(page: Page) {
  await page.getByRole('button', { name: 'Add an absence' }).click()
  const dialog = page.getByRole('dialog', { name: 'Add an absence' })
  await expect(dialog).toBeVisible()
  return dialog
}

async function openEditAbsence(page: Page, text: string) {
  await line(page, text).getByRole('button', { name: 'Edit the absence' }).click()
  const dialog = page.getByRole('dialog', { name: 'Edit the absence' })
  await expect(dialog).toBeVisible()
  return dialog
}

async function askToDeleteAbsence(page: Page, text: string, question: string) {
  await line(page, text).getByRole('button', { name: 'Delete the absence' }).click()
  const confirmation = page.getByRole('dialog', { name: question, exact: true })
  await expect(confirmation).toBeVisible()
  return confirmation
}

async function openNote(page: Page) {
  await page.getByRole('button', { name: 'Edit the note' }).click()
  const dialog = page.getByRole('dialog', { name: 'Note for the managers' })
  await expect(dialog).toBeVisible()
  return dialog
}

test.describe('My availability: Add an absence', () => {
  // /planning/ui/page-my-availability/add-absence-click
  // /planning/ui/dialog-add-an-absence/submit
  // /planning/ui/dialog-add-an-absence/submit/added
  // /planning/operations/add-absence/added
  // /planning/ui/page-my-availability/absences
  // /planning/ui/page-my-availability/refresh
  // /planning/ui/page-my-availability/refresh/shown
  test('adding closes the dialog and shows the absence', async ({ page, request }) => {
    await openAvailability(page, request, [], { absences: [DEC] })

    const dialog = await openAddAbsence(page)
    await from(dialog).fill('2037-11-09')
    await to(dialog).fill('2037-11-15')
    await dialog.getByRole('button', { name: 'Add absence' }).click()

    await expect(dialog).toBeHidden()
    await expect(line(page, NOV_SHOWN)).toHaveCount(1)
    await expect(line(page, DEC_SHOWN)).toHaveCount(1)
    await page.reload()
    await datastarReady(page)
    await expect(line(page, NOV_SHOWN)).toHaveCount(1)
  })

  for (const way of ['Cancel', 'the close button', 'Escape']) {
    // /common/ui/general/close
    test(`${way} closes it, changing nothing`, async ({ page, request }) => {
      await openAvailability(page, request, [])
      const dialog = await openAddAbsence(page)
      await from(dialog).fill('2037-11-09')
      await to(dialog).fill('2037-11-15')

      if (way === 'Cancel') await dialog.getByRole('button', { name: 'Cancel' }).click()
      else if (way === 'Escape') await page.keyboard.press('Escape')
      else await dialog.getByRole('button', { name: 'Close' }).click()

      await expect(dialog).toBeHidden()
      await page.reload()
      await datastarReady(page)
      await expect(line(page, NOV_SHOWN)).toHaveCount(0)
    })
  }

  // /planning/ui/dialog-add-an-absence/first
  // /planning/ui/dialog-add-an-absence/last
  test('opened again after Cancel, its fields are empty', async ({ page, request }) => {
    await openAvailability(page, request, [])
    let dialog = await openAddAbsence(page)
    await from(dialog).fill('2037-11-09')
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    dialog = await openAddAbsence(page)

    await expect(from(dialog)).toHaveValue('')
    await expect(to(dialog)).toHaveValue('')
  })

  // /planning/ui/dialog-add-an-absence/first
  // /planning/ui/dialog-add-an-absence/last
  test('opened again after adding, its fields are empty', async ({ page, request }) => {
    await openAvailability(page, request, [])
    let dialog = await openAddAbsence(page)
    await from(dialog).fill('2037-11-09')
    await to(dialog).fill('2037-11-15')
    await dialog.getByRole('button', { name: 'Add absence' }).click()
    await expect(dialog).toBeHidden()

    dialog = await openAddAbsence(page)

    await expect(from(dialog)).toHaveValue('')
    await expect(to(dialog)).toHaveValue('')
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /common/ui/general/kept
  test('when the server fails: the generic error in the dialog, and what was typed stays', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [])
    await page.route('**/availability/absences', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )

    const dialog = await openAddAbsence(page)
    await from(dialog).fill('2037-11-09')
    await to(dialog).fill('2037-11-15')
    await dialog.getByRole('button', { name: 'Add absence' }).click()

    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await expect(from(dialog)).toHaveValue('2037-11-09')
    await expect(to(dialog)).toHaveValue('2037-11-15')
  })
})

test.describe('My availability: Edit the absence', () => {
  // /planning/ui/page-my-availability/edit-absence-click
  // /planning/ui/dialog-edit-the-absence/first
  // /planning/ui/dialog-edit-the-absence/last
  test('opens the dialog "Edit the absence", filled with the absence', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [], { absences: [NOV, DEC] })

    const dialog = await openEditAbsence(page, DEC_SHOWN)

    await expect(from(dialog)).toHaveValue('2037-12-21')
    await expect(to(dialog)).toHaveValue('2038-01-03')
    await expect(dialog.getByRole('button', { name: 'Save' })).toBeVisible()
    await expect(dialog.getByRole('button', { name: 'Close' })).toBeVisible()
  })

  // /planning/ui/dialog-edit-the-absence/submit
  // /planning/ui/dialog-edit-the-absence/submit/edited
  // /planning/ui/page-my-availability/refresh/shown
  // /planning/operations/edit-absence/edited
  test('Save closes the dialog and shows the absence edited', async ({ page, request }) => {
    await openAvailability(page, request, [], { absences: [NOV] })

    const dialog = await openEditAbsence(page, NOV_SHOWN)
    await to(dialog).fill('2037-11-20')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog).toBeHidden()
    await expect(line(page, 'Mon 9 Nov 2037 – Fri 20 Nov 2037')).toHaveCount(1)
    await expect(line(page, NOV_SHOWN)).toHaveCount(0)
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Mon 9 Nov 2037 – Fri 20 Nov 2037')).toHaveCount(1)
  })

  // /planning/ui/page-my-availability/edit-absence-click
  // /planning/ui/dialog-edit-the-absence/last
  test('opened again after a Save, it is filled with the absence edited', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [], { absences: [NOV] })
    let dialog = await openEditAbsence(page, NOV_SHOWN)
    await to(dialog).fill('2037-11-20')
    await dialog.getByRole('button', { name: 'Save' }).click()
    await expect(dialog).toBeHidden()

    dialog = await openEditAbsence(page, 'Fri 20 Nov 2037')

    await expect(to(dialog)).toHaveValue('2037-11-20')
  })

  // /common/ui/general/close
  test('Cancel closes it, changing nothing', async ({ page, request }) => {
    await openAvailability(page, request, [], { absences: [NOV] })

    const dialog = await openEditAbsence(page, NOV_SHOWN)
    await to(dialog).fill('2037-11-20')
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    await expect(dialog).toBeHidden()
    await page.reload()
    await datastarReady(page)
    await expect(line(page, NOV_SHOWN)).toHaveCount(1)
  })

  // /planning/ui/dialog-edit-the-absence/last
  test('opened again after Cancel, it is filled with the absence', async ({ page, request }) => {
    await openAvailability(page, request, [], { absences: [NOV] })
    let dialog = await openEditAbsence(page, NOV_SHOWN)
    await to(dialog).fill('2037-11-20')
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    dialog = await openEditAbsence(page, NOV_SHOWN)

    await expect(to(dialog)).toHaveValue('2037-11-15')
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /common/ui/general/kept
  test('when the server fails: the generic error in the dialog', async ({ page, request }) => {
    await openAvailability(page, request, [], { absences: [NOV] })
    await page.route('**/edit', (route) => route.fulfill({ status: 500, body: 'failure' }))

    const dialog = await openEditAbsence(page, NOV_SHOWN)
    await to(dialog).fill('2037-11-20')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await expect(to(dialog)).toHaveValue('2037-11-20')
  })
})

test.describe('My availability: Delete the absence', () => {
  // /planning/ui/dialog-delete-the-absence/confirm-click
  // /planning/ui/dialog-delete-the-absence/confirm-click/deleted
  // /planning/ui/page-my-availability/refresh/shown
  // /planning/operations/delete-absence/deleted
  test('Delete removes the absence', async ({ page, request }) => {
    await openAvailability(page, request, [], { absences: [NOV, DEC] })

    const confirmation = await askToDeleteAbsence(page, NOV_SHOWN, DELETE_NOV)
    await confirmation.getByRole('button', { name: 'Delete', exact: true }).click()

    await expect(confirmation).toBeHidden()
    await expect(line(page, NOV_SHOWN)).toHaveCount(0)
    await expect(line(page, DEC_SHOWN)).toHaveCount(1)
    await page.reload()
    await datastarReady(page)
    await expect(line(page, NOV_SHOWN)).toHaveCount(0)
  })

  // /planning/ui/page-my-availability/delete-absence-click
  // /planning/ui/dialog-delete-the-absence/question
  test('asks with the dates of the absence', async ({ page, request }) => {
    await openAvailability(page, request, [], { absences: [NOV, DEC] })

    await askToDeleteAbsence(page, DEC_SHOWN, `Delete the absence of ${DEC_SHOWN}?`)
  })

  for (const way of ['Cancel', 'Escape']) {
    // /common/ui/general/close
    test(`${way} keeps the absence`, async ({ page, request }) => {
      await openAvailability(page, request, [], { absences: [NOV] })

      const confirmation = await askToDeleteAbsence(page, NOV_SHOWN, DELETE_NOV)
      if (way === 'Cancel') await confirmation.getByRole('button', { name: 'Cancel' }).click()
      else await page.keyboard.press('Escape')

      await expect(confirmation).toBeHidden()
      await page.reload()
      await datastarReady(page)
      await expect(line(page, NOV_SHOWN)).toHaveCount(1)
    })
  }

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /planning/ui/dialog-delete-the-absence/error
  test('when the server fails: the generic error in the confirmation', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [], { absences: [NOV] })
    await page.route('**/delete', (route) => route.abort())

    const confirmation = await askToDeleteAbsence(page, NOV_SHOWN, DELETE_NOV)
    await confirmation.getByRole('button', { name: 'Delete', exact: true }).click()

    await expect(confirmation.getByText(GENERIC)).toBeVisible()
    await expect(confirmation).toContainText(DELETE_NOV)
  })
})

test.describe('My availability: Note for the managers', () => {
  // /planning/ui/page-my-availability/edit-note-click
  // /planning/ui/dialog-note-for-the-managers/text
  test('the edit icon opens the dialog "Note for the managers", filled with the note', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [], { note: NOTE })

    const dialog = await openNote(page)

    await expect(noteText(dialog)).toHaveValue(NOTE)
    await expect(dialog.getByRole('button', { name: 'Save' })).toBeVisible()
    await expect(dialog.getByRole('button', { name: 'Close' })).toBeVisible()
  })

  // /planning/ui/page-my-availability/edit-note-click
  // /planning/ui/dialog-note-for-the-managers/text
  test('without a note, the dialog opens empty', async ({ page, request }) => {
    await openAvailability(page, request, [])

    const dialog = await openNote(page)

    await expect(noteText(dialog)).toHaveValue('')
  })

  // /planning/ui/dialog-note-for-the-managers/submit
  // /planning/ui/dialog-note-for-the-managers/submit/set
  // /planning/ui/page-my-availability/refresh/shown
  // /planning/operations/set-note/set
  // /planning/ui/page-my-availability/note
  test('Save closes the dialog and shows the note', async ({ page, request }) => {
    await openAvailability(page, request, [])

    const dialog = await openNote(page)
    await noteText(dialog).fill(NOTE)
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog).toBeHidden()
    await expect(inNote(page, NOTE)).toBeVisible()
    await page.reload()
    await datastarReady(page)
    await expect(inNote(page, NOTE)).toBeVisible()
  })

  // /planning/ui/dialog-note-for-the-managers/text
  // /planning/ui/dialog-note-for-the-managers/submit
  // /planning/api-server/general/trimmed
  // /planning/operations/set-note/set
  test('the Text is one line: Enter saves it, trimmed', async ({ page, request }) => {
    await openAvailability(page, request, [])
    const dialog = await openNote(page)
    await noteText(dialog).fill('  Mornings only.  ')
    await noteText(dialog).press('Enter')

    await expect(dialog).toBeHidden()
    await expect(inNote(page, 'Mornings only.')).toBeVisible()
    await page.reload()
    await datastarReady(page)
    await expect(inNote(page, 'Mornings only.')).toBeVisible()
  })

  // /planning/ui/page-my-availability/edit-note-click
  // /planning/ui/dialog-note-for-the-managers/text
  test('opened again after a Save, it is filled with the note saved', async ({ page, request }) => {
    await openAvailability(page, request, [], { note: NOTE })
    let dialog = await openNote(page)
    await noteText(dialog).fill('Mornings only.')
    await dialog.getByRole('button', { name: 'Save' }).click()
    await expect(dialog).toBeHidden()

    dialog = await openNote(page)

    await expect(noteText(dialog)).toHaveValue('Mornings only.')
  })

  // /planning/ui/dialog-note-for-the-managers/submit/text
  // /planning/model/note-text/trimmed
  test("saving a blank Text says the note can't be empty and keeps the note", async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [], { note: NOTE })

    const dialog = await openNote(page)
    await noteText(dialog).fill('   ')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText("The note can't be empty.")).toBeVisible()
    await expect(dialog).toBeVisible()
    await expect(inNote(page, NOTE)).toBeVisible()
  })

  // /planning/ui/dialog-note-for-the-managers/submit/text
  // /planning/model/note-text/long
  test('saving a Text of 201 characters says so and keeps the note', async ({ page, request }) => {
    await openAvailability(page, request, [], { note: NOTE })

    const dialog = await openNote(page)
    await noteText(dialog).fill('x'.repeat(201))
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText("The note can't be longer than 200 characters.")).toBeVisible()
    await expect(inNote(page, NOTE)).toBeVisible()
  })

  // /planning/ui/dialog-note-for-the-managers/submit/text
  // /planning/model/note-text/line
  test('a line break sent in the Text says the note must be on one line', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [], { note: NOTE })
    await page.route('**/availability/note', async (route) => {
      const body = JSON.parse(route.request().postData() ?? '{}') as Record<string, unknown>
      await route.continue({ postData: JSON.stringify({ ...body, text: 'Mornings.\nNever.' }) })
    })

    const dialog = await openNote(page)
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText('The note must be on one line.')).toBeVisible()
    await expect(inNote(page, NOTE)).toBeVisible()
  })

  // /planning/ui/page-my-availability/delete-note-click
  // /planning/ui/dialog-delete-the-note/confirm-click
  // /planning/ui/dialog-delete-the-note/confirm-click/deleted
  // /planning/ui/page-my-availability/refresh/shown
  // /planning/operations/delete-note/deleted
  // /planning/ui/page-my-availability/note
  // /planning/ui/page-my-availability/delete-note
  test('the delete icon asks, then Delete shows "None"', async ({ page, request }) => {
    await openAvailability(page, request, [], { note: NOTE })

    await page.getByRole('button', { name: 'Delete the note' }).click()
    const confirmation = page.getByRole('dialog', { name: 'Delete the note?', exact: true })
    await expect(confirmation).toBeVisible()
    await confirmation.getByRole('button', { name: 'Delete', exact: true }).click()

    await expect(confirmation).toBeHidden()
    await expect(inNote(page, 'None')).toBeVisible()
    await expect(inNote(page, NOTE)).toHaveCount(0)
    await expect(page.getByRole('button', { name: 'Delete the note' })).toHaveCount(0)
    await page.reload()
    await datastarReady(page)
    await expect(inNote(page, 'None')).toBeVisible()
  })

  // /planning/ui/dialog-delete-the-note/error
  // /common/ui/general/failed
  test('when Delete fails: the generic error in the confirmation, and the note stays', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [], { note: NOTE })
    await page.route('**/availability/note/delete', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )
    await page.getByRole('button', { name: 'Delete the note' }).click()
    const confirmation = page.getByRole('dialog', { name: 'Delete the note?', exact: true })

    await confirmation.getByRole('button', { name: 'Delete', exact: true }).click()

    await expect(confirmation.getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await page.reload()
    await datastarReady(page)
    await expect(inNote(page, NOTE)).toBeVisible()
  })

  for (const way of ['Cancel', 'Escape']) {
    // /common/ui/general/close
    test(`${way} closes it, changing nothing`, async ({ page, request }) => {
      await openAvailability(page, request, [], { note: NOTE })
      const dialog = await openNote(page)
      await noteText(dialog).fill('Mornings only.')

      if (way === 'Cancel') await dialog.getByRole('button', { name: 'Cancel' }).click()
      else await page.keyboard.press('Escape')

      await expect(dialog).toBeHidden()
      await page.reload()
      await datastarReady(page)
      await expect(inNote(page, NOTE)).toBeVisible()
    })
  }

  // /planning/ui/dialog-note-for-the-managers/text
  test('opened again after Cancel, it is filled with the note', async ({ page, request }) => {
    await openAvailability(page, request, [], { note: NOTE })
    let dialog = await openNote(page)
    await noteText(dialog).fill('Mornings only.')
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    dialog = await openNote(page)

    await expect(noteText(dialog)).toHaveValue(NOTE)
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /common/ui/general/kept
  // /planning/ui/dialog-note-for-the-managers/error
  test('when the server fails: the generic error in the dialog, and what was typed stays', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [])
    await page.route('**/availability/note', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )

    const dialog = await openNote(page)
    await noteText(dialog).fill(NOTE)
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await expect(noteText(dialog)).toHaveValue(NOTE)
  })
})

/** The date `days` from today in Paris, as the date field takes it. */
function inDays(days: number) {
  const today = new Date(new Date().toLocaleString('en-US', { timeZone: 'Europe/Paris' }))
  today.setHours(12, 0, 0, 0)
  today.setDate(today.getDate() + days)
  return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`
}

const ORDER = "The end date can't be before the start date."
const PAST = "The end date can't be before today."
const OVERLAP = 'This absence overlaps another one.'

/** Holds the saves of the selectors until the test answers them, in the order of the choices: each
 * runs once answered, or fails with the status given. */
async function holdSaves(page: Page) {
  const answers: ((status?: number) => Promise<void>)[] = []
  await page.route('**/availability/preferences/**', async (route) => {
    await new Promise<void>((resolve) =>
      answers.push(async (status) => {
        if (status) await route.fulfill({ status, body: 'failure' })
        else await route.fulfill({ response: await route.fetch() })
        resolve()
      }),
    )
  })
  return answers
}

test.describe('My availability: the selector shows the value saved', () => {
  // /planning/ui/component-preference/choice-change/failed
  // /planning/ui/page-my-availability/failed
  test('a failed save puts the selector back on the value it opened with', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [['thursday', '10:00', '13:00']])
    await page.route('**/availability/preferences/**', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )

    await selector(page, 'Thursday').selectOption({ label: 'Preferred' })

    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(selector(page, 'Thursday')).toHaveValue('')
  })

  // /planning/ui/component-preference/choice-change/failed
  // /planning/ui/page-my-availability/failed
  test('a failed save puts the selector back on the value saved last', async ({
    page,
    request,
  }) => {
    const slug = await openAvailability(page, request, [['thursday', '10:00', '13:00']])
    await selector(page, 'Thursday').selectOption({ label: 'Preferred' })
    await expectSaved(page, slug, 'preferred')
    await page.route('**/availability/preferences/**', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )

    await selector(page, 'Thursday').selectOption({ label: 'Possible' })

    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(selector(page, 'Thursday')).toHaveValue('preferred')
  })

  // /planning/ui/component-preference/choice-change
  test('while a save runs, the selector shows the value chosen', async ({ page, request }) => {
    const slug = await openAvailability(page, request, [['thursday', '10:00', '13:00']])
    let release: () => void = () => {}
    const held = new Promise<void>((resolve) => (release = resolve))
    await page.route('**/availability/preferences/**', async (route) => {
      await held
      await route.continue()
    })

    await selector(page, 'Thursday').selectOption({ label: 'Preferred' })

    await expect(selector(page, 'Thursday')).toHaveValue('preferred')
    release()
    await expectSaved(page, slug, 'preferred')
    await expect(selector(page, 'Thursday')).toHaveValue('preferred')
  })

  // /planning/ui/component-preference/choice-change/set
  test('two saves answered in the other order show the value of the answer that came last', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [['thursday', '10:00', '13:00']])
    const answers: (() => Promise<void>)[] = []
    await page.route('**/availability/preferences/**', async (route) => {
      const response = await route.fetch()
      await new Promise<void>((resolve) =>
        answers.push(async () => {
          await route.fulfill({ response })
          resolve()
        }),
      )
    })

    await selector(page, 'Thursday').selectOption({ label: 'Preferred' })
    await expect.poll(() => answers.length).toBe(1)
    await selector(page, 'Thursday').selectOption({ label: 'Possible' })
    await expect.poll(() => answers.length).toBe(2)
    await expect(selector(page, 'Thursday')).toHaveValue('possible')
    await answers[1]()
    await answers[0]()

    await expect(selector(page, 'Thursday')).toHaveValue('preferred')
  })

  // /planning/ui/component-preference/choice-change/set
  test('while another save runs, an answer shows the value it saved at once', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [['thursday', '10:00', '13:00']])
    const answers = await holdSaves(page)
    await selector(page, 'Thursday').selectOption({ label: 'Preferred' })
    await expect.poll(() => answers.length).toBe(1)
    await selector(page, 'Thursday').selectOption({ label: 'Possible' })
    await expect.poll(() => answers.length).toBe(2)
    await expect(selector(page, 'Thursday')).toHaveValue('possible')

    await answers[0]()

    await expect(selector(page, 'Thursday')).toHaveValue('preferred')
    await answers[1]()
    await expect(selector(page, 'Thursday')).toHaveValue('possible')
  })

  // /planning/ui/component-preference/choice-change/failed
  // /planning/ui/page-my-availability/failed
  test('while another save runs, a failed one shows the value saved last at once', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [['thursday', '10:00', '13:00']])
    const answers = await holdSaves(page)
    await selector(page, 'Thursday').selectOption({ label: 'Preferred' })
    await expect.poll(() => answers.length).toBe(1)
    await selector(page, 'Thursday').selectOption({ label: 'Possible' })
    await expect.poll(() => answers.length).toBe(2)

    await answers[1](500)

    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(selector(page, 'Thursday')).toHaveValue('')
    await answers[0]()
    await expect(selector(page, 'Thursday')).toHaveValue('preferred')
  })

  // /planning/ui/page-my-availability/saved
  test('a save that works clears the error of a failed one', async ({ page, request }) => {
    await openAvailability(page, request, [['thursday', '10:00', '13:00']])
    await page.route('**/availability/preferences/**', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )
    await selector(page, 'Thursday').selectOption({ label: 'Preferred' })
    const error = page.locator('main').getByText(GENERIC).filter({ visible: true })
    await expect(error).toBeVisible()
    await page.unroute('**/availability/preferences/**')

    await selector(page, 'Thursday').selectOption({ label: 'Possible' })

    await expect(error).toHaveCount(0)
    await expect(selector(page, 'Thursday')).toHaveValue('possible')
  })

  // /planning/ui/component-preference/choice-change/failed
  // /planning/ui/page-my-availability/failed
  test('a failed "—" puts the selector back on the value saved last', async ({ page, request }) => {
    const slug = await openAvailability(page, request, [['thursday', '10:00', '13:00']])
    await selector(page, 'Thursday').selectOption({ label: 'Preferred' })
    await expectSaved(page, slug, 'preferred')
    await page.route('**/availability/preferences/**', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )

    await selector(page, 'Thursday').selectOption({ label: '—' })

    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(selector(page, 'Thursday')).toHaveValue('preferred')
  })
})

test.describe('My availability: the absences dialogs refuse', () => {
  const cases = [
    { name: 'last before first', first: '2037-11-16', last: '2037-11-15', message: ORDER },
    { name: 'last before today', first: inDays(-7), last: inDays(-1), message: PAST },
    {
      name: 'dates another absence covers',
      first: '2037-11-12',
      last: '2037-11-20',
      message: OVERLAP,
    },
  ]
  for (const { name, first, last, message } of cases) {
    // /planning/ui/dialog-add-an-absence/submit/dates
    // /planning/ui/dialog-add-an-absence/submit/past
    // /planning/ui/dialog-add-an-absence/submit/overlap
    test(`Add an absence with ${name} says so in the dialog, which stays open`, async ({
      page,
      request,
    }) => {
      await openAvailability(page, request, [], { absences: [NOV] })

      const dialog = await openAddAbsence(page)
      await from(dialog).fill(first)
      await to(dialog).fill(last)
      await dialog.getByRole('button', { name: 'Add absence' }).click()

      await expect(dialog.getByText(message, { exact: true })).toBeVisible()
      await expect(dialog.getByText(GENERIC).filter({ visible: true })).toHaveCount(0)
      await expect(from(dialog)).toHaveValue(first)
      await expect(line(page, NOV_SHOWN)).toHaveCount(1)
      await expect(page.locator('main').getByRole('listitem').filter({ hasText: '–' })).toHaveCount(
        1,
      )
    })

    // /planning/ui/dialog-edit-the-absence/submit/dates
    // /planning/ui/dialog-edit-the-absence/submit/past
    // /planning/ui/dialog-edit-the-absence/submit/overlap
    test(`Edit the absence with ${name} says so in the dialog, which stays open`, async ({
      page,
      request,
    }) => {
      await openAvailability(page, request, [], { absences: [NOV, DEC] })

      const dialog = await openEditAbsence(page, DEC_SHOWN)
      await from(dialog).fill(first)
      await to(dialog).fill(last)
      await dialog.getByRole('button', { name: 'Save' }).click()

      await expect(dialog.getByText(message, { exact: true })).toBeVisible()
      await expect(dialog.getByText(GENERIC).filter({ visible: true })).toHaveCount(0)
      await expect(to(dialog)).toHaveValue(last)
      await expect(line(page, DEC_SHOWN)).toHaveCount(1)
    })
  }

  // /planning/ui/dialog-add-an-absence/error
  // /planning/ui/dialog-add-an-absence/submit/dates
  test('Add an absence opened again shows no message of the earlier try', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [])
    let dialog = await openAddAbsence(page)
    await from(dialog).fill('2037-11-16')
    await to(dialog).fill('2037-11-15')
    await dialog.getByRole('button', { name: 'Add absence' }).click()
    await expect(dialog.getByText(ORDER, { exact: true })).toBeVisible()
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    dialog = await openAddAbsence(page)

    await expect(dialog.getByText(ORDER, { exact: true })).toBeHidden()
  })

  // /planning/ui/dialog-edit-the-absence/error
  // /common/ui/general/failed
  test('Edit the absence opened again after a failure shows no error', async ({
    page,
    request,
  }) => {
    await openAvailability(page, request, [], { absences: [NOV, DEC] })
    await page.route('**/edit', (route) => route.fulfill({ status: 500, body: 'failure' }))
    let dialog = await openEditAbsence(page, DEC_SHOWN)
    await dialog.getByRole('button', { name: 'Save' }).click()
    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    dialog = await openEditAbsence(page, DEC_SHOWN)

    await expect(dialog.getByText(GENERIC)).toBeHidden()
  })
})

const WEEKDAY_NAMES = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MONTH_NAMES = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
]
const EVERY_DAY = [
  'monday',
  'tuesday',
  'wednesday',
  'thursday',
  'friday',
  'saturday',
  'sunday',
].map((weekday) => [weekday, '10:00', '13:00'] as [string, string, string])

/** The registration from 10:00 to 13:00 `days` from today in Paris, as the confirmation lists it. */
function registrationIn(days: number) {
  const day = new Date(`${inDays(days)}T12:00:00`)
  return `${WEEKDAY_NAMES[day.getDay()]} ${day.getDate()} ${MONTH_NAMES[day.getMonth()]} ${day.getFullYear()}, 10:00–13:00`
}

function asked(page: Page, registrations: string[]) {
  const question = `You are registered during this absence: ${registrations.join('; ')}. Cancel these registrations?`
  return page.getByRole('dialog', { name: question, exact: true })
}

/** The user's registration `days` from today, as My associations lists it. */
async function listedOnMyAssociations(page: Page, days: number) {
  await page.goto('/')
  await datastarReady(page)
  return page
    .locator('main')
    .getByRole('listitem')
    .filter({ hasText: registrationIn(days) })
    .filter({ hasNot: page.getByRole('list') })
    .filter({ visible: true })
}

test.describe('My availability: registrations during a new absence', () => {
  // /planning/ui/page-my-availability/ask
  // /planning/ui/page-my-availability/cancel-dialog
  // /planning/ui/dialog-cancel-the-registrations/question
  // /planning/ui/dialog-cancel-the-registrations/confirm-click
  // /planning/ui/dialog-cancel-the-registrations/confirm-click/cancelled
  // /planning/operations/cancel-registrations/cancelled
  test('adding an absence over registrations asks; "Yes, cancel them" cancels them', async ({
    page,
    request,
  }) => {
    const slug = await openAvailability(page, request, EVERY_DAY)
    for (const days of [2, 3, 5])
      await signUpFor(page.request, slug, inDays(days), '10:00', '13:00')

    const dialog = await openAddAbsence(page)
    await from(dialog).fill(inDays(2))
    await to(dialog).fill(inDays(4))
    await dialog.getByRole('button', { name: 'Add absence' }).click()

    await expect(dialog).toBeHidden()
    const confirmation = asked(page, [registrationIn(2), registrationIn(3)])
    await expect(confirmation).toBeVisible()
    await confirmation.getByRole('button', { name: 'Yes, cancel them' }).click()
    await expect(confirmation).toBeHidden()
    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toHaveCount(0)
    await expect(await listedOnMyAssociations(page, 2)).toHaveCount(0)
    await expect(await listedOnMyAssociations(page, 3)).toHaveCount(0)
    await expect(await listedOnMyAssociations(page, 5)).toHaveCount(1)
  })

  for (const way of ['Keep them', 'Escape']) {
    // /planning/ui/dialog-cancel-the-registrations/keep
    // /common/ui/general/confirmation
    // /common/ui/general/close
    test(`${way} closes the confirmation, changing nothing`, async ({ page, request }) => {
      const slug = await openAvailability(page, request, EVERY_DAY)
      await signUpFor(page.request, slug, inDays(2), '10:00', '13:00')

      const dialog = await openAddAbsence(page)
      await from(dialog).fill(inDays(2))
      await to(dialog).fill(inDays(2))
      await dialog.getByRole('button', { name: 'Add absence' }).click()

      const confirmation = asked(page, [registrationIn(2)])
      await expect(confirmation).toBeVisible()
      if (way === 'Escape') await page.keyboard.press('Escape')
      else await confirmation.getByRole('button', { name: 'Keep them' }).click()
      await expect(confirmation).toBeHidden()
      await expect(await listedOnMyAssociations(page, 2)).toHaveCount(1)
    })
  }

  // /planning/ui/page-my-availability/ask
  // /planning/operations/cancel-registrations/cancelled
  test('editing an absence asks about the registrations it now covers, and cancels only those', async ({
    page,
    request,
  }) => {
    const slug = await openAvailability(page, request, EVERY_DAY)
    await addAbsence(page.request, slug, inDays(2), inDays(2))
    for (const days of [2, 3]) await signUpFor(page.request, slug, inDays(days), '10:00', '13:00')
    await page.reload()
    await datastarReady(page)

    const dialog = await openEditAbsence(page, registrationIn(2).split(',')[0])
    await to(dialog).fill(inDays(3))
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog).toBeHidden()
    const confirmation = asked(page, [registrationIn(3)])
    await expect(confirmation).toBeVisible()
    await confirmation.getByRole('button', { name: 'Yes, cancel them' }).click()
    await expect(confirmation).toBeHidden()
    await expect(await listedOnMyAssociations(page, 3)).toHaveCount(0)
    await expect(await listedOnMyAssociations(page, 2)).toHaveCount(1)
  })

  // /planning/ui/dialog-cancel-the-registrations/error
  // /common/ui/general/failed
  test('when "Yes, cancel them" fails: the generic error in the confirmation', async ({
    page,
    request,
  }) => {
    const slug = await openAvailability(page, request, EVERY_DAY)
    await signUpFor(page.request, slug, inDays(2), '10:00', '13:00')
    const dialog = await openAddAbsence(page)
    await from(dialog).fill(inDays(2))
    await to(dialog).fill(inDays(2))
    await dialog.getByRole('button', { name: 'Add absence' }).click()
    const confirmation = asked(page, [registrationIn(2)])
    await expect(confirmation).toBeVisible()
    await page.route('**/cancel-registrations', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )

    await confirmation.getByRole('button', { name: 'Yes, cancel them' }).click()

    await expect(confirmation.getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(await listedOnMyAssociations(page, 2)).toHaveCount(1)
  })
})
