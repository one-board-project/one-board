import { ApiError } from '@/services/api'

import type { AuthService, User } from './types'

/**
 * Stand-in for the backend in the screen tests. Accounts live in localStorage and
 * passwords are never stored or checked.
 */
const STORAGE_KEY = 'oneboard.mock-auth'

interface MockState {
  accounts: Record<string, User>
  session: string | null
}

function read(): MockState {
  const saved = localStorage.getItem(STORAGE_KEY)
  return saved ? (JSON.parse(saved) as MockState) : { accounts: {}, session: null }
}

function write(state: MockState) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state))
}

function startSession(state: MockState, user: User): User {
  state.accounts[user.email] = user
  state.session = user.email
  write(state)
  return user
}

function newUser(fullName: string, email: string): User {
  return {
    fullName,
    email,
    pseudonym: `mock_heron${Math.floor(10 + Math.random() * 90)}`,
    emailVerified: false,
  }
}

const normalise = (email: string) => email.trim().toLowerCase()

export const mockAuthService: AuthService = {
  async currentUser() {
    const { accounts, session } = read()
    return (session && accounts[session]) || null
  },

  async signIn({ email }) {
    const state = read()
    const user = state.accounts[normalise(email)]
    if (!user) throw new ApiError(401, 'Email or password is incorrect.')
    return startSession(state, user)
  },

  async signUp({ fullName, email }) {
    const state = read()
    const key = normalise(email)
    if (state.accounts[key]) throw new ApiError(409, 'An account with this email already exists.')
    return startSession(state, newUser(fullName.trim(), key))
  },

  async signInWithGoogle() {
    const state = read()
    const email = 'google.student@example.test'
    return startSession(state, state.accounts[email] ?? newUser('Test Student', email))
  },

  async signInWithProvider(provider) {
    const state = read()
    const email = `${provider}.student@example.test`
    return startSession(state, state.accounts[email] ?? newUser('Test Student', email))
  },

  async signOut() {
    write({ ...read(), session: null })
  },

  async requestPasswordReset() {},
  async resetPassword() {},
  async confirmEmail() {},

  async saveInterests(interests) {
    const state = read()
    const user = state.session ? state.accounts[state.session] : undefined
    if (!user) throw new ApiError(401, 'Sign in again to save your interests.')
    return startSession(state, { ...user, interests })
  },
}
