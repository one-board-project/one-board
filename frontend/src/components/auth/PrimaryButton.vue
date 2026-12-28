<script setup lang="ts">
import { RouterLink, type RouteLocationRaw } from 'vue-router'

import { Button } from '@/components/ui/button'

/** The gold action on each card: a submit button, or a link when `to` is given. */
defineProps<{ pending?: boolean; to?: RouteLocationRaw }>()

const look =
  'h-[42px] w-full rounded-[3px] border border-border px-[13px] font-display text-[13px] leading-4 font-bold tracking-[0.2px] uppercase'
</script>

<template>
  <Button v-if="to" as-child :class="look">
    <RouterLink :to="to"><slot /></RouterLink>
  </Button>
  <Button v-else type="submit" :class="look" :disabled="pending">
    <slot />
  </Button>
</template>
