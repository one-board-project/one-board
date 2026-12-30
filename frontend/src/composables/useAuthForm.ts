import { ref } from 'vue'
import { useRoute, useRouter, type RouteLocationRaw } from 'vue-router'

import { safeRedirect } from '@/router/redirect'
import { ApiError, type FieldErrors } from '@/services/api'

/**
 * Shared pending and error handling for the sign-in and signup forms.
 *
 * `fields` names the fields that show their own backend errors. Any other error goes in `error`.
 */
export function useAuthForm(fields: string[] = []) {
  const route = useRoute()
  const router = useRouter()
  const pending = ref(false)
  const error = ref('')
  const fieldErrors = ref<FieldErrors>({})

  /** Goes to `next` on success, or else back to the page that asked for sign-in. */
  async function submit(action: () => Promise<void>, next?: RouteLocationRaw) {
    if (pending.value) return
    pending.value = true
    error.value = ''
    fieldErrors.value = {}
    try {
      await action()
      await router.replace(next ?? safeRedirect(route.query.redirect))
    } catch (cause) {
      showError(cause)
    } finally {
      pending.value = false
    }
  }

  function showError(cause: unknown) {
    if (!(cause instanceof ApiError)) {
      error.value = 'Something went wrong. Please try again.'
      return
    }
    const failed = Object.keys(cause.fieldErrors)
    if (failed.length > 0 && failed.every((field) => fields.includes(field))) {
      fieldErrors.value = cause.fieldErrors
    } else {
      error.value = cause.message
    }
  }

  return { pending, error, fieldErrors, submit }
}
