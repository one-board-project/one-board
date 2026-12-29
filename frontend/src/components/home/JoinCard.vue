<script setup lang="ts">
import { ref } from 'vue'

import { Input } from '@/components/ui/input'
import { tokenFromLink } from '@/lib/boardLink'
import { ApiError } from '@/services/api'
import { boardService, type ActiveBoard } from '@/services/boards'

import HomeCard from './HomeCard.vue'
import SecondaryButton from './SecondaryButton.vue'

const emit = defineEmits<{ joined: [board: ActiveBoard] }>()

const link = ref('')
const error = ref('')
const pending = ref(false)

async function join() {
  if (pending.value) return

  const token = tokenFromLink(link.value)
  if (!token) {
    error.value = link.value.trim()
      ? 'That doesn’t look like a board link. It should end in /j/ and a code.'
      : 'Paste a board link first.'
    return
  }

  pending.value = true
  error.value = ''
  try {
    emit('joined', await boardService.joinBoard(token))
  } catch (cause) {
    error.value =
      cause instanceof ApiError ? cause.message : 'Something went wrong. Please try again.'
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <HomeCard title="Join a study board">
    <form class="flex gap-2" novalidate @submit.prevent="join">
      <Input
        v-model="link"
        inputmode="url"
        aria-label="Board link"
        placeholder="Paste your board link"
        autocomplete="off"
        autocapitalize="none"
        spellcheck="false"
        class="h-[42px] rounded-[3px] bg-background px-3.5 text-base md:text-[15px]"
        :aria-invalid="error ? true : undefined"
        :aria-describedby="error ? 'join-error' : undefined"
        @input="error = ''"
      />
      <SecondaryButton type="submit" :disabled="pending">Join</SecondaryButton>
    </form>
    <p v-if="error" id="join-error" role="alert" class="mt-2.5 text-sm text-destructive">
      {{ error }}
    </p>
  </HomeCard>
</template>
