<script setup lang="ts">
import { Maximize2 } from '@lucide/vue'

import { formatAgo } from '@/lib/formatDate'
import type { BoardNote } from '@/services/boards'

import AuthorName from './AuthorName.vue'
import NoteContent from './NoteContent.vue'
import VoteCount from './VoteCount.vue'

/** `fixedSize` is the square note on the canvas. Without it the note is as tall as its text. */
defineProps<{ note: BoardNote; fixedSize?: boolean }>()
defineEmits<{ expand: [] }>()
</script>

<template>
  <article
    class="group relative flex flex-col rounded-[3px] border p-[18px]"
    :class="[
      note.mine ? 'border-link bg-primary text-primary-foreground' : 'bg-card',
      fixedSize ? 'size-[270px]' : 'pb-7',
    ]"
  >
    <header class="mb-3 pr-6 font-mono text-xs leading-[18px] font-medium">
      <h2 v-if="note.mine" class="uppercase">Your note</h2>
      <template v-else>
        <h2><AuthorName :name="note.author" :verified="note.authorVerified" /></h2>
        <p class="text-muted-foreground">updated {{ formatAgo(note.updatedAt) }}</p>
      </template>
    </header>

    <!-- Your own note always shows its expand button. The others show it on hover or focus. -->
    <button
      v-if="fixedSize"
      type="button"
      class="absolute top-[18px] right-[18px] cursor-pointer rounded-[2px] tap-area"
      :class="{
        'opacity-0 group-hover:opacity-100 focus-visible:opacity-100 pointer-coarse:opacity-100':
          !note.mine,
      }"
      :aria-label="note.mine ? 'Expand your note' : `Expand the note by ${note.author}`"
      @click="$emit('expand')"
    >
      <Maximize2 aria-hidden="true" class="size-4" />
    </button>

    <!-- A long note scrolls inside its square (FR-04.8) and fades out at the bottom. -->
    <div
      :class="{
        'min-h-0 flex-1 [scrollbar-width:none] overflow-y-auto mask-[linear-gradient(#000_80%,transparent)] pb-6':
          fixedSize,
      }"
      :data-scrolls="fixedSize || undefined"
    >
      <NoteContent :blocks="note.content" />
    </div>

    <VoteCount v-if="!note.mine" :votes="note.votes" class="absolute -bottom-3 left-[18px]" />
  </article>
</template>
