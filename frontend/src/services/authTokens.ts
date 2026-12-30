const STORAGE_KEY = 'oneboard.auth-tokens'

export interface AuthTokens {
  /** Sent with each request. It lasts minutes. */
  access: string
  /** Exchanged for a new pair when `access` expires. It lasts days and works once. */
  refresh: string
}

/** The API tokens of the signed-in user. They are kept across page reloads. */
export const authTokens = {
  get(): AuthTokens | null {
    const saved = localStorage.getItem(STORAGE_KEY)
    return saved ? (JSON.parse(saved) as AuthTokens) : null
  },
  set({ access, refresh }: AuthTokens) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ access, refresh }))
  },
  clear() {
    localStorage.removeItem(STORAGE_KEY)
  },
}
