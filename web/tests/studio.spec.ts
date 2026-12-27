import { expect, test, type Page } from '@playwright/test'

// The UI suite runs against a fresh server without downloading model weights.
// Only model readiness is simulated. The offline pipeline has its own Python test.
async function openStudio(page: Page) {
  await page.route('**/api/status', async (route) => {
    const response = await route.fetch()
    await route.fulfill({ response, json: { ...(await response.json()), models: true } })
  })
  await page.goto('/')
  await expect(page.getByRole('button', { name: 'Iniciar dublagem' })).toBeEnabled()
}

test('orienta a instalação quando os modelos estão ausentes', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('alert')).toContainText('Execute iniciar.sh')
  await expect(page.getByRole('button', { name: 'Iniciar dublagem' })).toBeDisabled()
})

test('abre o estúdio local, as vozes e o histórico', async ({ page }, testInfo) => {
  await openStudio(page)
  await expect(page.getByRole('heading', { name: 'Nova dublagem' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Modo local' })).toBeVisible()
  await page.evaluate(() => document.fonts.ready)
  await page.screenshot({
    path: testInfo.outputPath('studio.png'),
    fullPage: true,
    animations: 'disabled',
  })
  await page.getByRole('button', { name: 'Vozes', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Biblioteca de vozes' })).toBeVisible()
  for (const name of ['Dora', 'Alex', 'Santa']) {
    await expect(page.getByText(name, { exact: true }).first()).toBeVisible()
  }
  await page.getByRole('button', { name: 'Histórico', exact: true }).click()
  await expect(page.getByText('Seu histórico está vazio')).toBeVisible()
})

test('rejeita um link externo na aba YouTube em tela pequena', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await openStudio(page)
  await page.getByRole('button', { name: 'YouTube', exact: true }).click()
  await expect(page).toHaveURL(/#youtube$/)
  const submit = page.getByRole('button', { name: 'Baixar vídeo' })
  await expect(submit).toBeDisabled()
  await page.getByLabel('Link do YouTube').fill('https://example.org/video')
  await submit.click()
  await expect(page.getByRole('alert')).toContainText('Use um link de um vídeo do YouTube')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
})
