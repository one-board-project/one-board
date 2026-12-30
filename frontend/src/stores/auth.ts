import { ref } from 'vue'
import { defineStore } from 'pinia'

import { authService, type Credentials, type NewAccount, type OAuthProvider } from '@/services/auth'
import type { User } from '@/services/auth'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  let loading: Promise<void> | undefined

  /** Restores an existing session once, before the first page is shown. */
  function load() {
    loading ??= authService
      .currentUser()
      .then((current) => {
        user.value = current
      })
      .catch(() => {
        user.value = null
      })
    return loading
  }

  async function signIn(credentials: Credentials) {
    user.value = await authService.signIn(credentials)
  }

  async function signUp(account: NewAccount) {
    user.value = await authService.signUp(account)
  }

  async function signInWithGoogle(idToken: string) {
    user.value = await authService.signInWithGoogle(idToken)
  }

  async function signInWithProvider(provider: OAuthProvider) {
    user.value = await authService.signInWithProvider(provider)
  }

  async function saveInterests(interests: string[]) {
    user.value = await authService.saveInterests(interests)
  }

  async function signOut() {
    await authService.signOut()
    user.value = null
  }

  return {
    user,
    load,
    signIn,
    signUp,
    signInWithGoogle,
    signInWithProvider,
    saveInterests,
    signOut,
  }
})
