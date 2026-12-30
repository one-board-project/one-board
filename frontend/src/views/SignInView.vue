<script setup lang="ts">
import { reactive } from 'vue'

import AuthLayout from '@/components/auth/AuthLayout.vue'
import FormField from '@/components/auth/FormField.vue'
import PrimaryButton from '@/components/auth/PrimaryButton.vue'
import ProviderButtons from '@/components/auth/ProviderButtons.vue'
import { useAuthForm } from '@/composables/useAuthForm'
import { features } from '@/config/features'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const { pending, error, submit } = useAuthForm()
const form = reactive({ email: '', password: '' })
</script>

<template>
  <AuthLayout
    title="Sign in"
    subtitle="Join your study board. Your note is ready as soon as you’re in."
  >
    <ProviderButtons
      :pending="pending"
      @google="(idToken) => submit(() => auth.signInWithGoogle(idToken))"
      @choose="(provider) => submit(() => auth.signInWithProvider(provider))"
    />
    <form class="flex flex-col gap-3" @submit.prevent="submit(() => auth.signIn(form))">
      <FormField
        v-model="form.email"
        label="Email"
        type="email"
        autocomplete="email"
        placeholder="john.doe@gmail.com"
      />
      <FormField
        v-model="form.password"
        label="Password"
        type="password"
        autocomplete="current-password"
        placeholder="Enter your password"
      />
      <p v-if="features.passwordReset" class="text-right text-sm leading-5">
        <RouterLink
          :to="{ name: 'forgot-password' }"
          class="inline-block font-semibold text-link underline tap-area"
        >
          Forgot password?
        </RouterLink>
      </p>
      <p v-if="error" role="alert" class="text-sm text-destructive">{{ error }}</p>
      <PrimaryButton :pending="pending">Sign in</PrimaryButton>
    </form>
    <template #footer>
      <p class="text-[13px] leading-4">
        <RouterLink
          :to="{ name: 'sign-up', query: $route.query }"
          class="inline-block font-semibold text-link underline tap-area"
        >
          Create an account
        </RouterLink>
        — get a {{ features.emailVerification ? 'verified ' : '' }}pseudonym.
      </p>
    </template>
  </AuthLayout>
</template>
