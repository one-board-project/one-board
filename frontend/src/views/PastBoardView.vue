<script setup lang="ts">
import { CircleQuestionMark, Search } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, ref, useTemplateRef, watch } from 'vue'
import { useRouter } from 'vue-router'

import dotGrid from '@/assets/figma/dot-grid.svg'
import BoardCanvas from '@/components/board/BoardCanvas.vue'
import NoteDialog from '@/components/board/NoteDialog.vue'
import QuestionsPanel from '@/components/board/QuestionsPanel.vue'
import ReadOnlyNote from '@/components/board/ReadOnlyNote.vue'
import CreateBoardButton from '@/components/home/CreateBoardButton.vue'
import HomeCard from '@/components/home/HomeCard.vue'
import SecondaryButton from '@/components/home/SecondaryButton.vue'
import AppHeader from '@/components/layout/AppHeader.vue'
import { Input } from '@/components/ui/input'
import { formatDate } from '@/lib/formatDate'
import { noteMatches } from '@/lib/noteText'
import { ApiError } from '@/services/api'
import { boardService, type BoardNote, type PastBoardDetails } from '@/services/boards'

/**
 * A board that has ended, or that the user left. Everything here is read-only
 * (FR-02.2): there is nothing to edit, vote on or ask.
 *
 * Wide screens show the canvas from the Figma board. Narrow ones show a list (FR-04.6).
 */
const props = defineProps<{ id: string }>()
const router = useRouter()

const status = ref<'loading' | 'ready' | 'missing' | 'error'>('loading')
const board = ref<PastBoardDetails | null>(null)
/** FR-02.5: creating is only offered when the user has no active board. */
const canCreate = ref(false)

const wide = useMediaQuery('(min-width: 1024px)')
const questionsOpen = ref(false)
/** On a narrow screen the questions cover the page, so what is behind them is switched off. */
const covered = computed(() => questionsOpen.value && !wide.value)

const search = ref('')
const matches = (note: BoardNote) => noteMatches(note, search.value)
const matchCount = computed(() => board.value?.notes.filter(matches).length ?? 0)
/** The user's own note comes first in the list. The others keep their order. */
const listedNotes = computed(() =>
  (board.value?.notes ?? []).filter(matches).sort((a, b) => Number(b.mine) - Number(a.mine)),
)

const canvas = useTemplateRef('canvas')
function goToFirstMatch() {
  const first = board.value?.notes.find(matches)
  if (first && search.value.trim()) canvas.value?.centreOn(first)
}

const expandedNote = ref<BoardNote | null>(null)
const noteOpen = ref(false)
function expand(note: BoardNote) {
  expandedNote.value = note
  noteOpen.value = true
}

async function load() {
  const id = props.id
  status.value = 'loading'
  board.value = null
  search.value = ''
  try {
    const details = await boardService.getPastBoard(id)
    // Ignore the answer if the user has already moved to another board.
    if (id !== props.id) return
    board.value = details
    questionsOpen.value = wide.value
    status.value = 'ready'
  } catch (cause) {
    if (id !== props.id) return
    status.value = cause instanceof ApiError && cause.status === 404 ? 'missing' : 'error'
  }
}
watch(() => props.id, load, { immediate: true })

boardService.getHome().then(
  (home) => (canCreate.value = home.activeBoard === null),
  () => {}, // Without an answer, the Create button stays hidden.
)

const chip = 'flex min-h-[45px] items-center rounded-[3px] border px-4 py-1.5'
</script>

<template>
  <div class="flex min-h-dvh flex-col lg:h-dvh lg:min-h-[560px]">
    <AppHeader :course-code="board?.courseCode" :inert="covered">
      <template #actions>
        <CreateBoardButton
          v-if="canCreate"
          @click="router.push({ name: 'home', query: { create: 'true' } })"
        />
      </template>
    </AppHeader>

    <main class="relative flex-1 lg:overflow-hidden" :aria-busy="status === 'loading'">
      <template v-if="board">
        <BoardCanvas
          v-if="wide"
          ref="canvas"
          :key="board.id"
          :notes="board.notes"
          :matches="matches"
          :covered-right="questionsOpen ? 380 : 0"
          @expand="expand"
        />

        <div
          class="relative px-4 pt-4 pb-24 lg:pointer-events-none lg:absolute lg:inset-x-5 lg:top-5 lg:p-0"
          :class="{ 'lg:right-[398px]': questionsOpen }"
          :style="wide ? undefined : { backgroundImage: `url(${dotGrid})` }"
          :inert="covered"
        >
          <div class="flex flex-wrap items-start gap-2 lg:gap-3 lg:*:pointer-events-auto">
            <h1 :class="chip" class="gap-x-3 bg-chip">
              <span class="font-mono text-[13px] font-medium whitespace-nowrap text-link">
                {{ board.courseCode }} ·
              </span>
              <span
                class="font-display text-[22px] leading-7 font-bold tracking-[-0.9px] wrap-anywhere uppercase"
              >
                {{ board.topic }}
              </span>
            </h1>
            <p :class="chip" class="bg-bar font-mono text-[13px] font-medium text-link uppercase">
              {{ String(board.peopleCount).padStart(2, '0') }}
              {{ board.peopleCount === 1 ? 'peer' : 'peers' }}
            </p>
            <p :class="chip" class="bg-background font-mono text-[13px] font-medium uppercase">
              {{ board.status === 'left' ? 'Left' : 'Ended' }} {{ formatDate(board.date) }} ·
              read-only
            </p>

            <form
              v-if="board.notes.length > 0"
              role="search"
              class="relative w-full lg:ml-auto lg:w-60"
              @submit.prevent="goToFirstMatch"
            >
              <Search
                aria-hidden="true"
                class="absolute top-[15px] left-3.5 size-4 text-soft-foreground"
              />
              <Input
                v-model="search"
                type="search"
                aria-label="Search notes"
                placeholder="Search notes…"
                autocomplete="off"
                class="h-[45px] rounded-[3px] bg-background pl-10 text-base lg:text-sm"
              />
              <p
                role="status"
                class="mt-1.5 text-right text-sm text-muted-foreground"
                :class="{ 'sr-only': !search.trim() }"
              >
                <template v-if="search.trim()">
                  {{ matchCount }} of {{ board.notes.length }} notes match
                </template>
              </p>
            </form>
          </div>

          <p v-if="board.notes.length === 0" class="mt-6 text-muted-foreground">
            Nobody wrote a note on this board.
          </p>
          <div v-else-if="!wide" class="mt-4 grid items-start gap-x-4 gap-y-7 sm:grid-cols-2">
            <ReadOnlyNote v-for="note in listedNotes" :key="note.id" :note="note" />
          </div>
        </div>

        <QuestionsPanel
          v-if="questionsOpen"
          :questions="board.questions"
          :course-code="board.courseCode"
          :closed-message="
            board.status === 'left'
              ? 'You left this board. You can read everything, but not add to it.'
              : 'This board has ended. You can read everything, but not add to it.'
          "
          class="fixed inset-0 z-30 max-lg:rounded-none max-lg:border-0 lg:absolute lg:inset-y-5 lg:right-5 lg:left-auto lg:w-[360px]"
          @close="questionsOpen = false"
        />
        <button
          v-else
          type="button"
          class="fixed right-5 bottom-5 z-20 flex h-[45px] cursor-pointer items-center gap-2 rounded-full border border-link bg-primary px-4 font-mono text-sm font-medium text-primary-foreground lg:absolute"
          :aria-label="`Show questions (${board.questions.length})`"
          @click="questionsOpen = true"
        >
          <CircleQuestionMark aria-hidden="true" class="size-5" />
          {{ board.questions.length }}
        </button>

        <NoteDialog v-if="expandedNote" v-model:open="noteOpen" :note="expandedNote" />
      </template>

      <div v-else class="p-4 sm:p-8">
        <HomeCard v-if="status === 'missing'" title="We couldn’t find this board">
          <p class="mb-4 text-muted-foreground">You can only open past boards that you joined.</p>
          <RouterLink :to="{ name: 'home' }" class="font-semibold text-link underline">
            Back to home
          </RouterLink>
        </HomeCard>
        <HomeCard v-else-if="status === 'error'" role="alert" title="We couldn’t load this board">
          <p class="mb-4 text-muted-foreground">Check your connection, then try again.</p>
          <SecondaryButton @click="load">Try again</SecondaryButton>
        </HomeCard>
      </div>
    </main>
  </div>
</template>
