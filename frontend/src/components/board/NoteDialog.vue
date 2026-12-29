<script setup lang="ts">
import HomeDialog from '@/components/home/HomeDialog.vue'
import { formatAgo } from '@/lib/formatDate'
import type { BoardNote } from '@/services/boards'

import NoteContent from './NoteContent.vue'

/** A note opened to its full length. */
defineProps<{ note: BoardNote }>()
const open = defineModel<boolean>('open', { required: true })
</script>

<template>
  <HomeDialog
    v-model:open="open"
    :title="note.mine ? 'Your note' : 'Note'"
    :description="`@${note.author} · updated ${formatAgo(note.updatedAt)}`"
  >
    <NoteContent :blocks="note.content" />
  </HomeDialog>
</template>
