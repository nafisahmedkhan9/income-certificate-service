export interface FieldIssue {
  field?: string
  type?: string
  category?: string
  state?: string
}

/** Every failed request becomes an ApiError. `code` selects the translated message. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    readonly issues: FieldIssue[] = [],
  ) {
    super(code)
    this.name = 'ApiError'
  }
}

let onSessionLost: () => void = () => {}

/** Called when a request finds that the session has ended. */
export function setSessionLostHandler(handler: () => void) {
  onSessionLost = handler
}

interface Options {
  method?: 'GET' | 'POST' | 'PUT'
  body?: unknown
  form?: FormData
  signal?: AbortSignal
}

export async function request<T>(path: string, options: Options = {}): Promise<T> {
  const { method = 'GET', body, form, signal } = options
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method,
      signal,
      credentials: 'same-origin',
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: form ?? (body === undefined ? undefined : JSON.stringify(body)),
    })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new ApiError(0, 'NETWORK_ERROR')
  }
  if (response.status === 204) return undefined as T

  const data = await response.json().catch(() => null)
  if (response.ok && data !== null) return data as T

  // A proxy answers without our error format when the backend is down.
  const error = new ApiError(response.status, data?.code ?? 'NETWORK_ERROR', data?.errors ?? [])
  if (error.code === 'NOT_AUTHENTICATED') onSessionLost()
  throw error
}

export function toQuery(params: Record<string, string | number | string[] | undefined>): string {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (Array.isArray(value)) value.forEach((item) => query.append(key, item))
    else if (value !== undefined && value !== '') query.set(key, String(value))
  }
  const text = query.toString()
  return text ? `?${text}` : ''
}
