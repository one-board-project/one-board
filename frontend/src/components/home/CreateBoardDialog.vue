<script setup lang="ts">
import { reactive, ref, watch } from 'vue'

import FormField from '@/components/auth/FormField.vue'
import PrimaryButton from '@/components/auth/PrimaryButton.vue'
import { ApiError } from '@/services/api'
import { boardService, type ActiveBoard } from '@/services/boards'

import HomeDialog from './HomeDialog.vue'

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ created: [board: ActiveBoard] }>()

const form = reactive({ courseCode: '', topic: '' })
const error = ref('')
const pending = ref(false)

/** Start with an empty form each time. */
watch(open, () => {
  Object.assign(form, { courseCode: '', topic: '' })
  error.value = ''
})

async function create() {
  if (pending.value) return

  const courseCode = form.courseCode.trim().toUpperCase()
  const topic = form.topic.trim()
  // The fields catch empty text themselves. This catches text that is only spaces.
  if (!courseCode || !topic) {
    error.value = 'Enter a course code and a topic.'
    return
  }

  pending.value = true
  error.value = ''
  try {
    emit('created', await boardService.createBoard({ courseCode, topic }))
  } catch (cause) {
    error.value =
      cause instanceof ApiError ? cause.message : 'Something went wrong. Please try again.'
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <HomeDialog v-model:open="open" title="Create a study board" :busy="pending">
    <form class="flex flex-col gap-4" @submit.prevent="create">
      <FormField
        v-model="form.courseCode"
        label="Course code"
        maxlength="20"
        autocomplete="off"
        placeholder="e.g. CSC315"
      />
      <FormField
        v-model="form.topic"
        label="Topic"
        maxlength="120"
        autocomplete="off"
        placeholder="e.g. Data link layer"
      />
      <p v-if="error" role="alert" class="text-sm text-destructive">{{ error }}</p>
      <PrimaryButton :pending="pending">Create board</PrimaryButton>
    </form>
  </HomeDialog>
</template>
