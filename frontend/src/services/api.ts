import { authToken } from './authToken'

const FALLBACK_MESSAGE = 'Something went wrong. Please try again.'
const UNREACHABLE_MESSAGE = 'Could not reach the server. Check your connection and try again.'

/** Messages by backend field name, such as `full_name`. */
export type FieldErrors = Record<string, string>

export class ApiError extends Error {
  constructor(
    /** The HTTP status, or 0 when the server could not be reached. */
    public readonly status: number,
    message: string,
    public readonly fieldErrors: FieldErrors = {},
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

interface RequestOptions {
  /**
   * Set to false for public endpoints: the backend rejects an outdated token
   * even where no token is needed.
   */
  auth?: boolean
}

export function apiGet<T>(path: string, options?: RequestOptions): Promise<T> {
  return request<T>('GET', path, undefined, options)
}

export function apiPost<T>(path: string, body?: unknown, options?: RequestOptions): Promise<T> {
  return request<T>('POST', path, body, options)
}

async function request<T>(
  method: string,
  path: string,
  body: unknown,
  { auth = true }: RequestOptions = {},
): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const token = auth ? authToken.get() : null
  if (token) headers.Authorization = `Token ${token}`

  let response: Response
  try {
    response = await fetch(`/api${path}`, { method, headers, body: JSON.stringify(body) })
  } catch {
    throw new ApiError(0, UNREACHABLE_MESSAGE)
  }

  if (!response.ok) throw await toApiError(response)
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

/** Reads `{ detail: "..." }` or `{ field: ["...", "..."] }`, the two shapes the backend sends. */
async function toApiError(response: Response): Promise<ApiError> {
  const body: unknown = await response.json().catch(() => null)
  if (typeof body !== 'object' || body === null || Array.isArray(body)) {
    return new ApiError(response.status, FALLBACK_MESSAGE)
  }

  const { detail, non_field_errors: general, ...fields } = body as Record<string, unknown>
  const fieldErrors: FieldErrors = {}
  for (const [field, value] of Object.entries(fields)) {
    const text = joinMessages(value)
    if (text) fieldErrors[field] = text
  }

  const message =
    joinMessages(detail) ||
    joinMessages(general) ||
    Object.values(fieldErrors)[0] ||
    FALLBACK_MESSAGE
  return new ApiError(response.status, message, fieldErrors)
}

function joinMessages(value: unknown): string {
  const messages = Array.isArray(value) ? value : [value]
  return messages.filter((message) => typeof message === 'string').join(' ')
}
