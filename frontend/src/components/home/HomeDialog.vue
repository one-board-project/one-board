<script setup lang="ts">
import { X } from '@lucide/vue'
import {
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogOverlay,
  DialogPortal,
  DialogRoot,
  DialogTitle,
} from 'reka-ui'

/**
 * The box shared by both homepage dialogs. Reka UI keeps the keyboard inside it and
 * closes it on Escape. `busy` keeps it open while something is being saved.
 */
const props = defineProps<{ title: string; description?: string; busy?: boolean }>()
const open = defineModel<boolean>('open', { required: true })

function setOpen(value: boolean) {
  if (!props.busy) open.value = value
}

/** Starts in the first field that can be typed in. Without one, Reka UI picks the Close button. */
function focusFirstField(event: Event) {
  const field = (event.target as HTMLElement).querySelector<HTMLElement>('input:not([readonly])')
  if (!field) return
  event.preventDefault()
  field.focus()
}
</script>

<template>
  <DialogRoot :open="open" @update:open="setOpen">
    <DialogPortal>
      <DialogOverlay class="fixed inset-0 z-40 bg-[#080807]/70" />
      <DialogContent
        class="fixed top-1/2 left-1/2 z-50 max-h-[calc(100dvh-2rem)] w-[calc(100vw-2rem)] max-w-124 -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-[4px] border bg-card p-[18px] shadow-[0_24px_60px_rgba(0,0,0,0.5)] sm:p-6"
        @open-auto-focus="focusFirstField"
        v-bind="description ? {} : { 'aria-describedby': undefined }"
      >
        <div class="mb-3.5 flex items-center justify-between gap-3">
          <DialogTitle
            class="font-display text-2xl leading-[1.1] font-bold tracking-[-0.3px] uppercase sm:text-[32px]"
          >
            {{ title }}
          </DialogTitle>
          <DialogClose
            aria-label="Close"
            class="flex size-[38px] shrink-0 cursor-pointer items-center justify-center rounded-[3px] border tap-area hover:bg-accent"
          >
            <X aria-hidden="true" class="size-4" />
          </DialogClose>
        </div>
        <DialogDescription v-if="description" class="mb-4 text-soft-foreground">
          {{ description }}
        </DialogDescription>
        <slot />
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
