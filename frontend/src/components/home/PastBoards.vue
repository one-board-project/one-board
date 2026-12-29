<script setup lang="ts">
import type { PastBoard } from '@/services/boards'

defineProps<{ boards: PastBoard[] }>()
defineEmits<{ open: [board: PastBoard] }>()

/** "2026-12-19" becomes "19 Dec". */
function formatDate(date: string) {
  return new Date(date).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    timeZone: 'UTC',
  })
}
</script>

<template>
  <section aria-labelledby="past-boards-title">
    <h2 id="past-boards-title" class="mb-4 font-display text-xl leading-6 font-bold uppercase">
      Past boards
    </h2>
    <ul>
      <li v-for="board in boards" :key="board.id" class="border-t">
        <button
          type="button"
          class="grid min-h-14 w-full cursor-pointer grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 px-0.5 py-3 text-left hover:bg-accent sm:grid-cols-[4.5rem_minmax(0,1fr)_auto] sm:gap-x-0 sm:py-2"
          @click="$emit('open', board)"
        >
          <span
            class="col-span-full pr-2 font-mono text-sm font-medium wrap-anywhere text-link sm:col-span-1"
          >
            {{ board.courseCode }}
          </span>
          <span class="text-[17px] leading-6 font-medium wrap-anywhere">{{ board.topic }}</span>
          <span class="font-mono text-sm whitespace-nowrap text-muted-foreground sm:pl-4">
            {{ board.status === 'left' ? 'Left' : 'Ended' }} {{ formatDate(board.date) }}
          </span>
        </button>
      </li>
    </ul>
  </section>
</template>
