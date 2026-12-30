/** The signed-in user's own account. Peers only ever see the pseudonym (FR-01.4). */
export interface User {
  fullName: string
  email: string
  pseudonym: string
  emailVerified: boolean
  interests?: string[]
}

/** Google has its own call below, because its button hands over an ID token. */
export type OAuthProvider = 'github'

export interface Credentials {
  email: string
  password: string
}

export interface NewAccount extends Credentials {
  fullName: string
}

/**
 * Everything the screens need from the backend. `api.ts` implements it, and rejects the
 * calls that are not connected yet. The screen tests use `mock.ts`.
 */
export interface AuthService {
  currentUser(): Promise<User | null>
  signIn(credentials: Credentials): Promise<User>
  signUp(account: NewAccount): Promise<User>
  /** Signs in, or creates an account the first time. */
  signInWithGoogle(idToken: string): Promise<User>
  signInWithProvider(provider: OAuthProvider): Promise<User>
  signOut(): Promise<void>
  requestPasswordReset(email: string): Promise<void>
  resetPassword(token: string, password: string): Promise<void>
  confirmEmail(token: string): Promise<void>
  saveInterests(interests: string[]): Promise<User>
}
