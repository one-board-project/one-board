<script setup lang="ts">
import { RouterLink } from 'vue-router'

import CourseTag from '@/components/auth/CourseTag.vue'

import UserMenu from './UserMenu.vue'

/**
 * Account screens show a sample course tag and no account menu, as on the Figma board.
 * Board pages pass the board's own `courseCode`.
 */
defineProps<{ accountScreen?: boolean; courseCode?: string }>()
</script>

<template>
  <header
    class="flex h-15 shrink-0 items-center justify-between border-b bg-bar px-4 sm:h-17 sm:px-8"
  >
    <component
      :is="accountScreen ? 'div' : RouterLink"
      :to="accountScreen ? undefined : { name: 'home' }"
      :aria-label="accountScreen ? undefined : 'OneBoard home'"
      class="flex items-center gap-[7px] sm:gap-3"
    >
      <span
        aria-hidden="true"
        class="flex size-[21px] flex-col items-center justify-center gap-0.5 rounded-[2px] bg-link sm:size-[25px]"
      >
        <span v-for="rule in 3" :key="rule" class="h-0.5 w-[11px] bg-background" />
      </span>
      <span
        class="font-display text-[17px] leading-[21px] font-bold tracking-[-0.65px] sm:text-[25px] sm:leading-8"
      >
        ONEBOARD
      </span>
      <CourseTag
        v-if="accountScreen || courseCode"
        class="self-center text-[9px] leading-[11px] sm:text-[11px] sm:leading-[14px]"
      >
        {{ courseCode ?? 'CSC315' }}
      </CourseTag>
    </component>
    <div v-if="!accountScreen" class="flex items-center gap-3 sm:gap-4">
      <!-- Buttons that belong to one page, such as Create on the homepage. -->
      <slot name="actions" />
      <UserMenu />
    </div>
  </header>
</template>
