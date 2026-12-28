<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AuthLayout from '@/components/auth/AuthLayout.vue'
import FormField from '@/components/auth/FormField.vue'
import PrimaryButton from '@/components/auth/PrimaryButton.vue'
import { authService } from '@/services/auth'

const route = useRoute()
const router = useRouter()
const password = ref('')
const confirmation = ref('')
const pending = ref(false)
const error = ref('')

async function submit() {
  if (pending.value) return
  error.value = ''
  if (password.value !== confirmation.value) {
    error.value = 'Those passwords don’t match.'
    return
  }
  pending.value = true
  try {
    await authService.resetPassword(String(route.params.token), password.value)
    await router.push({ name: 'sign-in' })
  } catch {
    error.value = 'That link did not work. Ask for a new one.'
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <AuthLayout
    tag="Account help"
    title="New password"
    subtitle="Choose a new password for your account."
  >
    <form class="flex flex-col gap-3" @submit.prevent="submit">
      <FormField
        v-model="password"
        label="New password"
        type="password"
        autocomplete="new-password"
        minlength="8"
        placeholder="At least 8 characters"
      />
      <FormField
        v-model="confirmation"
        label="Confirm password"
        type="password"
        autocomplete="new-password"
        placeholder="Type it again"
      />
      <p v-if="error" role="alert" class="text-sm text-destructive">{{ error }}</p>
      <PrimaryButton :pending="pending">Save password</PrimaryButton>
    </form>
  </AuthLayout>
</template>
