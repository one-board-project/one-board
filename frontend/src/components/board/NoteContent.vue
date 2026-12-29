<script setup lang="ts">
import type { NoteBlock } from '@/services/boards'

import NoteTextRun from './NoteTextRun.vue'

defineProps<{ blocks: NoteBlock[] }>()
</script>

<template>
  <div class="text-[15px] leading-[22px] wrap-anywhere [&>p+p]:mt-[22px] [&>ul+p]:mt-[22px]">
    <template v-for="(block, index) in blocks" :key="index">
      <p v-if="block.type === 'paragraph'"><NoteTextRun :content="block.content" /></p>
      <ul v-else class="list-disc pl-[22px]">
        <li v-for="(item, itemIndex) in block.items" :key="itemIndex">
          <NoteTextRun :content="item" />
        </li>
      </ul>
    </template>
  </div>
</template>
