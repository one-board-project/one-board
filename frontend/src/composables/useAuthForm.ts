import { ref } from 'vue'
import { useRoute, useRouter, type RouteLocationRaw } from 'vue-router'

import { safeRedirect } from '@/router/redirect'
import { ApiError } from '@/services/api'

/** Shared pending and error handling for the sign-in and signup forms. */
export function useAuthForm() {
  const route = useRoute()
  const router = useRouter()
  const pending = ref(false)
  const error = ref('')

  /** Goes to `next` on success, or else back to the page that asked for sign-in. */
  async function submit(action: () => Promise<void>, next?: RouteLocationRaw) {
    if (pending.value) return
    pending.value = true
    error.value = ''
    try {
      await action()
      await router.replace(next ?? safeRedirect(route.query.redirect))
    } catch (cause) {
      error.value =
        cause instanceof ApiError ? cause.message : 'Something went wrong. Please try again.'
    } finally {
      pending.value = false
    }
  }

  return { pending, error, submit }
}
