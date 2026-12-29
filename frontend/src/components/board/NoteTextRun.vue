<script setup lang="ts">
import type { NoteText } from '@/services/boards'

/** Vue escapes the text, so only these five tags can ever appear in a note. */
defineProps<{ content: NoteText[] }>()

const tags = { bold: 'strong', italic: 'em', underline: 'u', strike: 's', code: 'code' }
</script>

<template>
  <template v-for="(part, index) in content" :key="index">
    <component
      :is="tags[part.style]"
      v-if="part.style"
      :class="{ 'font-mono text-[0.9em]': part.style === 'code' }"
      >{{ part.text }}</component><template v-else>{{ part.text }}</template>
  </template>
</template>
