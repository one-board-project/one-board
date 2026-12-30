<script setup lang="ts">
import { BadgeCheck } from '@lucide/vue'

import { features } from '@/config/features'

defineProps<{ name: string; verified: boolean }>()
</script>

<template>
  <span class="inline-flex items-center gap-1.5">
    @{{ name }}
    <BadgeCheck
      v-if="features.emailVerification && verified"
      role="img"
      aria-label="Verified"
      class="size-3.5 text-link"
    />
  </span>
</template>
