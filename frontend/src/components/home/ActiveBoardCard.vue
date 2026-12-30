<script setup lang="ts">
import type { ActiveBoard } from '@/services/boards'

import CopyButton from './CopyButton.vue'

/** The "Your active board" card on the "Home in a session" Figma boards. */
defineProps<{ board: ActiveBoard }>()
</script>

<template>
  <section
    aria-labelledby="active-board-title"
    class="flex w-full max-w-140 flex-col gap-3 rounded-[4px] border border-primary bg-bar/97 p-4 shadow-[0_8px_28px_rgba(0,0,0,0.4)] sm:gap-3.5 sm:p-[22px]"
  >
    <h2 id="active-board-title" class="sr-only">Your active board</h2>
    <div class="flex items-start justify-between gap-4 font-mono leading-4 font-medium">
      <p class="text-[13px] wrap-anywhere text-link">{{ board.courseCode }}</p>
      <p class="shrink-0 text-xs text-muted-foreground uppercase">
        Active now · {{ board.peopleCount }} {{ board.peopleCount === 1 ? 'peer' : 'peers' }}
      </p>
    </div>
    <p
      class="font-display text-[26px] leading-8 font-bold wrap-anywhere sm:text-[30px] sm:leading-9"
    >
      {{ board.topic }}
    </p>
    <!--
      Sprint 2: Open board (#8) and Leave (#40) go here. The link then moves to the board page,
      which has a Share link button in the design.
    -->
    <CopyButton :text="board.link" label="Copy link" class="h-11 w-full text-sm" />
  </section>
</template>
