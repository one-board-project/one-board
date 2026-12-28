<script setup lang="ts">
import { onMounted, ref } from 'vue'

import AppHeader from '@/components/layout/AppHeader.vue'
import { apiGet } from '@/services/api'

const apiStatus = ref('checking…')

onMounted(async () => {
  try {
    apiStatus.value = (await apiGet<{ status: string }>('/health/')).status
  } catch {
    apiStatus.value = 'unreachable'
  }
})
</script>

<template>
  <AppHeader />
  <main class="p-6">
    <h1 class="text-2xl font-bold">One Board</h1>
    <p class="text-muted-foreground">API status: {{ apiStatus }}</p>
  </main>
</template>
