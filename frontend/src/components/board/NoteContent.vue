<script setup lang="ts">
import type { NoteBlock } from '@/services/boards'

import NoteTextRun from './NoteTextRun.vue'

/** `large` is the bigger text of an expanded note. */
defineProps<{ blocks: NoteBlock[]; large?: boolean }>()
</script>

<template>
  <!-- 1lh is the height of one line, so paragraphs are one empty line apart. -->
  <div
    class="wrap-anywhere [&>p+p]:mt-[1lh] [&>ul+p]:mt-[1lh]"
    :class="large ? 'text-[17px] leading-[27px]' : 'text-[15px] leading-[22px]'"
  >
    <template v-for="(block, index) in blocks" :key="index">
      <p v-if="block.type === 'paragraph'"><NoteTextRun :content="block.content" /></p>
      <ul v-else class="list-disc" :class="large ? 'pl-[26px]' : 'pl-[22px]'">
        <li v-for="(item, itemIndex) in block.items" :key="itemIndex">
          <NoteTextRun :content="item" />
        </li>
      </ul>
    </template>
  </div>
</template>
