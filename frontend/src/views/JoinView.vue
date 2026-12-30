<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import dotGrid from '@/assets/figma/dot-grid.svg'
import HomeCard from '@/components/home/HomeCard.vue'
import SecondaryButton from '@/components/home/SecondaryButton.vue'
import AppHeader from '@/components/layout/AppHeader.vue'
import { ApiError } from '@/services/api'
import { boardService } from '@/services/boards'

/** Where a shared board link leads. It joins the board, then shows it on the homepage. */
const props = defineProps<{ token: string }>()
const router = useRouter()

const problem = ref<{ title: string; message: string; retry?: boolean } | null>(null)

async function join() {
  const { token } = props
  problem.value = null
  try {
    await boardService.joinBoard(token)
    // Ignore the answer if another link has been opened since. Going back should not join again.
    if (token === props.token) await router.replace({ name: 'home' })
  } catch (cause) {
    if (token === props.token) problem.value = explain(cause)
  }
}
watch(() => props.token, join, { immediate: true })

function explain(cause: unknown) {
  const status = cause instanceof ApiError ? cause.status : undefined
  if (status === 404) {
    return {
      title: 'We couldn’t find this board',
      message: 'Check that you have the whole link, or ask for it again.',
    }
  }
  if (status === 410) {
    return {
      title: 'This session has ended',
      message: 'Its link no longer works. If you had joined, you can find it in your past boards.',
    }
  }
  if (status === 409) {
    // Sprint 2 (#40) offers to leave that board and join this one.
    return {
      title: 'You’re already on another board',
      message: 'You can only be on one active board at a time.',
    }
  }
  return {
    title: 'We couldn’t join this board',
    message: 'Check your connection, then try again.',
    retry: true,
  }
}
</script>

<template>
  <div class="flex min-h-dvh flex-col">
    <AppHeader />
    <main
      class="flex-1 bg-position-[12px_12px] p-4 sm:p-8"
      :style="{ backgroundImage: `url(${dotGrid})` }"
      :aria-busy="!problem"
    >
      <HomeCard v-if="problem" role="alert" :title="problem.title">
        <p class="mb-4 text-muted-foreground">{{ problem.message }}</p>
        <SecondaryButton v-if="problem.retry" @click="join">Try again</SecondaryButton>
        <RouterLink v-else :to="{ name: 'home' }" class="font-semibold text-link underline">
          Go to your boards
        </RouterLink>
      </HomeCard>
      <p v-else role="status" class="text-muted-foreground">Joining the board…</p>
    </main>
  </div>
</template>
