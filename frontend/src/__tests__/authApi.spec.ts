import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { apiAuthService } from '../services/auth/api'
import { authTokens } from '../services/authTokens'

const tokens = { access: 'access-1', refresh: 'refresh-1' }
const fetchMock = vi.fn<typeof fetch>()
const account = { fullName: 'Ada Obi', email: 'ada@example.test', password: 'not-a-real-one' }
const apiUser = {
  id: 1,
  pseudonym: 'teal_finch25',
  full_name: 'Ada Obi',
  email: 'ada@example.test',
}
const user = {
  fullName: 'Ada Obi',
  email: 'ada@example.test',
  pseudonym: 'teal_finch25',
  emailVerified: false,
}

function reply(status: number, body?: unknown) {
  fetchMock.mockResolvedValueOnce(
    new Response(body === undefined ? null : JSON.stringify(body), { status }),
  )
}

describe('auth service', () => {
  beforeEach(() => {
    localStorage.clear()
    fetchMock.mockReset()
    vi.stubGlobal('fetch', fetchMock)
  })
  afterEach(() => vi.unstubAllGlobals())

  it('registers an account and keeps its tokens', async () => {
    reply(201, { ...tokens, user: apiUser })

    expect(await apiAuthService.signUp(account)).toEqual(user)
    expect(authTokens.get()).toEqual(tokens)
    const [url, init] = fetchMock.mock.lastCall ?? []
    expect(url).toBe('/api/auth/register/')
    expect(JSON.parse(String(init?.body))).toEqual({
      full_name: 'Ada Obi',
      email: 'ada@example.test',
      password: 'not-a-real-one',
    })
  })

  it('names signup errors after the form fields', async () => {
    reply(400, { full_name: ['Too long.'], password: ['Too common.'] })

    await expect(apiAuthService.signUp(account)).rejects.toMatchObject({
      status: 400,
      fieldErrors: { fullName: 'Too long.', password: 'Too common.' },
    })
    expect(authTokens.get()).toBeNull()
  })

  it('signs in with email and password and keeps the tokens', async () => {
    reply(200, { ...tokens, user: apiUser })

    const credentials = { email: account.email, password: account.password }
    expect(await apiAuthService.signIn(credentials)).toEqual(user)
    const [url, init] = fetchMock.mock.lastCall ?? []
    expect(url).toBe('/api/auth/login/')
    expect(JSON.parse(String(init?.body))).toEqual(credentials)
    expect(authTokens.get()).toEqual(tokens)
  })

  it('does not start a session or try to renew one when the password is wrong', async () => {
    // Left over from an earlier session: it must not be sent, nor trigger a renewal.
    authTokens.set(tokens)
    reply(401, { detail: 'Email or password is incorrect.' })

    await expect(apiAuthService.signIn(account)).rejects.toMatchObject({
      status: 401,
      message: 'Email or password is incorrect.',
    })
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(new Headers(fetchMock.mock.lastCall?.[1]?.headers).has('Authorization')).toBe(false)
  })

  it('exchanges a Google ID token for a session', async () => {
    reply(200, { ...tokens, user: apiUser })

    expect(await apiAuthService.signInWithGoogle('google-token')).toEqual(user)
    expect(fetchMock.mock.lastCall?.[0]).toBe('/api/auth/google/')
    expect(fetchMock.mock.lastCall?.[1]?.body).toBe('{"id_token":"google-token"}')
    expect(authTokens.get()).toEqual(tokens)
  })

  it('restores the session from the saved tokens', async () => {
    authTokens.set(tokens)
    reply(200, apiUser)

    expect(await apiAuthService.currentUser()).toEqual(user)
    expect(fetchMock.mock.lastCall?.[0]).toBe('/api/auth/me/')
  })

  it('does not ask the server when there are no tokens', async () => {
    expect(await apiAuthService.currentUser()).toBeNull()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('drops rejected tokens but keeps them after a server problem', async () => {
    authTokens.set(tokens)
    reply(500)
    await expect(apiAuthService.currentUser()).rejects.toMatchObject({ status: 500 })
    expect(authTokens.get()).toEqual(tokens)

    reply(401, { detail: 'Expired.' })
    reply(401, { detail: 'Token is blacklisted.' })
    expect(await apiAuthService.currentUser()).toBeNull()
    expect(authTokens.get()).toBeNull()
  })

  it('signs out on the server, and on this device even if that fails', async () => {
    authTokens.set(tokens)
    reply(204)
    await apiAuthService.signOut()
    expect(fetchMock.mock.lastCall?.[0]).toBe('/api/auth/logout/')
    expect(fetchMock.mock.lastCall?.[1]?.body).toBe('{"refresh":"refresh-1"}')
    expect(new Headers(fetchMock.mock.lastCall?.[1]?.headers).get('Authorization')).toBe(
      'Bearer access-1',
    )
    expect(authTokens.get()).toBeNull()

    authTokens.set(tokens)
    fetchMock.mockRejectedValueOnce(new TypeError('Failed to fetch'))
    await apiAuthService.signOut()
    expect(authTokens.get()).toBeNull()
  })
  it('revokes the renewed refresh token when signing out renews the session', async () => {
    authTokens.set(tokens)
    reply(401, { detail: 'Expired.' })
    reply(200, { access: 'access-2', refresh: 'refresh-2' })
    reply(204)
    await apiAuthService.signOut()

    expect(fetchMock.mock.lastCall?.[0]).toBe('/api/auth/logout/')
    expect(fetchMock.mock.lastCall?.[1]?.body).toBe('{"refresh":"refresh-2"}')
    expect(authTokens.get()).toBeNull()
  })
})
