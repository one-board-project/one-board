<script setup lang="ts">
import PrimaryButton from '@/components/auth/PrimaryButton.vue'
import { Input } from '@/components/ui/input'
import type { ActiveBoard } from '@/services/boards'

import CopyButton from './CopyButton.vue'
import HomeDialog from './HomeDialog.vue'

defineProps<{ board: ActiveBoard }>()
defineEmits<{ openBoard: [] }>()
const open = defineModel<boolean>('open', { required: true })
</script>

<template>
  <HomeDialog
    v-model:open="open"
    title="Your board is ready"
    description="Anyone with this link can sign in and join until the session ends."
  >
    <div class="mb-4 flex gap-2">
      <Input
        :model-value="board.link"
        readonly
        aria-label="Board link"
        class="h-[42px] rounded-[3px] bg-background px-3.5 text-base md:text-[15px]"
      />
      <CopyButton :text="board.link" label="Copy" />
    </div>
    <PrimaryButton type="button" @click="$emit('openBoard')">Open board</PrimaryButton>
  </HomeDialog>
</template>
