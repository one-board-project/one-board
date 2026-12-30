import { ApiError, apiGet, apiPost } from '@/services/api'
import { authTokens, type AuthTokens } from '@/services/authTokens'

import type { AuthService, User } from './types'

interface ApiUser {
  id: number
  pseudonym: string
  full_name: string
  email: string
}

interface SessionResponse extends AuthTokens {
  user: ApiUser
}

function toUser(user: ApiUser): User {
  return {
    fullName: user.full_name,
    email: user.email,
    pseudonym: user.pseudonym,
    // The backend does not report this yet: email verification is in the backlog.
    emailVerified: false,
  }
}

function startSession({ user, ...tokens }: SessionResponse): User {
  authTokens.set(tokens)
  return toUser(user)
}

/** Renames the backend's `full_name` errors to match the form. */
function withFormFieldNames(cause: unknown): unknown {
  if (!(cause instanceof ApiError) || !cause.fieldErrors.full_name) return cause
  const { full_name: fullName, ...others } = cause.fieldErrors
  return new ApiError(cause.status, cause.message, { fullName, ...others })
}

async function notConnected(): Promise<never> {
  throw new ApiError(503, 'This is not connected yet.')
}

export const apiAuthService: AuthService = {
  async currentUser() {
    if (!authTokens.get()) return null
    try {
      return toUser(await apiGet<ApiUser>('/auth/me/'))
    } catch (cause) {
      // Only rejected tokens are dropped. After a server problem, a reload can still restore the session.
      if (cause instanceof ApiError && cause.status === 401) {
        authTokens.clear()
        return null
      }
      throw cause
    }
  },

  async signIn({ email, password }) {
    return startSession(
      await apiPost<SessionResponse>('/auth/login/', { email, password }, { auth: false }),
    )
  },

  async signUp({ fullName, email, password }) {
    try {
      return startSession(
        await apiPost<SessionResponse>(
          '/auth/register/',
          { full_name: fullName, email, password },
          { auth: false },
        ),
      )
    } catch (cause) {
      throw withFormFieldNames(cause)
    }
  },

  async signInWithGoogle(idToken) {
    return startSession(
      await apiPost<SessionResponse>('/auth/google/', { id_token: idToken }, { auth: false }),
    )
  },

  /** Always signs out on this device, even when the server cannot be told. */
  async signOut() {
    try {
      await apiPost('/auth/logout/', () => ({ refresh: authTokens.get()?.refresh }))
    } catch (cause) {
      if (!(cause instanceof ApiError)) throw cause
    } finally {
      authTokens.clear()
    }
  },

  signInWithProvider: notConnected,
  requestPasswordReset: notConnected,
  resetPassword: notConnected,
  confirmEmail: notConnected,
  saveInterests: notConnected,
}
