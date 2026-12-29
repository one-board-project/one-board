<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'

import SecondaryButton from './SecondaryButton.vue'

const props = defineProps<{ text: string; label: string }>()

/** Replaces the label for two seconds after a click. */
const result = ref('')
let timer: number | undefined

async function copy() {
  try {
    await navigator.clipboard.writeText(props.text)
    result.value = 'Copied'
  } catch {
    result.value = 'Can’t copy'
  }
  window.clearTimeout(timer)
  timer = window.setTimeout(() => (result.value = ''), 2000)
}

onBeforeUnmount(() => window.clearTimeout(timer))
</script>

<template>
  <SecondaryButton @click="copy">
    <span aria-live="polite">{{ result || label }}</span>
  </SecondaryButton>
</template>
