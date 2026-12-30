<script setup lang="ts">
import type { ActiveBoard } from '@/services/boards'

import CopyButton from './CopyButton.vue'
import HomeCard from './HomeCard.vue'

defineProps<{ board: ActiveBoard }>()
</script>

<template>
  <HomeCard title="Your active board">
    <p class="font-mono text-sm font-medium text-link">{{ board.courseCode }}</p>
    <p class="text-[22px] leading-7 font-semibold wrap-anywhere">{{ board.topic }}</p>
    <p class="mb-4.5 text-muted-foreground">
      {{ board.peopleCount === 1 ? 'Only you so far' : `${board.peopleCount} people have joined` }}
    </p>
    <!-- Sprint 2: the Open board (#8) and Leave (#40) buttons go here. -->
    <CopyButton :text="board.link" label="Copy link" />
  </HomeCard>
</template>
