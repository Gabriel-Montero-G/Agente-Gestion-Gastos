import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { App } from './App'

const dashboard = {
  month: '2026-07',
  spent_clp: 125000,
  income_clp: 850000,
  available_clp: 375000,
  consumed_bp: 2500,
  projected_clp: 250000,
  alert: null,
  stale: false,
  data_through: '2026-07-14',
  categories: [{ category: 'Alimentación', spent_clp: 125000 }],
  comparison: null,
  budget: { total_limit_clp: 500000, version: 1 },
}

function renderApp() {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL) => {
      const path = String(input)
      const body = path.includes('/dashboard/') ? dashboard : []
      return new Response(JSON.stringify(body), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    }),
  )
  return render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <App />
    </QueryClientProvider>,
  )
}

describe('App', () => {
  it('shows the monthly CLP dashboard and navigates to import', async () => {
    renderApp()
    expect(await screen.findByRole('heading', { name: 'Resumen mensual' })).toBeInTheDocument()
    expect((await screen.findAllByText('$125.000')).length).toBeGreaterThan(0)

    await userEvent.click(screen.getByRole('button', { name: 'Importar movimientos' }))
    expect(screen.getByRole('heading', { name: 'Importar movimientos' })).toBeInTheDocument()
    expect(screen.getByLabelText('Archivo bancario')).toBeInTheDocument()
  })
})
