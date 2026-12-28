import { ApiError } from '@/services/api'

import { mockAuthService } from './mock'
import type { AuthService } from './types'

export type * from './types'

async function notConnected(): Promise<never> {
  throw new ApiError(503, 'Sign-in is not connected yet.')
}

/** A production build never falls back to the mock. */
const unconnectedAuthService: AuthService = {
  currentUser: async () => null,
  signIn: notConnected,
  signUp: notConnected,
  signInWithProvider: notConnected,
  signOut: notConnected,
  requestPasswordReset: notConnected,
  resetPassword: notConnected,
  confirmEmail: notConnected,
  saveInterests: notConnected,
}

export const authService: AuthService = import.meta.env.DEV
  ? mockAuthService
  : unconnectedAuthService
