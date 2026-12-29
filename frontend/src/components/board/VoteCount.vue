<script setup lang="ts">
import type { Votes } from '@/services/boards'

/** The votes a note or question ended with. They are text, not buttons: voting is over. */
defineProps<{ votes: Votes }>()
</script>

<template>
  <p
    class="inline-flex h-6 items-center gap-2 rounded-full border bg-accent px-2.5 font-mono text-xs leading-none font-medium"
  >
    <span class="inline-flex items-center gap-1" :class="{ 'text-link': votes.mine === 'up' }">
      <span aria-hidden="true" class="text-[11px]">▲</span>
      <span class="sr-only">Upvotes:</span> {{ votes.up }}
    </span>
    <span aria-hidden="true" class="h-3 w-px bg-border" />
    <span class="inline-flex items-center gap-1" :class="{ 'text-link': votes.mine === 'down' }">
      <span aria-hidden="true" class="text-[11px]">▼</span>
      <span class="sr-only">Downvotes:</span> {{ votes.down }}
    </span>
  </p>
</template>
