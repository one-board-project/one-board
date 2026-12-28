/**
 * Backlog features (FR-01.5 to FR-01.7). They stay hidden until their turn.
 * To try one locally, set its variable to "true" in frontend/.env.local.
 */
export const features = {
  passwordReset: import.meta.env.VITE_ENABLE_PASSWORD_RESET === 'true',
  emailVerification: import.meta.env.VITE_ENABLE_EMAIL_VERIFICATION === 'true',
  interests: import.meta.env.VITE_ENABLE_INTERESTS === 'true',
}
