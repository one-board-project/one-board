<script setup lang="ts">
import githubIcon from '@/assets/figma/github.svg'
import googleIcon from '@/assets/figma/google.svg'
import { Button } from '@/components/ui/button'
import type { OAuthProvider } from '@/services/auth'

defineProps<{ pending: boolean }>()
defineEmits<{ choose: [provider: OAuthProvider] }>()

/** Each icon sits inside a 17px box, offset as on the Figma board. */
const providers: { id: OAuthProvider; name: string; icon: string; offset: string }[] = [
  { id: 'google', name: 'Google', icon: googleIcon, offset: 'top-[0.85px] left-[0.82px]' },
  { id: 'github', name: 'GitHub', icon: githubIcon, offset: 'top-[0.85px] left-[0.84px]' },
]
</script>

<template>
  <Button
    v-for="provider in providers"
    :key="provider.id"
    type="button"
    variant="outline"
    class="h-10 w-full rounded-[3px] bg-card px-[13px] text-sm leading-[18px] font-semibold tracking-[0.2px]"
    :disabled="pending"
    @click="$emit('choose', provider.id)"
  >
    <span class="relative size-[17px] shrink-0">
      <img :src="provider.icon" alt="" class="absolute max-w-none" :class="provider.offset" />
    </span>
    Continue with {{ provider.name }}
  </Button>
  <div
    class="flex items-center gap-2.5 pt-[5px] pb-0.5 font-mono text-[10px] leading-[13px] font-medium tracking-[0.65px] text-link uppercase before:h-px before:flex-1 before:bg-border after:h-px after:flex-1 after:bg-border"
  >
    or with email
  </div>
</template>
