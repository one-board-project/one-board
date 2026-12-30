<script setup lang="ts">
import { onMounted, ref, useTemplateRef } from 'vue'
import { useResizeObserver } from '@vueuse/core'

import { drawGoogleButton, googleClientId, MAX_BUTTON_WIDTH } from '@/lib/googleIdentity'

defineProps<{ pending: boolean }>()
const emit = defineEmits<{ token: [idToken: string] }>()

const holder = useTemplateRef('holder')
const problem = ref(googleClientId() ? '' : 'Google sign-in is not set up yet.')
let drawnWidth: number | undefined

/** Google's button has a fixed width, so it is drawn again when the space for it changes. */
async function draw() {
  if (!holder.value || problem.value) return
  const width = Math.min(holder.value.clientWidth, MAX_BUTTON_WIDTH)
  if (width === drawnWidth) return
  drawnWidth = width
  try {
    await drawGoogleButton(holder.value, width, (idToken) => emit('token', idToken))
  } catch {
    problem.value = 'Google sign-in could not load. Check your connection and reload the page.'
  }
}

onMounted(draw)
useResizeObserver(holder, draw)
</script>

<template>
  <p v-if="problem" class="text-center text-[13px] leading-10 text-muted-foreground">
    {{ problem }}
  </p>
  <!-- On a dark page the browser puts a white box behind Google's frame, unless this is light. -->
  <div
    v-else
    ref="holder"
    class="flex h-10 justify-center overflow-hidden scheme-light"
    :class="{ 'opacity-50': pending }"
    :inert="pending"
  />
</template>
