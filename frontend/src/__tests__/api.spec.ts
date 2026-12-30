import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError, apiGet, apiPost } from '../services/api'
import { authTokens } from '../services/authTokens'

const tokens = { access: 'access-1', refresh: 'refresh-1' }
const renewed = { access: 'access-2', refresh: 'refresh-2' }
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

    authTokens.set(tokens)
    reply(200, {})
    await apiGet('/auth/me/')
    expect(sent().headers.get('Authorization')).toBe('Bearer access-1')

    authTokens.clear()
    reply(200, {})
    await apiGet('/auth/me/')
    expect(sent().headers.has('Authorization')).toBe(false)
  })

  it('leaves the token out of public requests', async () => {
    authTokens.set(tokens)
    reply(201, {})
    await apiPost('/auth/register/', {}, { auth: false })
    expect(sent().headers.has('Authorization')).toBe(false)
  })

  it('reads a general error', async () => {
    reply(401, { detail: 'Email or password is incorrect.', code: 'extra' })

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
  describe('when the access token has expired', () => {
    const paths = () => fetchMock.mock.calls.map(([url]) => url)
    beforeEach(() => authTokens.set(tokens))

    it('renews it and repeats the request', async () => {
      reply(401, { detail: 'Expired.' })
      reply(200, renewed)
      reply(200, { id: 1 })

      expect(await apiGet('/things/')).toEqual({ id: 1 })
      expect(paths()).toEqual(['/api/things/', '/api/auth/token/refresh/', '/api/things/'])
      expect(fetchMock.mock.calls[1]?.[1]?.body).toBe('{"refresh":"refresh-1"}')
      expect(sent().headers.get('Authorization')).toBe('Bearer access-2')
      expect(authTokens.get()).toEqual(renewed)
    })

    it('renews it once for requests sent together', async () => {
      fetchMock.mockImplementation(async (url, init) => {
        if (url === '/api/auth/token/refresh/') return new Response(JSON.stringify(renewed))
        const current = new Headers(init?.headers).get('Authorization') === 'Bearer access-2'
        return new Response('{}', { status: current ? 200 : 401 })
      })

      await Promise.all([apiGet('/a/'), apiGet('/b/'), apiGet('/c/')])
      expect(paths().filter((url) => url === '/api/auth/token/refresh/')).toHaveLength(1)
    })

    it('uses the tokens another tab has already renewed', async () => {
      fetchMock.mockImplementationOnce(async () => {
        authTokens.set(renewed)
        return new Response('{}', { status: 401 })
      })
      reply(200, {})

      await apiGet('/things/')
      expect(paths()).toEqual(['/api/things/', '/api/things/'])
      expect(sent().headers.get('Authorization')).toBe('Bearer access-2')
    })

    it('ends the session when the refresh token is rejected', async () => {
      reply(401, { detail: 'Expired.' })
      reply(401, { detail: 'Token is blacklisted.', code: 'token_not_valid' })

      const error = await failure(apiGet('/things/'))
      expect(error.status).toBe(401)
      expect(error.message).toBe('Your session has ended. Please sign in again.')
      expect(authTokens.get()).toBeNull()
    })

    it('keeps the session when renewing fails for another reason', async () => {
      reply(401, { detail: 'Expired.' })
      reply(500)

      expect((await failure(apiGet('/things/'))).status).toBe(500)
      expect(authTokens.get()).toEqual(tokens)
    })

    it('stays signed out if the user signs out while renewing', async () => {
      reply(401, { detail: 'Expired.' })
      fetchMock.mockImplementationOnce(async () => {
        authTokens.clear()
        return new Response(JSON.stringify(renewed))
      })

      expect((await failure(apiGet('/things/'))).status).toBe(401)
      expect(authTokens.get()).toBeNull()
    })
  })
})
