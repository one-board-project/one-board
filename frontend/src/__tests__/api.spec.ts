import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError, apiGet, apiPost } from '../services/api'
import { authToken } from '../services/authToken'

const fetchMock = vi.fn<typeof fetch>()

function reply(status: number, body?: unknown) {
  fetchMock.mockResolvedValueOnce(
    new Response(body === undefined ? null : JSON.stringify(body), { status }),
  )
}

/** The options given to the latest fetch call. */
function sent() {
  const init = fetchMock.mock.lastCall?.[1]
  return { ...init, headers: new Headers(init?.headers) }
}

async function failure(request: Promise<unknown>): Promise<ApiError> {
  const error = await request.then(
    () => undefined,
    (cause: unknown) => cause,
  )
  expect(error).toBeInstanceOf(ApiError)
  return error as ApiError
}

describe('API client', () => {
  beforeEach(() => {
    localStorage.clear()
    fetchMock.mockReset()
    vi.stubGlobal('fetch', fetchMock)
  })
  afterEach(() => vi.unstubAllGlobals())

  it('posts JSON and returns the reply', async () => {
    reply(201, { id: 1 })

    expect(await apiPost('/things/', { name: 'Ada' })).toEqual({ id: 1 })
    expect(fetchMock.mock.lastCall?.[0]).toBe('/api/things/')
    expect(sent().method).toBe('POST')
    expect(sent().body).toBe('{"name":"Ada"}')
    expect(sent().headers.get('Content-Type')).toBe('application/json')
  })

  it('accepts an empty reply', async () => {
    reply(204)

    expect(await apiPost('/auth/logout/')).toBeUndefined()
    expect(sent().body).toBeUndefined()
    expect(sent().headers.has('Content-Type')).toBe(false)
  })

  it('sends the token only while there is one', async () => {
    reply(200, {})
    await apiGet('/auth/me/')
    expect(sent().headers.has('Authorization')).toBe(false)

    authToken.set('abc')
    reply(200, {})
    await apiGet('/auth/me/')
    expect(sent().headers.get('Authorization')).toBe('Token abc')

    authToken.clear()
    reply(200, {})
    await apiGet('/auth/me/')
    expect(sent().headers.has('Authorization')).toBe(false)
  })

  it('leaves the token out of public requests', async () => {
    authToken.set('outdated')
    reply(201, {})
    await apiPost('/auth/register/', {}, { auth: false })
    expect(sent().headers.has('Authorization')).toBe(false)
  })

  it('reads a general error', async () => {
    reply(401, { detail: 'Email or password is incorrect.' })

    const error = await failure(apiPost('/auth/login/', {}))
    expect(error.status).toBe(401)
    expect(error.message).toBe('Email or password is incorrect.')
    expect(error.fieldErrors).toEqual({})
  })

  it('reads errors for each field', async () => {
    reply(400, {
      email: ['Enter a valid email address.'],
      password: ['This password is too short.', 'This password is too common.'],
    })

    const error = await failure(apiPost('/auth/register/', {}))
    expect(error.message).toBe('Enter a valid email address.')
    expect(error.fieldErrors).toEqual({
      email: 'Enter a valid email address.',
      password: 'This password is too short. This password is too common.',
    })
  })

  it('keeps errors about the whole form out of the fields', async () => {
    reply(400, { non_field_errors: ['These details do not match.'] })

    const error = await failure(apiPost('/things/', {}))
    expect(error.message).toBe('These details do not match.')
    expect(error.fieldErrors).toEqual({})
  })

  it('falls back to a plain message when the error is not JSON', async () => {
    fetchMock.mockResolvedValueOnce(new Response('<h1>Server Error</h1>', { status: 500 }))

    const error = await failure(apiGet('/auth/me/'))
    expect(error.status).toBe(500)
    expect(error.message).toBe('Something went wrong. Please try again.')
  })

  it('says when the server cannot be reached', async () => {
    fetchMock.mockRejectedValueOnce(new TypeError('Failed to fetch'))

    const error = await failure(apiGet('/auth/me/'))
    expect(error.status).toBe(0)
    expect(error.message).toContain('Could not reach the server.')
  })
})
