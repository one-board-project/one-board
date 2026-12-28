<script setup lang="ts">
import { onMounted, ref } from 'vue'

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
  <main>
    <h1>One Board</h1>
    <p>API status: {{ apiStatus }}</p>
  </main>
</template>
