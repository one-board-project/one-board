<script setup lang="ts">
/** The panel beside the greeting: join, active board, or load error. */
defineProps<{ title: string }>()
</script>

<template>
  <section
    class="w-full max-w-140 rounded-[4px] border bg-bar p-[18px] shadow-[0_12px_30px_rgba(0,0,0,0.35)] sm:p-6"
  >
    <h2 class="mb-3.5 font-display text-xl leading-6 font-bold uppercase">{{ title }}</h2>
    <slot />
  </section>
</template>
