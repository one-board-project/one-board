const STORAGE_KEY = 'oneboard.auth-token'

/** The API token of the signed-in user. It is kept across page reloads. */
export const authToken = {
  get: () => localStorage.getItem(STORAGE_KEY),
  set: (token: string) => localStorage.setItem(STORAGE_KEY, token),
  clear: () => localStorage.removeItem(STORAGE_KEY),
}
