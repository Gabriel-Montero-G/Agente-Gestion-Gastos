import { expect, test } from '@playwright/test'

test('dashboard and import workflow remain usable', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Resumen mensual' })).toBeVisible()
  if (await page.getByRole('button', { name: 'Abrir menú' }).isVisible()) {
    await page.getByRole('button', { name: 'Abrir menú' }).click()
  }
  await page.getByRole('button', { name: 'Importar movimientos' }).click()
  await expect(page.getByRole('heading', { name: 'Importar movimientos' })).toBeVisible()
  await expect(page.getByLabel('Archivo bancario')).toBeVisible()
})

test('settings exposes local accounts without a secret field', async ({ page }) => {
  await page.goto('/')
  if (await page.getByRole('button', { name: 'Abrir menú' }).isVisible()) {
    await page.getByRole('button', { name: 'Abrir menú' }).click()
  }
  await page.getByRole('button', { name: 'Ajustes' }).click()
  await expect(page.getByRole('heading', { name: 'Ajustes' })).toBeVisible()
  await expect(page.getByText('La clave se lee únicamente desde LLM_API_KEY')).toBeVisible()
  await expect(page.getByLabel(/api key/i)).toHaveCount(0)
})
