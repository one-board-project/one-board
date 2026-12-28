<script setup lang="ts">
import AppHeader from '@/components/layout/AppHeader.vue'

import AuthBackdrop from './AuthBackdrop.vue'
import CourseTag from './CourseTag.vue'

withDefaults(defineProps<{ title: string; subtitle: string; tag?: string }>(), {
  tag: 'CSC315 · Data Link Layer',
})
</script>

<template>
  <div class="flex min-h-dvh flex-col">
    <AppHeader account-screen />
    <main class="relative grid flex-1 place-items-center overflow-hidden px-4 py-6 sm:pb-16">
      <AuthBackdrop />
      <section
        class="relative w-full max-w-117 rounded-[4px] border bg-card drop-shadow-[0_12px_20px_rgba(0,0,0,0.5)]"
      >
        <div class="flex flex-col gap-[7px] border-b bg-bar px-[17px] py-[15px] sm:px-[23px]">
          <CourseTag class="self-start text-[10px] leading-[13px]">{{ tag }}</CourseTag>
          <h1
            class="font-display text-[31px] leading-[35px] font-bold tracking-[-1.1px] uppercase sm:text-[37px] sm:leading-[41px]"
          >
            {{ title }}
          </h1>
          <p class="text-sm leading-5 text-muted-foreground">{{ subtitle }}</p>
        </div>
        <div
          class="flex flex-col gap-3 px-[17px] py-[14px] sm:px-[23px] sm:py-[17px]"
          :class="{ 'pb-[22px]': !$slots.footer }"
        >
          <slot />
        </div>
        <div
          v-if="$slots.footer"
          class="border-t bg-bar px-[17px] pt-3 pb-[15px] text-sm leading-5 text-muted-foreground sm:px-[23px]"
        >
          <slot name="footer" />
        </div>
      </section>
    </main>
  </div>
</template>
