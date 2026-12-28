<script setup lang="ts">
import { computed, ref } from 'vue'

import AuthLayout from '@/components/auth/AuthLayout.vue'
import FormField from '@/components/auth/FormField.vue'
import PrimaryButton from '@/components/auth/PrimaryButton.vue'
import { authService } from '@/services/auth'

const email = ref('')
const pending = ref(false)
const sent = ref(false)
const error = ref('')

async function submit() {
  if (pending.value) return
  pending.value = true
  error.value = ''
  try {
    await authService.requestPasswordReset(email.value)
    sent.value = true
  } catch {
    error.value = 'Something went wrong. Please try again.'
  } finally {
    pending.value = false
  }
}

const heading = computed(() =>
  sent.value
    ? {
        title: 'Check your email',
        subtitle: 'If there’s an account for that address, a reset link is on its way.',
      }
    : { title: 'Reset password', subtitle: 'Enter your email and we’ll send you a reset link.' },
)
</script>

<template>
  <AuthLayout tag="Account help" v-bind="heading">
    <PrimaryButton v-if="sent" :to="{ name: 'sign-in' }">Back to sign in</PrimaryButton>
    <form v-else class="flex flex-col gap-3" @submit.prevent="submit">
      <FormField
        v-model="email"
        label="Email"
        type="email"
        autocomplete="email"
        placeholder="you@university.edu"
      />
      <p v-if="error" role="alert" class="text-sm text-destructive">{{ error }}</p>
      <PrimaryButton :pending="pending">Send reset link</PrimaryButton>
    </form>
    <template #footer>
      <template v-if="sent">
        Nothing there? Check your spam folder or
        <button
          type="button"
          class="cursor-pointer font-semibold text-link underline tap-area"
          :disabled="pending"
          @click="submit"
        >
          send it again</button
        >.
        <p v-if="error" role="alert" class="text-destructive">{{ error }}</p>
      </template>
      <RouterLink
        v-else
        :to="{ name: 'sign-in' }"
        class="inline-block font-semibold text-link underline tap-area"
      >
        Back to sign in
      </RouterLink>
    </template>
  </AuthLayout>
</template>
