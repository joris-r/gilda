import { expect, test, type APIRequestContext, type Locator, type Page } from '@playwright/test'
import {
  addClosure,
  allowClipboard,
  copied,
  addMember,
  addSlot as createSlot,
  createAssociation,
  setPeriod,
  signedIn,
  userIdOf,
  datastarReady,
  DATASTAR,
} from './helpers'

const GENERIC = 'Something went wrong. Try again.'
const EXISTS = 'This slot already exists.'
const DELETE_THURSDAY = 'Delete the slot Thursday 10:00–13:00?'

type Setup = {
  closures?: [string, string, string?][]
  period?: [string, string]
  members?: string[]
}

/** Alice signs in on `page`, creates an association with `slots` and `setup`, and opens its Slots. */
async function openSlots(
  page: Page,
  request: APIRequestContext,
  slots: [string, string, string][] = [],
  setup: Setup = {},
) {
  await signedIn(page, request)
  const slug = await createAssociation(page.request)
  for (const [weekday, start, end] of slots)
    await createSlot(page.request, slug, weekday, start, end)
  for (const [first, last, label] of setup.closures ?? [])
    await addClosure(page.request, slug, first, last, label)
  if (setup.period) await setPeriod(page.request, slug, ...setup.period)
  for (const displayName of setup.members ?? []) await addMember(page.request, slug, displayName)
  await page.goto(`/association/${slug}/slots`)
  await datastarReady(page)
  await expect(
    page.locator('header nav').getByRole('link', { name: 'Slots', exact: true }),
  ).toHaveAttribute('aria-current', 'page')
  return slug
}

function line(page: Page, text: string) {
  return page.locator('main').getByRole('listitem').filter({ hasText: text })
}

function day(dialog: Locator) {
  return dialog.getByRole('combobox', { name: /^Day/ })
}

function from(dialog: Locator) {
  return dialog.getByLabel('From', { exact: true })
}

function to(dialog: Locator) {
  return dialog.getByLabel('To', { exact: true })
}

async function openAdd(page: Page) {
  await page.getByRole('button', { name: 'Add a slot' }).click()
  const dialog = page.getByRole('dialog', { name: 'Add a slot' })
  await expect(dialog).toBeVisible()
  return dialog
}

/** Adds a slot through the dialog "Add a slot", and waits for it to close. */
async function addSlot(page: Page, weekday: string, start: string, end: string) {
  const dialog = await openAdd(page)
  await day(dialog).selectOption({ label: weekday })
  await from(dialog).fill(start)
  await to(dialog).fill(end)
  await dialog.getByRole('button', { name: 'Add slot' }).click()
  await expect(dialog).toBeHidden()
}

async function openEdit(page: Page, text: string) {
  await line(page, text).getByRole('button', { name: 'Edit the slot' }).click()
  const dialog = page.getByRole('dialog', { name: 'Edit the slot' })
  await expect(dialog).toBeVisible()
  return dialog
}

async function askToDelete(page: Page, text: string, question: string) {
  await line(page, text).getByRole('button', { name: 'Delete the slot' }).click()
  const confirmation = page.getByRole('dialog', { name: question })
  await expect(confirmation).toBeVisible()
  return confirmation
}

test.describe('Slots: Add a slot', () => {
  // /planning/operations/add-slot/added
  test('adds a slot although Datastar starts late, once the page is ready', async ({
    page,
    request,
  }) => {
    await signedIn(page, request)
    const slug = await createAssociation(page.request)
    await page.route('**/static/datastar.js', async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 1500))
      await route.continue()
    })
    await page.goto(`/association/${slug}/slots`, { waitUntil: 'commit' })
    await expect(page.locator('body[data-ready]')).toHaveCount(0)
    await datastarReady(page)

    await addSlot(page, 'Thursday', '10:00', '13:00')

    await expect(line(page, 'Thursday 10:00–13:00')).toBeVisible()
  })

  // /planning/ui/page-slots/add-slot-click
  test('opens with From at 09:00 and To at 10:00', async ({ page, request }) => {
    await openSlots(page, request)

    const dialog = await openAdd(page)

    await expect(from(dialog)).toHaveValue('09:00')
    await expect(to(dialog)).toHaveValue('10:00')
  })

  // The To given first, the From set next, and the To it gives.
  for (const [move, end, start, moved] of [
    ['later', '10:00', '14:15', '15:15'],
    ['earlier', '10:00', '07:30', '08:30'],
    ['after To was changed', '12:00', '10:00', '13:00'],
    ['past midnight', '10:00', '23:30', '00:30'],
    ['back past midnight', '00:30', '08:00', '23:30'],
  ]) {
    // /planning/ui/dialog-add-a-slot/start-change
    test(`changing From moves To by the same amount, ${move}`, async ({ page, request }) => {
      await openSlots(page, request)
      const dialog = await openAdd(page)
      await to(dialog).fill(end)

      await from(dialog).fill(start)

      await expect(to(dialog)).toHaveValue(moved)
    })
  }

  // /planning/ui/dialog-add-a-slot/start-change
  test('From emptied then set again moves To from the last time of From', async ({
    page,
    request,
  }) => {
    await openSlots(page, request)
    const dialog = await openAdd(page)
    await from(dialog).fill('11:00')
    await expect(to(dialog)).toHaveValue('12:00')

    await from(dialog).fill('')
    await from(dialog).fill('14:00')

    await expect(to(dialog)).toHaveValue('15:00')
  })

  // /planning/ui/dialog-add-a-slot/start-change
  test('an empty To stays empty when From changes', async ({ page, request }) => {
    await openSlots(page, request)
    const dialog = await openAdd(page)
    await to(dialog).fill('')

    await from(dialog).fill('14:00')

    await expect(from(dialog)).toHaveValue('14:00')
    await expect(to(dialog)).toHaveValue('')
  })

  // /planning/ui/dialog-add-a-slot/submit
  // /planning/ui/dialog-add-a-slot/submit/added
  // /planning/ui/page-slots/show/shown
  // /planning/operations/add-slot/added
  // /planning/ui/page-slots/slots
  test('adding closes the dialog and shows the slot', async ({ page, request }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']])

    await addSlot(page, 'Friday', '16:00', '19:00')

    await expect(line(page, 'Friday')).toContainText('16:00–19:00')
    await expect(line(page, 'Thursday')).toContainText('10:00–13:00')
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Friday')).toContainText('16:00–19:00')
  })

  // /planning/ui/page-slots/add-slot-click
  test('after a slot is added, the next dialog opens with its Day, From and To', async ({
    page,
    request,
  }) => {
    await openSlots(page, request)
    await addSlot(page, 'Friday', '16:00', '19:00')

    const dialog = await openAdd(page)

    await expect(day(dialog)).toHaveValue('friday')
    await expect(from(dialog)).toHaveValue('16:00')
    await expect(to(dialog)).toHaveValue('19:00')
  })

  // /planning/ui/dialog-add-a-slot/start-change
  // /planning/ui/page-slots/add-slot-click
  test('in the next dialog, To moves with From from the values shown', async ({
    page,
    request,
  }) => {
    await openSlots(page, request)
    await addSlot(page, 'Friday', '14:00', '18:00')

    const dialog = await openAdd(page)
    await from(dialog).fill('15:00')

    await expect(to(dialog)).toHaveValue('19:00')
  })

  // /planning/ui/page-slots/add-slot-click
  test('the slot added last sets the next dialog', async ({ page, request }) => {
    await openSlots(page, request)
    await addSlot(page, 'Friday', '09:00', '13:00')
    await addSlot(page, 'Saturday', '14:00', '17:30')

    const dialog = await openAdd(page)

    await expect(day(dialog)).toHaveValue('saturday')
    await expect(from(dialog)).toHaveValue('14:00')
    await expect(to(dialog)).toHaveValue('17:30')
  })

  // /planning/ui/page-slots/add-slot-click
  test('after a refused slot, Add a slot still opens at 09:00–10:00', async ({ page, request }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']])
    const refused = await openAdd(page)
    await day(refused).selectOption({ label: 'Thursday' })
    await from(refused).fill('10:00')
    await to(refused).fill('13:00')
    await refused.getByRole('button', { name: 'Add slot' }).click()
    await expect(refused.getByText(EXISTS, { exact: true })).toBeVisible()
    await refused.getByRole('button', { name: 'Cancel' }).click()

    const dialog = await openAdd(page)

    await expect(from(dialog)).toHaveValue('09:00')
    await expect(to(dialog)).toHaveValue('10:00')
  })

  // /planning/ui/page-slots/add-slot-click
  test('after a slot is edited, Add a slot still opens at 09:00–10:00', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']])
    const edit = await openEdit(page, 'Thursday')
    await day(edit).selectOption({ label: 'Friday' })
    await edit.getByRole('button', { name: 'Save' }).click()
    await expect(edit).toBeHidden()

    const dialog = await openAdd(page)

    await expect(from(dialog)).toHaveValue('09:00')
    await expect(to(dialog)).toHaveValue('10:00')
  })

  for (const way of ['Cancel', 'the close button', 'Escape']) {
    // /common/ui/general/close
    test(`${way} closes it, changing nothing`, async ({ page, request }) => {
      await openSlots(page, request)
      const dialog = await openAdd(page)
      await day(dialog).selectOption({ label: 'Friday' })
      await from(dialog).fill('16:00')
      await to(dialog).fill('19:00')

      if (way === 'Cancel') await dialog.getByRole('button', { name: 'Cancel' }).click()
      else if (way === 'Escape') await page.keyboard.press('Escape')
      else await dialog.getByRole('button', { name: 'Close' }).click()

      await expect(dialog).toBeHidden()
      await page.reload()
      await datastarReady(page)
      await expect(line(page, 'Friday')).toHaveCount(0)
    })
  }

  // /planning/ui/page-slots/add-slot-click
  // /planning/ui/dialog-add-a-slot/start-change
  // /common/ui/general/close
  test('opened again after Cancel, it opens at 09:00–10:00, and To moves from there', async ({
    page,
    request,
  }) => {
    await openSlots(page, request)
    let dialog = await openAdd(page)
    await from(dialog).fill('16:00')
    await to(dialog).fill('19:00')
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    dialog = await openAdd(page)

    await expect(from(dialog)).toHaveValue('09:00')
    await expect(to(dialog)).toHaveValue('10:00')
    await from(dialog).fill('11:00')
    await expect(to(dialog)).toHaveValue('12:00')
  })

  // /planning/ui/dialog-add-a-slot/submit/exists
  // /common/ui/general/failure
  // /planning/operations/add-slot/exists
  test('a slot the association already has: the dialog stays open, with its message', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']])

    const dialog = await openAdd(page)
    await day(dialog).selectOption({ label: 'Thursday' })
    await from(dialog).fill('10:00')
    await to(dialog).fill('13:00')
    await dialog.getByRole('button', { name: 'Add slot' }).click()

    await expect(dialog.getByText(EXISTS)).toBeVisible()
    await expect(dialog).toBeVisible()
    await expect(from(dialog)).toHaveValue('10:00')
    await expect(line(page, 'Thursday')).toHaveCount(1)
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /common/ui/general/kept
  test('when the server fails: the generic error in the dialog, and what was typed stays', async ({
    page,
    request,
  }) => {
    await openSlots(page, request)
    await page.route('**/slots/slots', (route) => route.fulfill({ status: 500, body: 'failure' }))

    const dialog = await openAdd(page)
    await day(dialog).selectOption({ label: 'Friday' })
    await from(dialog).fill('16:00')
    await to(dialog).fill('19:00')
    await dialog.getByRole('button', { name: 'Add slot' }).click()

    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await expect(day(dialog)).toHaveValue('friday')
    await expect(from(dialog)).toHaveValue('16:00')
    await expect(to(dialog)).toHaveValue('19:00')
  })
})

test.describe('Slots: Edit the slot', () => {
  // /planning/ui/page-slots/edit-slot-click
  // /planning/ui/dialog-edit-the-slot/day
  // /planning/ui/dialog-edit-the-slot/start
  // /planning/ui/dialog-edit-the-slot/end
  // /planning/ui/page-slots/edit-slot-dialog
  test('opens the dialog "Edit the slot", filled with the slot', async ({ page, request }) => {
    await openSlots(page, request, [
      ['thursday', '10:00', '13:00'],
      ['saturday', '14:00', '17:30'],
    ])

    const dialog = await openEdit(page, 'Saturday')

    await expect(day(dialog)).toHaveValue('saturday')
    await expect(from(dialog)).toHaveValue('14:00')
    await expect(to(dialog)).toHaveValue('17:30')
    await expect(dialog.getByRole('button', { name: 'Save' })).toBeVisible()
    await expect(dialog.getByRole('button', { name: 'Close' })).toBeVisible()
  })

  // /planning/ui/dialog-edit-the-slot/end
  test('changing From leaves To as it is', async ({ page, request }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']])
    const dialog = await openEdit(page, 'Thursday')

    await from(dialog).fill('09:00')

    await expect(to(dialog)).toHaveValue('13:00')
  })

  // /planning/ui/dialog-edit-the-slot/submit
  // /planning/ui/dialog-edit-the-slot/submit/edited
  // /planning/ui/page-slots/show/shown
  // /planning/operations/edit-slot/edited
  test('Save closes the dialog and shows the slot edited', async ({ page, request }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']])

    const dialog = await openEdit(page, 'Thursday')
    await day(dialog).selectOption({ label: 'Friday' })
    await to(dialog).fill('14:00')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog).toBeHidden()
    await expect(line(page, 'Friday')).toContainText('10:00–14:00')
    await expect(line(page, 'Thursday')).toHaveCount(0)
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Friday')).toContainText('10:00–14:00')
  })

  // /planning/ui/page-slots/edit-slot-click
  // /planning/ui/dialog-edit-the-slot/start
  // /planning/ui/dialog-edit-the-slot/end
  test('opened again after a Save, it is filled with the slot edited', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']])
    let dialog = await openEdit(page, 'Thursday')
    await to(dialog).fill('14:00')
    await dialog.getByRole('button', { name: 'Save' }).click()
    await expect(dialog).toBeHidden()

    dialog = await openEdit(page, 'Thursday')

    await expect(from(dialog)).toHaveValue('10:00')
    await expect(to(dialog)).toHaveValue('14:00')
  })

  // /planning/ui/dialog-edit-the-slot/submit/exists
  // /common/ui/general/failure
  // /planning/operations/edit-slot/exists
  test('as another slot of the association: the dialog stays open, with its message', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, [
      ['thursday', '10:00', '13:00'],
      ['saturday', '10:00', '13:00'],
    ])

    const dialog = await openEdit(page, 'Saturday')
    await day(dialog).selectOption({ label: 'Thursday' })
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText(EXISTS)).toBeVisible()
    await expect(dialog).toBeVisible()
    await expect(line(page, 'Saturday')).toHaveCount(1)
  })

  // /common/ui/general/close
  test('Cancel closes it, changing nothing', async ({ page, request }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']])

    const dialog = await openEdit(page, 'Thursday')
    await to(dialog).fill('14:00')
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    await expect(dialog).toBeHidden()
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Thursday')).toContainText('10:00–13:00')
  })

  // /planning/ui/dialog-edit-the-slot/end
  test('opened again after Cancel, it is filled with the slot', async ({ page, request }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']])
    let dialog = await openEdit(page, 'Thursday')
    await to(dialog).fill('14:00')
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    dialog = await openEdit(page, 'Thursday')

    await expect(to(dialog)).toHaveValue('13:00')
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /common/ui/general/kept
  // /planning/ui/dialog-edit-the-slot/error
  test('when the server fails: the generic error in the dialog', async ({ page, request }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']])
    await page.route('**/edit', (route) => route.fulfill({ status: 500, body: 'failure' }))

    const dialog = await openEdit(page, 'Thursday')
    await to(dialog).fill('14:00')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await expect(to(dialog)).toHaveValue('14:00')
  })
})

test.describe('Slots: Delete the slot', () => {
  // /planning/ui/page-slots/delete-slot-click
  // /planning/ui/dialog-delete-the-slot/confirm-click
  // /planning/ui/dialog-delete-the-slot/confirm-click/deleted
  // /planning/operations/delete-slot/deleted
  // /planning/ui/page-slots/show/shown
  test('Delete removes the slot', async ({ page, request }) => {
    await openSlots(page, request, [
      ['thursday', '10:00', '13:00'],
      ['saturday', '10:00', '13:00'],
    ])

    const confirmation = await askToDelete(page, 'Thursday', DELETE_THURSDAY)
    await confirmation.getByRole('button', { name: 'Delete', exact: true }).click()

    await expect(confirmation).toBeHidden()
    await expect(line(page, 'Thursday')).toHaveCount(0)
    await expect(line(page, 'Saturday')).toHaveCount(1)
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Thursday')).toHaveCount(0)
  })

  for (const way of ['Cancel', 'Escape']) {
    // /common/ui/general/close
    test(`${way} keeps the slot`, async ({ page, request }) => {
      await openSlots(page, request, [['thursday', '10:00', '13:00']])

      const confirmation = await askToDelete(page, 'Thursday', DELETE_THURSDAY)
      if (way === 'Cancel') await confirmation.getByRole('button', { name: 'Cancel' }).click()
      else await page.keyboard.press('Escape')

      await expect(confirmation).toBeHidden()
      await page.reload()
      await datastarReady(page)
      await expect(line(page, 'Thursday')).toHaveCount(1)
    })
  }

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /planning/ui/dialog-delete-the-slot/error
  test('when the server fails: the generic error in the confirmation', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']])
    await page.route('**/delete', (route) => route.abort())

    const confirmation = await askToDelete(page, 'Thursday', DELETE_THURSDAY)
    await confirmation.getByRole('button', { name: 'Delete', exact: true }).click()

    await expect(confirmation.getByText(GENERIC)).toBeVisible()
    await expect(confirmation).toContainText(DELETE_THURSDAY)
  })
})

const PERIOD_SHOWN = 'Mon 2 Nov 2026 – Wed 25 Nov 2026'
const CLEAR = 'Clear the planning period?'
const FETE = ['2037-11-14', '2037-11-14', 'Fête du quartier'] as [string, string, string]
const DELETE_FETE = 'Delete the closure "Fête du quartier"?'

function label(dialog: Locator) {
  return dialog.getByLabel('Label', { exact: true })
}

function period(page: Page) {
  return page.locator('main').getByText(PERIOD_SHOWN)
}

async function openPeriod(page: Page) {
  await page.getByRole('button', { name: 'Edit the period' }).click()
  const dialog = page.getByRole('dialog', { name: 'Planning period' })
  await expect(dialog).toBeVisible()
  return dialog
}

async function askToClear(page: Page) {
  await page.getByRole('button', { name: 'Clear the period' }).click()
  const confirmation = page.getByRole('dialog', { name: CLEAR, exact: true })
  await expect(confirmation).toBeVisible()
  return confirmation
}

async function openAddClosure(page: Page) {
  await page.getByRole('button', { name: 'Add a closure' }).click()
  const dialog = page.getByRole('dialog', { name: 'Add a closure' })
  await expect(dialog).toBeVisible()
  return dialog
}

async function openEditClosure(page: Page, text: string) {
  await line(page, text).getByRole('button', { name: 'Edit the closure' }).click()
  const dialog = page.getByRole('dialog', { name: 'Edit the closure' })
  await expect(dialog).toBeVisible()
  return dialog
}

async function askToDeleteClosure(page: Page, text: string, question: string) {
  await line(page, text).getByRole('button', { name: 'Delete the closure' }).click()
  const confirmation = page.getByRole('dialog', { name: question })
  await expect(confirmation).toBeVisible()
  return confirmation
}

test.describe('Slots: Planning period', () => {
  // /planning/ui/page-slots/edit-period-click
  // /planning/ui/dialog-planning-period/first
  // /planning/ui/dialog-planning-period/last
  test('the dialog opens filled with the period', async ({ page, request }) => {
    await openSlots(page, request, [], { period: ['2026-11-02', '2026-11-25'] })

    const dialog = await openPeriod(page)

    await expect(from(dialog)).toHaveValue('2026-11-02')
    await expect(to(dialog)).toHaveValue('2026-11-25')
  })

  // /planning/ui/dialog-planning-period/submit
  // /planning/ui/dialog-planning-period/submit/set
  // /planning/ui/page-slots/show/shown
  // /planning/operations/set-planning-period/set
  // /planning/ui/page-slots/period
  // /planning/ui/page-slots/clear-period
  test('Save closes the dialog and shows the period, with its delete icon', async ({
    page,
    request,
  }) => {
    await openSlots(page, request)
    await expect(page.getByRole('button', { name: 'Clear the period' })).toHaveCount(0)

    const dialog = await openPeriod(page)
    await from(dialog).fill('2026-11-02')
    await to(dialog).fill('2026-11-25')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog).toBeHidden()
    await expect(period(page)).toBeVisible()
    await expect(page.getByRole('button', { name: 'Clear the period' })).toBeVisible()
    await page.reload()
    await datastarReady(page)
    await expect(period(page)).toBeVisible()
  })

  // /planning/ui/page-slots/edit-period-click
  // /planning/ui/dialog-planning-period/first
  // /planning/ui/dialog-planning-period/last
  // /planning/operations/set-planning-period/set
  test('opened again after a Save, it is filled with the period saved', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, [], { period: ['2026-11-02', '2026-11-25'] })
    let dialog = await openPeriod(page)
    await to(dialog).fill('2026-11-30')
    await dialog.getByRole('button', { name: 'Save' }).click()
    await expect(dialog).toBeHidden()

    dialog = await openPeriod(page)

    await expect(from(dialog)).toHaveValue('2026-11-02')
    await expect(to(dialog)).toHaveValue('2026-11-30')
  })

  for (const way of ['Cancel', 'the close button', 'Escape']) {
    // /common/ui/general/close
    test(`${way} closes it, changing nothing`, async ({ page, request }) => {
      await openSlots(page, request, [], { period: ['2026-11-02', '2026-11-25'] })
      const dialog = await openPeriod(page)
      await to(dialog).fill('2026-11-30')

      if (way === 'Cancel') await dialog.getByRole('button', { name: 'Cancel' }).click()
      else if (way === 'Escape') await page.keyboard.press('Escape')
      else await dialog.getByRole('button', { name: 'Close' }).click()

      await expect(dialog).toBeHidden()
      await page.reload()
      await datastarReady(page)
      await expect(period(page)).toBeVisible()
    })
  }

  // /planning/ui/dialog-planning-period/last
  test('opened again after Cancel, it is filled with the period', async ({ page, request }) => {
    await openSlots(page, request, [], { period: ['2026-11-02', '2026-11-25'] })
    let dialog = await openPeriod(page)
    await to(dialog).fill('2026-11-30')
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    dialog = await openPeriod(page)

    await expect(to(dialog)).toHaveValue('2026-11-25')
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /common/ui/general/kept
  // /planning/ui/dialog-planning-period/error
  test('when the server fails: the generic error in the dialog, and what was typed stays', async ({
    page,
    request,
  }) => {
    await openSlots(page, request)
    await page.route('**/slots/period', (route) => route.fulfill({ status: 500, body: 'failure' }))

    const dialog = await openPeriod(page)
    await from(dialog).fill('2026-11-02')
    await to(dialog).fill('2026-11-25')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await expect(from(dialog)).toHaveValue('2026-11-02')
    await expect(to(dialog)).toHaveValue('2026-11-25')
  })

  // /planning/ui/page-slots/clear-period
  // /planning/ui/page-slots/clear-period-click
  // /planning/ui/dialog-clear-the-period/confirm-click
  // /planning/ui/dialog-clear-the-period/confirm-click/cleared
  // /planning/ui/page-slots/show/shown
  // /planning/operations/clear-planning-period/cleared
  test('Clear removes the period and its delete icon', async ({ page, request }) => {
    await openSlots(page, request, [], { period: ['2026-11-02', '2026-11-25'] })

    const confirmation = await askToClear(page)
    await confirmation.getByRole('button', { name: 'Clear', exact: true }).click()

    await expect(confirmation).toBeHidden()
    await expect(period(page)).toHaveCount(0)
    await expect(page.getByRole('button', { name: 'Clear the period' })).toHaveCount(0)
    await page.reload()
    await datastarReady(page)
    await expect(period(page)).toHaveCount(0)
  })

  for (const way of ['Cancel', 'Escape']) {
    // /common/ui/general/close
    test(`${way} keeps the period`, async ({ page, request }) => {
      await openSlots(page, request, [], { period: ['2026-11-02', '2026-11-25'] })

      const confirmation = await askToClear(page)
      if (way === 'Cancel') await confirmation.getByRole('button', { name: 'Cancel' }).click()
      else await page.keyboard.press('Escape')

      await expect(confirmation).toBeHidden()
      await page.reload()
      await datastarReady(page)
      await expect(period(page)).toBeVisible()
    })
  }

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /planning/ui/dialog-clear-the-period/error
  test('when Clear fails: the generic error in the confirmation', async ({ page, request }) => {
    await openSlots(page, request, [], { period: ['2026-11-02', '2026-11-25'] })
    await page.route('**/period/clear', (route) => route.abort())

    const confirmation = await askToClear(page)
    await confirmation.getByRole('button', { name: 'Clear', exact: true }).click()

    await expect(confirmation.getByText(GENERIC)).toBeVisible()
  })
})

test.describe('Slots: Add a closure', () => {
  // /planning/ui/page-slots/add-closure-click
  // /planning/ui/dialog-add-a-closure/submit
  // /planning/ui/dialog-add-a-closure/submit/added
  // /planning/ui/page-slots/show/shown
  // /planning/operations/add-closure/added
  // /planning/ui/page-slots/closures
  test('adding closes the dialog and shows the closure', async ({ page, request }) => {
    await openSlots(page, request, [], {
      closures: [['2037-12-24', '2038-01-01', "Fêtes de fin d'année"]],
    })

    const dialog = await openAddClosure(page)
    await from(dialog).fill('2037-11-14')
    await to(dialog).fill('2037-11-14')
    await label(dialog).fill('Fête du quartier')
    await dialog.getByRole('button', { name: 'Add closure' }).click()

    await expect(dialog).toBeHidden()
    await expect(line(page, 'Fête du quartier')).toContainText('Sat 14 Nov 2037')
    await expect(line(page, "Fêtes de fin d'année")).toBeVisible()
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Fête du quartier')).toContainText('Sat 14 Nov 2037')
  })

  // /planning/operations/add-closure/added
  // /planning/ui/page-slots/closures
  test('without a label, the closure shows its dates', async ({ page, request }) => {
    await openSlots(page, request)

    const dialog = await openAddClosure(page)
    await from(dialog).fill('2037-12-24')
    await to(dialog).fill('2038-01-01')
    await dialog.getByRole('button', { name: 'Add closure' }).click()

    await expect(dialog).toBeHidden()
    await expect(line(page, 'Thu 24 Dec 2037 – Fri 1 Jan 2038')).toBeVisible()
  })

  for (const way of ['Cancel', 'the close button', 'Escape']) {
    // /common/ui/general/close
    test(`${way} closes it, changing nothing`, async ({ page, request }) => {
      await openSlots(page, request)
      const dialog = await openAddClosure(page)
      await from(dialog).fill('2037-11-14')
      await to(dialog).fill('2037-11-14')
      await label(dialog).fill('Fête du quartier')

      if (way === 'Cancel') await dialog.getByRole('button', { name: 'Cancel' }).click()
      else if (way === 'Escape') await page.keyboard.press('Escape')
      else await dialog.getByRole('button', { name: 'Close' }).click()

      await expect(dialog).toBeHidden()
      await page.reload()
      await datastarReady(page)
      await expect(line(page, 'Fête du quartier')).toHaveCount(0)
    })
  }

  // /planning/ui/dialog-add-a-closure/first
  // /planning/ui/dialog-add-a-closure/last
  // /planning/ui/dialog-add-a-closure/label
  test('opened again after Cancel, its fields are empty', async ({ page, request }) => {
    await openSlots(page, request)
    let dialog = await openAddClosure(page)
    await from(dialog).fill('2037-11-14')
    await label(dialog).fill('Fête du quartier')
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    dialog = await openAddClosure(page)

    await expect(from(dialog)).toHaveValue('')
    await expect(to(dialog)).toHaveValue('')
    await expect(label(dialog)).toHaveValue('')
  })

  // /planning/ui/dialog-add-a-closure/first
  // /planning/ui/dialog-add-a-closure/label
  test('opened again after adding, its fields are empty', async ({ page, request }) => {
    await openSlots(page, request)
    let dialog = await openAddClosure(page)
    await from(dialog).fill('2037-11-14')
    await to(dialog).fill('2037-11-14')
    await label(dialog).fill('Fête du quartier')
    await dialog.getByRole('button', { name: 'Add closure' }).click()
    await expect(dialog).toBeHidden()

    dialog = await openAddClosure(page)

    await expect(from(dialog)).toHaveValue('')
    await expect(label(dialog)).toHaveValue('')
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /common/ui/general/kept
  test('when the server fails: the generic error in the dialog, and what was typed stays', async ({
    page,
    request,
  }) => {
    await openSlots(page, request)
    await page.route('**/slots/closures', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )

    const dialog = await openAddClosure(page)
    await from(dialog).fill('2037-11-14')
    await to(dialog).fill('2037-11-14')
    await label(dialog).fill('Fête du quartier')
    await dialog.getByRole('button', { name: 'Add closure' }).click()

    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await expect(from(dialog)).toHaveValue('2037-11-14')
    await expect(label(dialog)).toHaveValue('Fête du quartier')
  })
})

test.describe('Slots: Edit the closure', () => {
  // /planning/ui/page-slots/edit-closure-click
  // /planning/ui/dialog-edit-the-closure/first
  // /planning/ui/dialog-edit-the-closure/last
  // /planning/ui/dialog-edit-the-closure/label
  // /planning/ui/page-slots/edit-closure-dialog
  test('opens the dialog "Edit the closure", filled with the closure', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, [], {
      closures: [FETE, ['2037-12-24', '2038-01-01', "Fêtes de fin d'année"]],
    })

    const dialog = await openEditClosure(page, "Fêtes de fin d'année")

    await expect(from(dialog)).toHaveValue('2037-12-24')
    await expect(to(dialog)).toHaveValue('2038-01-01')
    await expect(label(dialog)).toHaveValue("Fêtes de fin d'année")
    await expect(dialog.getByRole('button', { name: 'Save' })).toBeVisible()
    await expect(dialog.getByRole('button', { name: 'Close' })).toBeVisible()
  })

  // /planning/ui/dialog-edit-the-closure/label
  test('a closure without a label opens with an empty Label', async ({ page, request }) => {
    await openSlots(page, request, [], { closures: [['2037-11-14', '2037-11-14']] })

    const dialog = await openEditClosure(page, 'Sat 14 Nov 2037')

    await expect(label(dialog)).toHaveValue('')
  })

  // /planning/ui/dialog-edit-the-closure/submit
  // /planning/ui/dialog-edit-the-closure/submit/edited
  // /planning/ui/page-slots/show/shown
  // /planning/operations/edit-closure/edited
  test('Save closes the dialog and shows the closure edited', async ({ page, request }) => {
    await openSlots(page, request, [], { closures: [FETE] })

    const dialog = await openEditClosure(page, 'Fête du quartier')
    await to(dialog).fill('2037-11-15')
    await label(dialog).fill('Fête élargie')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog).toBeHidden()
    await expect(line(page, 'Fête élargie')).toContainText('Sat 14 Nov 2037 – Sun 15 Nov 2037')
    await expect(line(page, 'Fête du quartier')).toHaveCount(0)
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Fête élargie')).toContainText('Sat 14 Nov 2037 – Sun 15 Nov 2037')
  })

  // /planning/ui/page-slots/edit-closure-click
  // /planning/ui/dialog-edit-the-closure/label
  test('opened again after a Save, it is filled with the closure edited', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, [], { closures: [FETE] })
    let dialog = await openEditClosure(page, 'Fête du quartier')
    await label(dialog).fill('Fête élargie')
    await dialog.getByRole('button', { name: 'Save' }).click()
    await expect(dialog).toBeHidden()

    dialog = await openEditClosure(page, 'Fête élargie')

    await expect(label(dialog)).toHaveValue('Fête élargie')
  })

  // /common/ui/general/close
  test('Cancel closes it, changing nothing', async ({ page, request }) => {
    await openSlots(page, request, [], { closures: [FETE] })

    const dialog = await openEditClosure(page, 'Fête du quartier')
    await label(dialog).fill('Fête élargie')
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    await expect(dialog).toBeHidden()
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Fête du quartier')).toHaveCount(1)
  })

  // /planning/ui/dialog-edit-the-closure/label
  test('opened again after Cancel, it is filled with the closure', async ({ page, request }) => {
    await openSlots(page, request, [], { closures: [FETE] })
    let dialog = await openEditClosure(page, 'Fête du quartier')
    await label(dialog).fill('Fête élargie')
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    dialog = await openEditClosure(page, 'Fête du quartier')

    await expect(label(dialog)).toHaveValue('Fête du quartier')
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /common/ui/general/kept
  // /planning/ui/dialog-edit-the-closure/error
  test('when the server fails: the generic error in the dialog', async ({ page, request }) => {
    await openSlots(page, request, [], { closures: [FETE] })
    await page.route('**/edit', (route) => route.fulfill({ status: 500, body: 'failure' }))

    const dialog = await openEditClosure(page, 'Fête du quartier')
    await label(dialog).fill('Fête élargie')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText(GENERIC)).toBeVisible()
    await expect(label(dialog)).toHaveValue('Fête élargie')
  })
})

test.describe('Slots: Delete the closure', () => {
  // /planning/ui/page-slots/delete-closure-click
  // /planning/ui/dialog-delete-the-closure/confirm-click
  // /planning/ui/dialog-delete-the-closure/confirm-click/deleted
  // /planning/ui/page-slots/show/shown
  // /planning/operations/delete-closure/deleted
  test('Delete removes the closure', async ({ page, request }) => {
    await openSlots(page, request, [], {
      closures: [FETE, ['2037-12-24', '2038-01-01', "Fêtes de fin d'année"]],
    })

    const confirmation = await askToDeleteClosure(page, 'Fête du quartier', DELETE_FETE)
    await confirmation.getByRole('button', { name: 'Delete', exact: true }).click()

    await expect(confirmation).toBeHidden()
    await expect(line(page, 'Fête du quartier')).toHaveCount(0)
    await expect(line(page, "Fêtes de fin d'année")).toHaveCount(1)
    await page.reload()
    await datastarReady(page)
    await expect(line(page, 'Fête du quartier')).toHaveCount(0)
  })

  // /planning/ui/page-slots/delete-closure-click
  // /planning/ui/dialog-delete-the-closure/question
  test('asks with the label, quotes included', async ({ page, request }) => {
    await openSlots(page, request, [], {
      closures: [['2037-12-24', '2038-01-01', "Fêtes de fin d'année"]],
    })

    await askToDeleteClosure(
      page,
      "Fêtes de fin d'année",
      'Delete the closure "Fêtes de fin d\'année"?',
    )
  })

  // /planning/ui/page-slots/delete-closure-click
  // /planning/ui/dialog-delete-the-closure/question
  test('without a label, asks with the dates', async ({ page, request }) => {
    await openSlots(page, request, [], { closures: [['2037-11-14', '2037-11-14']] })

    await askToDeleteClosure(page, 'Sat 14 Nov 2037', 'Delete the closure of Sat 14 Nov 2037?')
  })

  for (const way of ['Cancel', 'Escape']) {
    // /common/ui/general/close
    test(`${way} keeps the closure`, async ({ page, request }) => {
      await openSlots(page, request, [], { closures: [FETE] })

      const confirmation = await askToDeleteClosure(page, 'Fête du quartier', DELETE_FETE)
      if (way === 'Cancel') await confirmation.getByRole('button', { name: 'Cancel' }).click()
      else await page.keyboard.press('Escape')

      await expect(confirmation).toBeHidden()
      await page.reload()
      await datastarReady(page)
      await expect(line(page, 'Fête du quartier')).toHaveCount(1)
    })
  }

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /planning/ui/dialog-delete-the-closure/error
  test('when the server fails: the generic error in the confirmation', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, [], { closures: [FETE] })
    await page.route('**/delete', (route) => route.abort())

    const confirmation = await askToDeleteClosure(page, 'Fête du quartier', DELETE_FETE)
    await confirmation.getByRole('button', { name: 'Delete', exact: true }).click()

    await expect(confirmation.getByText(GENERIC)).toBeVisible()
    await expect(confirmation).toContainText(DELETE_FETE)
  })
})

function preferences(page: Page) {
  return page
    .locator('main section')
    .filter({ has: page.getByRole('heading', { name: "Members' preferences" }) })
}

/** The selector of `member` in the column `column` (0 for the first slot) of Members' preferences. */
function cell(page: Page, member: string, column: number) {
  return preferences(page)
    .getByRole('row')
    .filter({ hasText: member })
    .getByRole('combobox')
    .nth(column)
}

/** Waits for the preference saved for `member` in the column `column` to be `value` ('' for none), as another page shows it. */
async function expectSaved(
  page: Page,
  slug: string,
  member: string,
  column: number,
  value: string,
) {
  const other = await page.context().newPage()
  await expect(async () => {
    await other.goto(`/association/${slug}/slots`)
    await datastarReady(other)
    await expect(cell(other, member, column)).toHaveValue(value, { timeout: 1000 })
  }).toPass()
  await other.close()
}

test.describe("Slots: Members' preferences", () => {
  // /planning/ui/component-preference/choice-change
  // /planning/operations/set-preference/set
  test('choosing a value saves it at once', async ({ page, request }) => {
    const slug = await openSlots(
      page,
      request,
      [
        ['thursday', '10:00', '13:00'],
        ['saturday', '10:00', '13:00'],
      ],
      { members: ['Bruno'] },
    )

    await cell(page, 'Bruno', 1).selectOption({ label: 'Unavailable' })

    await expectSaved(page, slug, 'Bruno', 1, 'unavailable')
    await page.reload()
    await datastarReady(page)
    await expect(cell(page, 'Bruno', 1)).toHaveValue('unavailable')
    await expect(cell(page, 'Bruno', 0)).toHaveValue('')
    await expect(cell(page, 'Alice', 1)).toHaveValue('')
  })

  // /planning/ui/component-preference/choice-change
  // /planning/operations/set-preference/deleted
  // /planning/ui/component-preference/choice-change/deleted
  test('"—" deletes it', async ({ page, request }) => {
    const slug = await openSlots(page, request, [['thursday', '10:00', '13:00']], {
      members: ['Bruno'],
    })
    await cell(page, 'Bruno', 0).selectOption({ label: 'Possible' })
    await expectSaved(page, slug, 'Bruno', 0, 'possible')

    await cell(page, 'Bruno', 0).selectOption({ label: '—' })

    await expectSaved(page, slug, 'Bruno', 0, '')
    await page.reload()
    await datastarReady(page)
    await expect(cell(page, 'Bruno', 0)).toHaveValue('')
  })

  // /planning/ui/component-members-preferences/show
  // /planning/ui/component-members-preferences/show/shown
  // /planning/ui/component-members-preferences/grid
  test('a slot added shows its column at once', async ({ page, request }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']], { members: ['Bruno'] })

    await addSlot(page, 'Saturday', '10:00', '13:00')

    await expect(preferences(page).getByText('Sat 10:00–13:00')).toBeVisible()
    await expect(
      preferences(page).getByRole('row').filter({ hasText: 'Bruno' }).getByRole('combobox'),
    ).toHaveCount(2)
  })

  // /planning/ui/component-members-preferences/show
  // /planning/ui/component-members-preferences/show/shown
  // /planning/ui/component-members-preferences/grid
  // /planning/operations/delete-slot/deleted
  test('a slot deleted leaves its column at once', async ({ page, request }) => {
    await openSlots(
      page,
      request,
      [
        ['thursday', '10:00', '13:00'],
        ['saturday', '10:00', '13:00'],
      ],
      { members: ['Bruno'] },
    )

    const confirmation = await askToDelete(page, 'Thursday', DELETE_THURSDAY)
    await confirmation.getByRole('button', { name: 'Delete', exact: true }).click()

    await expect(confirmation).toBeHidden()
    await expect(preferences(page).getByText('Thu 10:00–13:00')).toHaveCount(0)
    await expect(
      preferences(page).getByRole('row').filter({ hasText: 'Bruno' }).getByRole('combobox'),
    ).toHaveCount(1)
  })

  // /planning/ui/component-preference/choice-change/failed
  // /planning/ui/component-members-preferences/failed
  // /planning/ui/component-members-preferences/error
  test('when the server fails: the generic error', async ({ page, request }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']], { members: ['Bruno'] })
    await page.route('**/slots/preferences/**', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )

    await cell(page, 'Bruno', 0).selectOption({ label: 'Preferred' })

    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toBeVisible()
  })
})

const REPLACE = 'Replace the share link? The current link no longer shows the Schedule.'
const REVOKE = 'Revoke the share link? It no longer shows the Schedule.'

function shareLink(page: Page) {
  return page.locator('main').getByText(/\/shared\/[\w-]+/)
}

/** The share link that Slots shows. */
async function shownLink(page: Page) {
  const text = (await shareLink(page).textContent()) ?? ''
  const match = /https?:\/\/\S+\/shared\/[\w-]+/.exec(text)
  expect(match).not.toBeNull()
  return match![0]
}

/** Creates the share link when there is none, and returns it. */
async function createLink(page: Page) {
  await page.getByRole('button', { name: 'Create a share link' }).click()
  await expect(shareLink(page)).toBeVisible()
  return shownLink(page)
}

async function askToReplace(page: Page) {
  await page.getByRole('button', { name: 'Create a share link' }).click()
  const confirmation = page.getByRole('dialog', { name: REPLACE, exact: true })
  await expect(confirmation).toBeVisible()
  return confirmation
}

async function askToRevoke(page: Page) {
  await page.getByRole('button', { name: 'Revoke the share link' }).click()
  const confirmation = page.getByRole('dialog', { name: REVOKE, exact: true })
  await expect(confirmation).toBeVisible()
  return confirmation
}

test.describe('Slots: Share link', () => {
  // /planning/ui/page-slots/create-click
  // /planning/ui/page-slots/create-click/created
  // /planning/ui/page-slots/show/shown
  // /planning/operations/create-share-link/created
  // /planning/ui/page-slots/link
  // /planning/ui/page-slots/copy
  test('without a link, "Create a share link" creates it at once and shows it', async ({
    page,
    request,
  }) => {
    await openSlots(page, request)
    await expect(shareLink(page)).toHaveCount(0)

    await page.getByRole('button', { name: 'Create a share link' }).click()

    await expect(page.getByRole('dialog', { name: REPLACE, exact: true })).toBeHidden()
    await expect(shareLink(page)).toBeVisible()
    await expect(page.getByRole('button', { name: 'Copy', exact: true })).toBeVisible()
    const link = await shownLink(page)
    await page.reload()
    await datastarReady(page)
    expect(await shownLink(page)).toBe(link)
  })

  // /planning/ui/page-slots/copy-click
  // /planning/ui/page-slots/copied
  test('"Copy" copies the link and shows "Link copied."', async ({ page, request }) => {
    await allowClipboard(page)
    await openSlots(page, request)
    const link = await createLink(page)

    await page.getByRole('button', { name: 'Copy', exact: true }).click()

    await expect(page.getByText('Link copied.')).toBeVisible()
    expect(await copied(page)).toBe(link)
  })

  // /planning/ui/page-shared-schedule/show/schedule
  test('the link opens the Shared schedule', async ({ page, request, browser }) => {
    await openSlots(page, request)
    const link = await createLink(page)

    const visitor = await browser.newPage()
    await visitor.goto(link)
    await datastarReady(visitor)

    await expect(visitor.locator('header')).toContainText('Jardin partagé')
    await expect(visitor.locator('main').getByRole('button', { name: 'More weeks' })).toBeVisible()
    await visitor.close()
  })

  // /planning/ui/page-slots/replace-click
  // /planning/ui/dialog-replace-the-share-link/confirm-click
  // /planning/ui/dialog-replace-the-share-link/confirm-click/created
  // /planning/ui/page-slots/show/shown
  // /planning/operations/create-share-link/created
  // /planning/ui/page-shared-schedule/invalid
  // /planning/ui/page-slots/replace
  // /planning/ui/page-slots/replace-dialog
  test('with a link, "Create a share link" asks first; "Replace" shows a new link', async ({
    page,
    request,
    browser,
  }) => {
    await openSlots(page, request)
    const previous = await createLink(page)

    const confirmation = await askToReplace(page)
    await confirmation.getByRole('button', { name: 'Replace', exact: true }).click()

    await expect(confirmation).toBeHidden()
    await expect(async () => expect(await shownLink(page)).not.toBe(previous)).toPass()
    const visitor = await browser.newPage()
    await visitor.goto(previous)
    await datastarReady(visitor)
    await expect(visitor.getByText('This link is no longer valid.')).toBeVisible()
    await visitor.close()
  })

  for (const way of ['Cancel', 'Escape']) {
    // /common/ui/general/close
    test(`${way} keeps the link instead of replacing it`, async ({ page, request }) => {
      await openSlots(page, request)
      const link = await createLink(page)

      const confirmation = await askToReplace(page)
      if (way === 'Cancel') await confirmation.getByRole('button', { name: 'Cancel' }).click()
      else await page.keyboard.press('Escape')

      await expect(confirmation).toBeHidden()
      await page.reload()
      await datastarReady(page)
      expect(await shownLink(page)).toBe(link)
    })
  }

  // /planning/ui/page-slots/revoke-click
  // /planning/ui/dialog-revoke-the-share-link/confirm-click
  // /planning/ui/dialog-revoke-the-share-link/confirm-click/revoked
  // /planning/ui/page-slots/show/shown
  // /planning/operations/revoke-share-link/revoked
  // /planning/ui/page-slots/link
  // /planning/ui/page-slots/copy
  // /planning/ui/page-slots/revoke
  // /planning/ui/page-shared-schedule/invalid
  test('the delete icon asks first; "Revoke" shows None', async ({ page, request, browser }) => {
    await openSlots(page, request)
    const link = await createLink(page)

    const confirmation = await askToRevoke(page)
    await confirmation.getByRole('button', { name: 'Revoke', exact: true }).click()

    await expect(confirmation).toBeHidden()
    await expect(shareLink(page)).toHaveCount(0)
    await expect(
      page
        .locator('main section')
        .filter({ has: page.getByRole('heading', { name: 'Share link' }) })
        .getByText('None', { exact: true }),
    ).toBeVisible()
    await expect(page.getByRole('button', { name: 'Copy', exact: true })).toBeHidden()
    await expect(page.getByRole('button', { name: 'Revoke the share link' })).toBeHidden()
    const visitor = await browser.newPage()
    await visitor.goto(link)
    await datastarReady(visitor)
    await expect(visitor.getByText('This link is no longer valid.')).toBeVisible()
    await visitor.close()
  })

  // /planning/ui/page-slots/create-click
  // /planning/ui/page-slots/create-click/created
  test('after Revoke, "Create a share link" creates a new one at once', async ({
    page,
    request,
  }) => {
    await openSlots(page, request)
    await createLink(page)
    const confirmation = await askToRevoke(page)
    await confirmation.getByRole('button', { name: 'Revoke', exact: true }).click()
    await expect(shareLink(page)).toHaveCount(0)

    await page.getByRole('button', { name: 'Create a share link' }).click()

    await expect(page.getByRole('dialog', { name: REPLACE, exact: true })).toBeHidden()
    await expect(shareLink(page)).toBeVisible()
  })

  for (const way of ['Cancel', 'Escape']) {
    // /common/ui/general/close
    test(`${way} keeps the link instead of revoking it`, async ({ page, request }) => {
      await openSlots(page, request)
      const link = await createLink(page)

      const confirmation = await askToRevoke(page)
      if (way === 'Cancel') await confirmation.getByRole('button', { name: 'Cancel' }).click()
      else await page.keyboard.press('Escape')

      await expect(confirmation).toBeHidden()
      await page.reload()
      await datastarReady(page)
      expect(await shownLink(page)).toBe(link)
    })
  }

  // /common/ui/general/failed
  // /planning/ui/page-slots/error
  test('when Create fails: the generic error', async ({ page, request }) => {
    await openSlots(page, request)
    await page.route('**/slots/share-link', (route) => route.abort())

    await page.getByRole('button', { name: 'Create a share link' }).click()

    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(shareLink(page)).toHaveCount(0)
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /planning/ui/dialog-replace-the-share-link/error
  test('when Replace fails: the generic error in the confirmation', async ({ page, request }) => {
    await openSlots(page, request)
    await createLink(page)
    await page.route('**/slots/share-link', (route) => route.abort())

    const confirmation = await askToReplace(page)
    await confirmation.getByRole('button', { name: 'Replace', exact: true }).click()

    await expect(confirmation.getByText(GENERIC)).toBeVisible()
  })

  // /common/ui/general/failure
  // /common/ui/general/failed
  // /planning/ui/dialog-revoke-the-share-link/error
  test('when Revoke fails: the generic error in the confirmation', async ({ page, request }) => {
    await openSlots(page, request)
    await createLink(page)
    await page.route('**/share-link/revoke', (route) => route.abort())

    const confirmation = await askToRevoke(page)
    await confirmation.getByRole('button', { name: 'Revoke', exact: true }).click()

    await expect(confirmation.getByText(GENERIC)).toBeVisible()
  })
})

/** The date `days` from today in Paris, as the date field takes it. */
function inDays(days: number) {
  const today = new Date(new Date().toLocaleString('en-US', { timeZone: 'Europe/Paris' }))
  today.setHours(12, 0, 0, 0)
  today.setDate(today.getDate() + days)
  return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`
}

const DATE_ORDER = "The end date can't be before the start date."
const PAST = "The end date can't be before today."
const TIME_ORDER = 'The end time must be after the start time.'

test.describe('Slots: the dialogs refuse', () => {
  // /planning/ui/dialog-planning-period/submit/dates
  test('Planning period with To before From says so in the dialog, which stays open', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, [], { period: ['2026-11-02', '2026-11-25'] })

    const dialog = await openPeriod(page)
    await from(dialog).fill('2026-12-25')
    await to(dialog).fill('2026-12-02')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText(DATE_ORDER, { exact: true })).toBeVisible()
    await expect(dialog.getByText(GENERIC).filter({ visible: true })).toHaveCount(0)
    await expect(from(dialog)).toHaveValue('2026-12-25')
    await expect(period(page)).toBeVisible()
  })

  const closureCases = [
    { name: 'To before From', first: '2037-11-16', last: '2037-11-15', order: true },
    { name: 'To before today', first: inDays(-7), last: inDays(-1), order: false },
  ]
  for (const { name, first, last, order } of closureCases) {
    // /planning/ui/dialog-add-a-closure/submit/dates
    // /planning/ui/dialog-add-a-closure/submit/past
    test(`Add a closure with ${name} says so in the dialog, which stays open`, async ({
      page,
      request,
    }) => {
      await openSlots(page, request)

      const dialog = await openAddClosure(page)
      await from(dialog).fill(first)
      await to(dialog).fill(last)
      await dialog.getByRole('button', { name: 'Add closure' }).click()

      await expect(dialog.getByText(order ? DATE_ORDER : PAST, { exact: true })).toBeVisible()
      await expect(dialog.getByText(GENERIC).filter({ visible: true })).toHaveCount(0)
      await expect(from(dialog)).toHaveValue(first)
      await expect(
        page
          .locator('main section')
          .filter({ has: page.getByRole('heading', { name: 'Closures' }) })
          .getByText('None'),
      ).toBeVisible()
    })

    // /planning/ui/dialog-edit-the-closure/submit/dates
    // /planning/ui/dialog-edit-the-closure/submit/past
    test(`Edit the closure with ${name} says so in the dialog, which stays open`, async ({
      page,
      request,
    }) => {
      await openSlots(page, request, [], { closures: [FETE] })

      const dialog = await openEditClosure(page, 'Fête du quartier')
      await from(dialog).fill(first)
      await to(dialog).fill(last)
      await dialog.getByRole('button', { name: 'Save' }).click()

      await expect(dialog.getByText(order ? DATE_ORDER : PAST, { exact: true })).toBeVisible()
      await expect(dialog.getByText(GENERIC).filter({ visible: true })).toHaveCount(0)
      await expect(to(dialog)).toHaveValue(last)
      await expect(line(page, 'Sat 14 Nov 2037')).toHaveCount(1)
    })
  }

  // /planning/ui/dialog-add-a-slot/submit/hours
  test('Add a slot with To before From says so in the dialog, which stays open', async ({
    page,
    request,
  }) => {
    await openSlots(page, request)

    const dialog = await openAdd(page)
    await from(dialog).fill('13:00')
    await to(dialog).fill('10:00')
    await dialog.getByRole('button', { name: 'Add slot' }).click()

    await expect(dialog.getByText(TIME_ORDER, { exact: true })).toBeVisible()
    await expect(dialog.getByText(GENERIC).filter({ visible: true })).toHaveCount(0)
    await expect(to(dialog)).toHaveValue('10:00')
  })

  // /planning/ui/dialog-edit-the-slot/submit/hours
  test('Edit the slot with To before From says so in the dialog, which stays open', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, [['thursday', '10:00', '13:00']])

    const dialog = await openEdit(page, 'Thursday')
    await from(dialog).fill('14:00')
    await to(dialog).fill('13:00')
    await dialog.getByRole('button', { name: 'Save' }).click()

    await expect(dialog.getByText(TIME_ORDER, { exact: true })).toBeVisible()
    await expect(dialog.getByText(GENERIC).filter({ visible: true })).toHaveCount(0)
    await expect(line(page, 'Thursday')).toContainText('10:00–13:00')
  })

  // /planning/ui/dialog-add-a-closure/error
  // /planning/ui/dialog-add-a-closure/submit/dates
  test('Add a closure opened again shows no message of the earlier try', async ({
    page,
    request,
  }) => {
    await openSlots(page, request)
    let dialog = await openAddClosure(page)
    await from(dialog).fill('2037-11-16')
    await to(dialog).fill('2037-11-15')
    await dialog.getByRole('button', { name: 'Add closure' }).click()
    await expect(dialog.getByText(DATE_ORDER, { exact: true })).toBeVisible()
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    dialog = await openAddClosure(page)

    await expect(dialog.getByText(DATE_ORDER, { exact: true })).toBeHidden()
  })

  // /planning/ui/dialog-add-a-slot/error
  // /planning/ui/dialog-add-a-slot/submit/hours
  test('Add a slot opened again shows no message of the earlier try', async ({ page, request }) => {
    await openSlots(page, request)
    let dialog = await openAdd(page)
    await from(dialog).fill('13:00')
    await to(dialog).fill('10:00')
    await dialog.getByRole('button', { name: 'Add slot' }).click()
    await expect(dialog.getByText(TIME_ORDER, { exact: true })).toBeVisible()
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    dialog = await openAdd(page)

    await expect(dialog.getByText(TIME_ORDER, { exact: true })).toBeHidden()
  })
})

/** The browser refuses the clipboard while `window.copyRefused` holds, and copies otherwise. */
async function stubClipboard(page: Page) {
  await page.addInitScript(() => {
    const w = window as unknown as { copyRefused: boolean; copied: string }
    w.copyRefused = true
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: {
        writeText: (text: string) => {
          if (w.copyRefused) return Promise.reject(new DOMException('denied', 'NotAllowedError'))
          w.copied = text
          return Promise.resolve()
        },
      },
    })
  })
}

async function refuseCopy(page: Page, refused: boolean) {
  await page.evaluate(
    (value) => ((window as unknown as { copyRefused: boolean }).copyRefused = value),
    refused,
  )
}

const NOT_COPIED = "The link couldn't be copied. Select it to copy it."

test.describe('Slots: Copy', () => {
  // /planning/ui/page-slots/copy-click
  // /planning/ui/page-slots/copied
  test('when the browser does not copy the link, it says so, not "Link copied."', async ({
    page,
    request,
  }) => {
    await stubClipboard(page)
    await openSlots(page, request)
    await createLink(page)

    await page.getByRole('button', { name: 'Copy', exact: true }).click()

    await expect(page.getByText(NOT_COPIED, { exact: true })).toBeVisible()
    await expect(page.getByText('Link copied.')).toHaveCount(0)
  })

  // /planning/ui/page-slots/copy-click
  test('a Copy that works shows "Link copied." in place of the message of a failed one', async ({
    page,
    request,
  }) => {
    await stubClipboard(page)
    await openSlots(page, request)
    await createLink(page)
    await page.getByRole('button', { name: 'Copy', exact: true }).click()
    await expect(page.getByText(NOT_COPIED, { exact: true })).toBeVisible()

    await refuseCopy(page, false)
    await page.getByRole('button', { name: 'Copy', exact: true }).click()

    await expect(page.getByText('Link copied.')).toBeVisible()
    await expect(page.getByText(NOT_COPIED, { exact: true })).toHaveCount(0)
  })

  // /planning/ui/page-slots/copy-click
  test('a failed Copy shows its message in place of "Link copied."', async ({ page, request }) => {
    await stubClipboard(page)
    await openSlots(page, request)
    await createLink(page)
    await refuseCopy(page, false)
    await page.getByRole('button', { name: 'Copy', exact: true }).click()
    await expect(page.getByText('Link copied.')).toBeVisible()

    await refuseCopy(page, true)
    await page.getByRole('button', { name: 'Copy', exact: true }).click()

    await expect(page.getByText(NOT_COPIED, { exact: true })).toBeVisible()
    await expect(page.getByText('Link copied.')).toHaveCount(0)
  })

  // /planning/ui/page-slots/copy-click
  test('two Copy in a row show one "Link copied."', async ({ page, request }) => {
    await stubClipboard(page)
    await openSlots(page, request)
    await createLink(page)
    await refuseCopy(page, false)

    await page.getByRole('button', { name: 'Copy', exact: true }).click()
    await page.getByRole('button', { name: 'Copy', exact: true }).click()

    await expect(page.getByText('Link copied.')).toHaveCount(1)
  })

  for (const change of ['replaced', 'revoked']) {
    // /planning/ui/page-slots/link-changed
    test(`"Link copied." leaves once the link is ${change}`, async ({ page, request }) => {
      await stubClipboard(page)
      await openSlots(page, request)
      const previous = await createLink(page)
      await refuseCopy(page, false)
      await page.getByRole('button', { name: 'Copy', exact: true }).click()
      await expect(page.getByText('Link copied.')).toBeVisible()

      if (change === 'replaced') {
        const confirmation = await askToReplace(page)
        await confirmation.getByRole('button', { name: 'Replace', exact: true }).click()
        await expect(async () => expect(await shownLink(page)).not.toBe(previous)).toPass()
      } else {
        const confirmation = await askToRevoke(page)
        await confirmation.getByRole('button', { name: 'Revoke', exact: true }).click()
        await expect(shareLink(page)).toHaveCount(0)
      }

      await expect(page.getByText('Link copied.').filter({ visible: true })).toHaveCount(0)
    })
  }
})

test.describe("Slots: Members' preferences show the value saved", () => {
  const SLOTS: [string, string, string][] = [['thursday', '10:00', '13:00']]

  // /planning/ui/component-preference/choice-change
  // /planning/ui/component-preference/choice-change/failed
  // /planning/ui/component-members-preferences/failed
  test('a failed save puts the selector back on the value it opened with', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, SLOTS, { members: ['Bruno'] })
    await page.route('**/slots/preferences/**', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )

    await cell(page, 'Bruno', 0).selectOption({ label: 'Preferred' })

    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(cell(page, 'Bruno', 0)).toHaveValue('')
  })

  // /planning/ui/component-preference/choice-change
  // /planning/ui/component-preference/choice-change/failed
  // /planning/ui/component-members-preferences/failed
  test('a failed save puts the selector back on the value saved last', async ({
    page,
    request,
  }) => {
    const slug = await openSlots(page, request, SLOTS, { members: ['Bruno'] })
    await cell(page, 'Bruno', 0).selectOption({ label: 'Preferred' })
    await expectSaved(page, slug, 'Bruno', 0, 'preferred')
    await page.route('**/slots/preferences/**', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )

    await cell(page, 'Bruno', 0).selectOption({ label: 'Possible' })

    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(cell(page, 'Bruno', 0)).toHaveValue('preferred')
  })

  // /planning/ui/component-preference/choice-change
  test('while a save runs, the selector shows the value chosen', async ({ page, request }) => {
    const slug = await openSlots(page, request, SLOTS, { members: ['Bruno'] })
    let release: () => void = () => {}
    const held = new Promise<void>((resolve) => (release = resolve))
    await page.route('**/slots/preferences/**', async (route) => {
      await held
      await route.continue()
    })

    await cell(page, 'Bruno', 0).selectOption({ label: 'Preferred' })

    await expect(cell(page, 'Bruno', 0)).toHaveValue('preferred')
    release()
    await expectSaved(page, slug, 'Bruno', 0, 'preferred')
    await expect(cell(page, 'Bruno', 0)).toHaveValue('preferred')
  })

  // /planning/ui/component-preference/choice-change
  // /planning/ui/component-preference/choice-change/set
  test('two saves answered in the other order show the value of the answer that came last', async ({
    page,
    request,
  }) => {
    await openSlots(page, request, SLOTS, { members: ['Bruno'] })
    const answers: (() => Promise<void>)[] = []
    await page.route('**/slots/preferences/**', async (route) => {
      const response = await route.fetch()
      await new Promise<void>((resolve) =>
        answers.push(async () => {
          await route.fulfill({ response })
          resolve()
        }),
      )
    })

    await cell(page, 'Bruno', 0).selectOption({ label: 'Preferred' })
    await expect.poll(() => answers.length).toBe(1)
    await cell(page, 'Bruno', 0).selectOption({ label: 'Possible' })
    await expect.poll(() => answers.length).toBe(2)
    await expect(cell(page, 'Bruno', 0)).toHaveValue('possible')
    await answers[1]()
    await answers[0]()

    await expect(cell(page, 'Bruno', 0)).toHaveValue('preferred')
  })

  // /planning/ui/component-preference/choice-change
  // /planning/ui/component-preference/choice-change/failed
  // /planning/ui/component-members-preferences/failed
  test('a failed "—" puts the selector back on the value saved last', async ({ page, request }) => {
    const slug = await openSlots(page, request, SLOTS, { members: ['Bruno'] })
    await cell(page, 'Bruno', 0).selectOption({ label: 'Preferred' })
    await expectSaved(page, slug, 'Bruno', 0, 'preferred')
    await page.route('**/slots/preferences/**', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )

    await cell(page, 'Bruno', 0).selectOption({ label: '—' })

    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(cell(page, 'Bruno', 0)).toHaveValue('preferred')
  })

  // /planning/ui/component-members-preferences/saved
  test('a save that works clears the error of a failed one', async ({ page, request }) => {
    await openSlots(page, request, SLOTS, { members: ['Bruno'] })
    await page.route('**/slots/preferences/**', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )
    await cell(page, 'Bruno', 0).selectOption({ label: 'Preferred' })
    const error = page.locator('main').getByText(GENERIC).filter({ visible: true })
    await expect(error).toBeVisible()
    await page.unroute('**/slots/preferences/**')

    await cell(page, 'Bruno', 0).selectOption({ label: 'Possible' })

    await expect(error).toHaveCount(0)
    await expect(cell(page, 'Bruno', 0)).toHaveValue('possible')
  })
})

/** The page is hidden, then shown again, as when its tab is left and come back to. */
async function hideThenShow(page: Page) {
  const set = (hidden: boolean) =>
    page.evaluate((value) => {
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => value })
      Object.defineProperty(document, 'visibilityState', {
        configurable: true,
        get: () => (value ? 'hidden' : 'visible'),
      })
      document.dispatchEvent(new Event('visibilitychange'))
    }, hidden)
  await set(true)
  await set(false)
}

/** Another tab of the manager: Chloé is added, and Bruno's preference on Thursday is set to `value`. */
async function changeMembersElsewhere(page: Page, slug: string, value: string) {
  await addMember(page.request, slug, 'Chloé')
  const brunoId = await userIdOf(page.request, slug, 'Bruno')
  const slotsPage = await (await page.request.get(`/association/${slug}/slots`)).text()
  const slot = new RegExp(`member-preference-${brunoId}-([\\w-]+)`).exec(slotsPage)
  if (!slot) throw new Error('no selector of Bruno on Slots')
  const response = await page.request.post(
    `/association/${slug}/slots/preferences/${slot[1]}/${brunoId}`,
    {
      headers: DATASTAR,
      data: { value },
    },
  )
  expect(response.status()).toBe(200)
}

test.describe("Slots: Members' preferences load on opening Slots and after a slot changes", () => {
  const SLOTS: [string, string, string][] = [['thursday', '10:00', '13:00']]

  // /planning/ui/component-members-preferences/show
  test('hidden then shown again, the screen keeps the grid as it was', async ({
    page,
    request,
  }) => {
    const slug = await openSlots(page, request, SLOTS, { members: ['Bruno'] })
    await changeMembersElsewhere(page, slug, 'possible')

    await hideThenShow(page)
    // Nothing shows that the grid will not load again, so this waits a while.
    await page.waitForTimeout(500)

    await expect(cell(page, 'Bruno', 0)).toHaveValue('')
    await expect(preferences(page).getByRole('row').filter({ hasText: 'Chloé' })).toHaveCount(0)
  })

  // /planning/ui/component-members-preferences/show
  // /planning/ui/component-members-preferences/show/shown
  // /planning/ui/component-preference/choice
  // /planning/ui/component-preference/choice-change/failed
  test('a slot added shows the values as they now are, and a failed save goes back to them', async ({
    page,
    request,
  }) => {
    const slug = await openSlots(page, request, SLOTS, { members: ['Bruno'] })
    await cell(page, 'Bruno', 0).selectOption({ label: 'Unavailable' })
    await expectSaved(page, slug, 'Bruno', 0, 'unavailable')
    await changeMembersElsewhere(page, slug, 'possible')

    await addSlot(page, 'Saturday', '10:00', '13:00')

    await expect(cell(page, 'Bruno', 0)).toHaveValue('possible')
    await expect(cell(page, 'Chloé', 0)).toHaveValue('')
    await page.route('**/slots/preferences/**', (route) =>
      route.fulfill({ status: 500, body: 'failure' }),
    )
    await cell(page, 'Bruno', 0).selectOption({ label: 'Preferred' })
    await expect(page.locator('main').getByText(GENERIC).filter({ visible: true })).toBeVisible()
    await expect(cell(page, 'Bruno', 0)).toHaveValue('possible')
  })
})
