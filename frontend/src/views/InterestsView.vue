<script setup lang="ts">
import { computed, ref, useId } from 'vue'
import { useRoute } from 'vue-router'

import removeIcon from '@/assets/figma/remove.svg'
import AuthLayout from '@/components/auth/AuthLayout.vue'
import PrimaryButton from '@/components/auth/PrimaryButton.vue'
import { useAuthForm } from '@/composables/useAuthForm'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const { pending, error, submit } = useAuthForm()

const id = useId()
const interests = ref<string[]>([...(auth.user?.interests ?? [])])
const draft = ref('')

const SUGGESTIONS = ['Databases', 'Operating systems', 'Linear algebra', 'Statistics']
const has = (name: string) =>
  interests.value.some((item) => item.toLowerCase() === name.toLowerCase())
const suggested = computed(() => SUGGESTIONS.filter((name) => !has(name)))
const next = () => ({ name: 'welcome', query: route.query })

function add(name: string) {
  const value = name.trim()
  if (value && !has(value)) interests.value.push(value)
}

function addDraft(event: KeyboardEvent) {
  // Enter also confirms text being composed with an input method.
  if (event.isComposing) return
  add(draft.value)
  draft.value = ''
}

function save() {
  add(draft.value)
  draft.value = ''
  return submit(() => auth.saveInterests([...interests.value]), next())
}
</script>

<template>
  <AuthLayout
    tag="Step 2 of 2 · Optional"
    title="Your interests"
    subtitle="We’ll use these to suggest public boards later."
  >
    <form class="flex flex-col gap-3" @submit.prevent="save">
      <label :for="id" class="font-mono text-xs leading-[14px] font-medium uppercase">
        Interests
      </label>
      <div
        class="flex flex-wrap items-center gap-2 rounded-[3px] border bg-background p-3 focus-within:border-link"
      >
        <span
          v-for="(interest, index) in interests"
          :key="interest"
          class="flex items-center gap-2 rounded-[3px] border border-primary/60 bg-primary/22 py-[5px] pr-2 pl-2.5 text-sm leading-5"
        >
          {{ interest }}
          <button
            type="button"
            class="relative size-3 cursor-pointer after:absolute after:-inset-x-4 after:-inset-y-3.5"
            :aria-label="`Remove ${interest}`"
            @click="interests.splice(index, 1)"
          >
            <img :src="removeIcon" alt="" />
          </button>
        </span>
        <input
          :id="id"
          v-model="draft"
          class="min-w-44 flex-1 bg-transparent text-sm leading-5 caret-link outline-none pointer-coarse:text-base placeholder:text-muted-foreground"
          placeholder="Type and press Enter"
          @keydown.enter.prevent="addDraft"
        />
      </div>
      <template v-if="suggested.length">
        <p class="font-mono text-[11px] leading-[14px] font-medium text-muted-foreground uppercase">
          Suggested
        </p>
        <div class="flex flex-wrap gap-2">
          <button
            v-for="name in suggested"
            :key="name"
            type="button"
            class="relative cursor-pointer rounded-[3px] border after:absolute after:inset-x-0 after:-inset-y-1 px-2.5 py-[5px] text-sm leading-5 text-soft-foreground hover:bg-accent"
            @click="add(name)"
          >
            + {{ name }}
          </button>
        </div>
      </template>
      <p v-if="error" role="alert" class="text-sm text-destructive">{{ error }}</p>
      <PrimaryButton :pending="pending">Continue</PrimaryButton>
    </form>
    <template #footer>
      <RouterLink :to="next()" class="tap-area inline-block font-semibold text-link underline">
        Skip for now
      </RouterLink>
    </template>
  </AuthLayout>
</template>
