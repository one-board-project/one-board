<script setup lang="ts">
import { reactive } from 'vue'
import { useRoute } from 'vue-router'

import AuthLayout from '@/components/auth/AuthLayout.vue'
import FormField from '@/components/auth/FormField.vue'
import PrimaryButton from '@/components/auth/PrimaryButton.vue'
import ProviderButtons from '@/components/auth/ProviderButtons.vue'
import { useAuthForm } from '@/composables/useAuthForm'
import { features } from '@/config/features'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const { pending, error, fieldErrors, submit } = useAuthForm(['fullName', 'email', 'password'])
const form = reactive({ fullName: '', email: '', password: '' })

/** A new account sees the optional interests step (when on), then their pseudonym. */
const nextStep = () => ({ name: features.interests ? 'interests' : 'welcome', query: route.query })
</script>

<template>
  <AuthLayout title="Create account" subtitle="Use Google, or sign up with your email.">
    <ProviderButtons
      :pending="pending"
      @google="(idToken) => submit(() => auth.signInWithGoogle(idToken), nextStep())"
      @choose="(provider) => submit(() => auth.signInWithProvider(provider), nextStep())"
    />
    <form class="flex flex-col gap-3" @submit.prevent="submit(() => auth.signUp(form), nextStep())">
      <FormField
        v-model="form.fullName"
        :server-error="fieldErrors.fullName"
        label="Full name"
        autocomplete="name"
        placeholder="Your full name"
      />
      <FormField
        v-model="form.email"
        :server-error="fieldErrors.email"
        label="Email"
        type="email"
        autocomplete="email"
        placeholder="john.doe@gmail.com"
      />
      <FormField
        v-model="form.password"
        :server-error="fieldErrors.password"
        label="Password"
        type="password"
        autocomplete="new-password"
        minlength="8"
        placeholder="At least 8 characters"
      />
      <p v-if="error" role="alert" class="text-sm text-destructive">{{ error }}</p>
      <PrimaryButton :pending="pending">Create account</PrimaryButton>
    </form>
    <!-- There are no Terms or Privacy Policy pages to link to yet. -->
    <p class="text-[13px] leading-[18px] text-muted-foreground">
      By creating an account, you agree to the <span class="underline">Terms</span> and
      <span class="underline">Privacy Policy</span>.
    </p>
    <template #footer>
      Already have an account?
      <RouterLink
        :to="{ name: 'sign-in', query: $route.query }"
        class="inline-block font-semibold text-link underline tap-area"
      >
        Sign in
      </RouterLink>
    </template>
  </AuthLayout>
</template>
