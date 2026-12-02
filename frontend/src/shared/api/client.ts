export class ApiError extends Error {
  constructor(readonly status: number, message: string) {
    super(message)
  }
}

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api/v1${path}`, { ...options, credentials: 'same-origin' })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const message = typeof body?.detail === 'string' ? body.detail : body?.message
    throw new ApiError(response.status, typeof message === 'string'
      ? message : 'Не удалось выполнить запрос. Попробуйте ещё раз.')
  }
  if (response.status === 204) return undefined as T
  return response.json()
}

export function post(data?: unknown): RequestInit {
  if (data === undefined) return { method: 'POST' }
  return { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }
}

export function errorMessage(error: unknown) {
  return error instanceof ApiError ? error.message : 'Не удалось связаться с сервером. Попробуйте ещё раз.'
}
