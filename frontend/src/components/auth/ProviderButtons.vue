<script setup lang="ts">
// For the GitHub button, which is commented out below until GitHub sign-in is connected.
// import githubIcon from '@/assets/figma/github.svg'
// import { Button } from '@/components/ui/button'
import type { OAuthProvider } from '@/services/auth'

import GoogleButton from './GoogleButton.vue'

defineProps<{ pending: boolean }>()
defineEmits<{ google: [idToken: string]; choose: [provider: OAuthProvider] }>()
</script>

<template>
  <GoogleButton :pending="pending" @token="(idToken) => $emit('google', idToken)" />
  <!--
  GitHub sign-in is not connected yet.
  The button is as wide as Google's, which stops at 400px.
  Its icon sits inside a 17px box, offset as on the Figma board.

  <Button
    type="button"
    variant="outline"
    class="h-10 w-full max-w-[400px] self-center rounded-[3px] bg-card px-[13px] text-sm leading-[18px] font-semibold tracking-[0.2px]"
    :disabled="pending"
    @click="$emit('choose', 'github')"
  >
    <span class="relative size-[17px] shrink-0">
      <img :src="githubIcon" alt="" class="absolute top-[0.85px] left-[0.84px] max-w-none" />
    </span>
    Continue with GitHub
  </Button>
  -->
  <div
    class="flex items-center gap-2.5 pt-[5px] pb-0.5 font-mono text-[10px] leading-[13px] font-medium tracking-[0.65px] text-link uppercase before:h-px before:flex-1 before:bg-border after:h-px after:flex-1 after:bg-border"
  >
    or with email
  </div>
</template>
