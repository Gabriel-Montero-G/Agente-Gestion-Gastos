export type ApiError = {
  code: string
  message: string
  details: unknown
  request_id: string | null
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)
  if (!response.ok) {
    let error: ApiError
    try {
      error = (await response.json()) as ApiError
    } catch {
      error = { code: 'NETWORK_ERROR', message: 'No fue posible completar la operación.', details: null, request_id: null }
    }
    throw new Error(error.code)
  }
  return response.json() as Promise<T>
}

export function json(method: string, body: unknown): RequestInit {
  return {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }
}

export function clp(value: number | null | undefined): string {
  return `$${new Intl.NumberFormat('es-CL', { maximumFractionDigits: 0 }).format(value ?? 0)}`
}
