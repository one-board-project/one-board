<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

import AuthLayout from '@/components/auth/AuthLayout.vue'
import PrimaryButton from '@/components/auth/PrimaryButton.vue'
import { features } from '@/config/features'
import { safeRedirect } from '@/router/redirect'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()

// Long names shrink to stay on one line. A monospace character is 0.6 of the text size wide.
const nameSize = computed(() => {
  const characters = (auth.user?.pseudonym.length ?? 0) + 1
  return `clamp(16px, ${100 / (characters * 0.6)}cqw, 30px)`
})
</script>

<template>
  <AuthLayout
    v-if="auth.user"
    tag="You’re in"
    title="You’ll appear as"
    subtitle="Your peers see this name, never your real name or email."
  >
    <div
      class="@container rounded-[3px] border border-primary/60 bg-background px-[18px] py-[22px]"
    >
      <p
        data-testid="pseudonym"
        class="text-center font-mono leading-9 font-medium break-all text-link"
        :style="{ fontSize: nameSize }"
      >
        @{{ auth.user.pseudonym }}
      </p>
    </div>
    <PrimaryButton :to="safeRedirect(route.query.redirect)">Go to the board</PrimaryButton>
    <template v-if="features.emailVerification && !auth.user.emailVerified" #footer>
      We’ve sent a link to {{ auth.user.email }}. Confirm it to get the verified tick beside your
      name.
    </template>
  </AuthLayout>
</template>
