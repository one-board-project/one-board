import { authTokens, type AuthTokens } from './authTokens'

const FALLBACK_MESSAGE = 'Something went wrong. Please try again.'
const UNREACHABLE_MESSAGE = 'Could not reach the server. Check your connection and try again.'
const SESSION_ENDED_MESSAGE = 'Your session has ended. Please sign in again.'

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

/** Pass `body` as a function if it holds a token, so that a retry sends the renewed one. */
export function apiPost<T>(path: string, body?: unknown, options?: RequestOptions): Promise<T> {
  return request<T>('POST', path, body, options)
}

async function request<T>(
  method: string,
  path: string,
  body: unknown,
  { auth = true }: RequestOptions = {},
): Promise<T> {
  const attempt = (access?: string) =>
    send(method, path, typeof body === 'function' ? body() : body, access)

  const access = auth ? authTokens.get()?.access : undefined
  let response = await attempt(access)
  if (response.status === 401 && access) response = await attempt(await renewAccess(access))

  if (!response.ok) throw await toApiError(response)
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

async function send(
  method: string,
  path: string,
  body: unknown,
  access?: string,
): Promise<Response> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (access) headers.Authorization = `Bearer ${access}`

  try {
    return await fetch(`/api${path}`, { method, headers, body: JSON.stringify(body) })
  } catch {
    throw new ApiError(0, UNREACHABLE_MESSAGE)
  }
}

let renewal: Promise<string> | undefined

/**
 * Returns a new access token in place of `expired`. A refresh token works only once, so
 * requests share one renewal, and a lock makes other tabs wait and use its result.
 */
function renewAccess(expired: string): Promise<string> {
  const renew = () => exchangeRefreshToken(expired)
  // Browsers offer locks only on HTTPS and localhost.
  renewal ??= (navigator.locks?.request('oneboard.renew-access', renew) ?? renew()).finally(() => {
    renewal = undefined
  })
  return renewal
}

async function exchangeRefreshToken(expired: string): Promise<string> {
  const current = authTokens.get()
  if (!current) throw new ApiError(401, SESSION_ENDED_MESSAGE)
  if (current.access !== expired) return current.access

  const response = await send('POST', '/auth/token/refresh/', { refresh: current.refresh })
  const rejected = response.status === 400 || response.status === 401
  if (!response.ok && !rejected) throw await toApiError(response)

  const renewed = rejected ? null : ((await response.json()) as AuthTokens)
  // The user may have signed out, or in again, while this was on its way.
  const unchanged = authTokens.get()?.refresh === current.refresh
  if (!renewed || !unchanged) {
    if (unchanged) authTokens.clear()
    throw new ApiError(401, SESSION_ENDED_MESSAGE)
  }
  authTokens.set(renewed)
  return renewed.access
}

/** Reads `{ detail: "..." }` or `{ field: ["...", "..."] }`, the two shapes the backend sends. */
async function toApiError(response: Response): Promise<ApiError> {
  const body: unknown = await response.json().catch(() => null)
  if (typeof body !== 'object' || body === null || Array.isArray(body)) {
    return new ApiError(response.status, FALLBACK_MESSAGE)
  }

  const { detail, non_field_errors: general, ...fields } = body as Record<string, unknown>
  // Next to `detail` there are only technical extras, such as an error code.
  if (joinMessages(detail)) return new ApiError(response.status, joinMessages(detail))

  const fieldErrors: FieldErrors = {}
  for (const [field, value] of Object.entries(fields)) {
    const text = joinMessages(value)
    if (text) fieldErrors[field] = text
  }

  const message = joinMessages(general) || Object.values(fieldErrors)[0] || FALLBACK_MESSAGE
  return new ApiError(response.status, message, fieldErrors)
}

function joinMessages(value: unknown): string {
  const messages = Array.isArray(value) ? value : [value]
  return messages.filter((message) => typeof message === 'string').join(' ')
}
