<script setup lang="ts">
import { X } from '@lucide/vue'
import {
  DialogClose,
  DialogContent,
  DialogOverlay,
  DialogPortal,
  DialogRoot,
  DialogTitle,
} from 'reka-ui'

import { formatAgo } from '@/lib/formatDate'
import type { BoardNote } from '@/services/boards'

import AuthorName from './AuthorName.vue'
import NoteContent from './NoteContent.vue'
import VoteCount from './VoteCount.vue'

/**
 * A note opened to its full length, as on the "Expanded note" and "Expanded own note" Figma
 * boards. A past board is read-only, so your own note has no formatting buttons here.
 */
defineProps<{ note: BoardNote }>()
const open = defineModel<boolean>('open', { required: true })
</script>

<template>
  <DialogRoot v-model:open="open">
    <DialogPortal>
      <DialogOverlay class="fixed inset-0 z-40 bg-[#080807]/70" />
      <DialogContent
        class="fixed top-1/2 left-1/2 z-50 flex h-[560px] max-h-[calc(100dvh-2rem)] w-[calc(100vw-2rem)] max-w-[640px] -translate-x-1/2 -translate-y-1/2 flex-col rounded-[3px] border shadow-[0_24px_60px_rgba(0,0,0,0.5)]"
        :class="note.mine ? 'border-link bg-primary text-primary-foreground' : 'bg-card'"
        :aria-describedby="undefined"
      >
        <header
          class="flex shrink-0 items-center justify-between gap-4 pr-[19px] pl-7 font-mono text-xs leading-[18px] font-medium"
          :class="note.mine ? 'pt-5 pb-3' : 'h-[72px] border-b pt-0.5'"
        >
          <DialogTitle v-if="note.mine" class="uppercase">Your note</DialogTitle>
          <div v-else>
            <DialogTitle>
              <AuthorName :name="note.author" :verified="note.authorVerified" />
            </DialogTitle>
            <p class="text-muted-foreground">updated {{ formatAgo(note.updatedAt) }}</p>
          </div>
          <DialogClose
            aria-label="Close"
            class="flex size-[34px] shrink-0 cursor-pointer items-center justify-center rounded-[3px] tap-area"
            :class="note.mine ? 'bg-black/15 hover:bg-black/25' : 'border hover:bg-accent'"
          >
            <X aria-hidden="true" class="size-[18px]" />
          </DialogClose>
        </header>

        <div
          class="min-h-0 flex-1 overflow-y-auto px-7"
          :class="note.mine ? 'pt-1.5 pb-6' : 'py-5'"
        >
          <NoteContent :blocks="note.content" large />
        </div>

        <footer v-if="!note.mine" class="shrink-0 px-7 pt-2 pb-[18px]">
          <VoteCount :votes="note.votes" />
        </footer>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
