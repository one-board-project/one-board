<script setup lang="ts">
import { Button } from '@/components/ui/button'
</script>

<template>
  <Button
    type="button"
    variant="outline"
    class="h-[42px] rounded-[3px] bg-bar px-[17px] font-display text-[13px] font-bold tracking-[0.2px] uppercase"
  >
    <slot />
  </Button>
</template>
