<script setup lang="ts">
import PrimaryButton from '@/components/auth/PrimaryButton.vue'
import type { ActiveBoard } from '@/services/boards'

import CopyButton from './CopyButton.vue'
import HomeCard from './HomeCard.vue'

defineProps<{ board: ActiveBoard }>()
defineEmits<{ open: [] }>()
</script>

<template>
  <HomeCard title="Your active board">
    <p class="font-mono text-sm font-medium text-link">{{ board.courseCode }}</p>
    <p class="text-[22px] leading-7 font-semibold wrap-anywhere">{{ board.topic }}</p>
    <p class="mb-4.5 text-muted-foreground">
      {{ board.peopleCount === 1 ? 'Only you so far' : `${board.peopleCount} people have joined` }}
    </p>
    <div class="flex gap-2">
      <PrimaryButton type="button" class="flex-1" @click="$emit('open')">Open board</PrimaryButton>
      <!-- Sprint 2: the Leave button goes here. -->
      <CopyButton :text="board.link" label="Copy link" />
    </div>
  </HomeCard>
</template>
