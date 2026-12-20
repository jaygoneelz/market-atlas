import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'

const WCAG = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']
const PAGES = ['overview', 'territories', 'reps', 'actions', 'health', 'your-list', 'method']

function watchErrors(page: Page) {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('console', (m) => {
    if (m.type() === 'error') errors.push(m.text())
  })
  return errors
}

async function open(page: Page, id: string) {
  await page.goto(`#${id}`)
  await expect(page.locator('.synthetic-banner')).toBeVisible()
}

for (const id of PAGES) {
  test(`${id} loads with the synthetic banner and no errors`, async ({ page }) => {
    const errors = watchErrors(page)
    await open(page, id)
    await expect(page.locator('.tabs a[aria-current="page"]')).toHaveAttribute('href', `#${id}`)
    await expect(page.locator('main h2').first()).not.toBeEmpty()
    expect(errors).toEqual([])
  })

  test(`${id} has no WCAG 2.1 AA violations`, async ({ page }) => {
    await open(page, id)
    const { violations } = await new AxeBuilder({ page }).withTags(WCAG).analyze()
    expect(violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([])
  })
}

for (const width of [375, 768, 1440]) {
  test(`no sideways scrolling at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 })
    for (const id of PAGES) {
      await open(page, id)
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
      expect(overflow, id).toBe(0)
    }
  })
}

test('phone layout has no WCAG 2.1 AA violations', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  for (const id of ['overview', 'actions']) {
    await open(page, id)
    const { violations } = await new AxeBuilder({ page }).withTags(WCAG).analyze()
    expect(violations.map((v) => `${v.id}: ${v.nodes.length}`), id).toEqual([])
  }
})

test('approving records a local decision and shows the command to put it in the audit log', async ({ page }) => {
  await open(page, 'actions')
  const first = page.locator('.proposal').first()
  await first.getByRole('button', { name: 'Approve' }).click()
  await expect(first.locator('.decision--local')).toContainText('You approved this')
  await expect(first.locator('.command')).toContainText(/python -m atlas\.agent\.audit [0-9a-f]{12} approve/)
  await page.reload()
  await expect(page.locator('.proposal').first().locator('.decision--local')).toBeVisible()
  await page.locator('.proposal').first().getByRole('button', { name: 'Undo' }).click()
  await expect(page.locator('.proposal').first().getByRole('button', { name: 'Approve' })).toBeVisible()
})

test('rejecting needs a reason', async ({ page }) => {
  await open(page, 'actions')
  const card = page.locator('.proposal').nth(1)
  await card.getByRole('button', { name: 'Reject…' }).click()
  await card.getByRole('button', { name: 'Reject', exact: true }).click()
  await expect(card.locator('.error')).toContainText('reason')
  await card.getByLabel('Why reject it?').fill('Already supplying them through a merchant')
  await card.getByRole('button', { name: 'Reject', exact: true }).click()
  await expect(card.locator('.command')).toContainText('--reason "Already supplying them through a merchant"')
})

test('the audit log check runs in the browser', async ({ page }) => {
  await open(page, 'actions')
  await expect(page.locator('#audit-title + p')).toContainText(/recorded decision|fails its check/)
})

test('the sample customer list is matched in the browser', async ({ page }) => {
  await open(page, 'your-list')
  await page.getByRole('button', { name: 'Try a made-up sample list' }).click()
  await expect(page.getByRole('status')).toContainText(/companies read from “Company” and “Postcode”/)
  await expect(page.getByRole('table', { name: /matched to an award winner/ }).locator('tbody tr').first()).toBeVisible()
  await expect(page.getByRole('table', { name: /no match in your list/ }).locator('tbody tr').first()).toBeVisible()
})

test('a CSV without a name column is explained, not crashed on', async ({ page }) => {
  await open(page, 'your-list')
  await page.locator('#csv').setInputFiles({ name: 'bad.csv', mimeType: 'text/csv', buffer: Buffer.from('Foo,Bar\n1,2\n') })
  await expect(page.getByRole('alert')).toContainText('No company name column')
})

test('territory view switches between current and proposed headcount', async ({ page }) => {
  await open(page, 'territories')
  const firstRegion = page.getByRole('table', { name: /By region/ }).locator('tbody tr').first()
  await page.getByLabel('Proposed reps').check()
  await firstRegion.getByRole('button').click()
  await expect(page.getByRole('heading', { name: /^Territories in / })).toBeVisible()
})

test('rep list shows priorities for the chosen rep', async ({ page }) => {
  await open(page, 'reps')
  const select = page.getByLabel('Rep')
  const second = await select.locator('option').nth(1).getAttribute('value')
  await select.selectOption(second!)
  await expect(page.locator('.priority-item').first()).toBeVisible()
})
