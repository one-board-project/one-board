<script setup lang="ts">
import { nextTick, ref, useId, useTemplateRef, watch } from 'vue'

import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

defineOptions({ inheritAttrs: false })
const props = defineProps<{ label: string; serverError?: string }>()
const value = defineModel<string>({ required: true })

const id = useId()
const errorId = `${id}-error`
const error = ref('')
const root = useTemplateRef('root')

/** Says what is wrong under the field, in place of the browser's popup. */
function showError(event: Event) {
  const input = event.target as HTMLInputElement
  const { validity } = input

  if (validity.valueMissing) error.value = `${props.label} is required.`
  else if (validity.typeMismatch)
    error.value = 'Enter a full email address, like you@university.edu.'
  else if (validity.tooShort) error.value = `Use at least ${input.minLength} characters.`
  else error.value = input.validationMessage

  // Without the popup the browser no longer moves to the problem, so do that here.
  if (input.form?.querySelector('input:invalid') === input) input.focus()
}

/** Shows the backend's message the same way, until the field is edited. */
watch(
  () => props.serverError,
  async (message) => {
    error.value = message ?? ''
    if (!message) return
    await nextTick()
    const input = root.value?.querySelector('input')
    if (input && input.form?.querySelector('input[aria-invalid="true"]') === input) input.focus()
  },
)
</script>

<template>
  <div ref="root" class="flex flex-col gap-1.5">
    <Label
      :for="id"
      class="font-mono text-[11px] leading-[14px] font-medium tracking-[0.65px] uppercase"
    >
      {{ label }}
    </Label>
    <Input
      v-bind="$attrs"
      :id="id"
      v-model="value"
      required
      class="h-[39px] rounded-[3px] bg-background px-[11px] text-[13px] md:text-[13px] pointer-coarse:text-base"
      :aria-invalid="error ? true : undefined"
      :aria-describedby="error ? errorId : undefined"
      @invalid.prevent="showError"
      @input="error = ''"
    />
    <p v-if="error" :id="errorId" class="text-[13px] leading-4 text-destructive">{{ error }}</p>
  </div>
</template>
