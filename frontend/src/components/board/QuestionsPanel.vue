<script setup lang="ts">
import { ArrowLeft, ArrowUpRight, X } from '@lucide/vue'
import { computed, ref } from 'vue'

import { formatAgo } from '@/lib/formatDate'
import type { Question } from '@/services/boards'

import AuthorName from './AuthorName.vue'
import VoteCount from './VoteCount.vue'

/** The questions asked on a past board, and the answers to one of them once it is opened. */
const props = defineProps<{ questions: Question[]; courseCode: string; closedMessage: string }>()
defineEmits<{ close: [] }>()

const openId = ref<string | null>(null)
const openQuestion = computed(() => props.questions.find((item) => item.id === openId.value))

const isHelped = (question: Question) => question.answers.some((answer) => answer.helpful)
const countAnswers = (count: number) => `${count} ${count === 1 ? 'answer' : 'answers'}`

const tag = 'rounded-[2px] border px-2 py-[3px] font-mono text-[10px] leading-[14px] uppercase'
</script>

<template>
  <aside aria-labelledby="questions-title" class="flex flex-col rounded-[4px] border bg-bar">
    <header class="border-b px-[18px] pt-4 pb-3">
      <div class="flex items-center justify-between gap-3">
        <h2
          id="questions-title"
          class="font-display text-[22px] leading-7 font-bold tracking-[-0.65px] uppercase"
        >
          Questions
        </h2>
        <button
          type="button"
          aria-label="Close questions"
          class="flex size-8 cursor-pointer items-center justify-center rounded-[3px] border tap-area hover:bg-accent"
          @click="$emit('close')"
        >
          <X aria-hidden="true" class="size-4" />
        </button>
      </div>
      <p class="mt-1.5 flex justify-between font-mono text-[11px] font-medium uppercase">
        <span class="text-link">Q&amp;A&nbsp; / &nbsp;{{ courseCode }}</span>
        <span class="text-muted-foreground">
          {{ String(questions.length).padStart(2, '0') }} asked
        </span>
      </p>
    </header>

    <div class="min-h-0 flex-1 overflow-y-auto px-[18px] py-[18px]">
      <template v-if="openQuestion">
        <button
          type="button"
          class="mb-4 inline-flex cursor-pointer items-center gap-2 font-mono text-xs font-medium text-link uppercase tap-area hover:underline"
          @click="openId = null"
        >
          <ArrowLeft aria-hidden="true" class="size-3.5" />
          All questions
        </button>
        <p class="font-mono text-xs font-medium">
          <AuthorName :name="openQuestion.author" :verified="openQuestion.authorVerified" />
          <span class="text-muted-foreground"> · {{ formatAgo(openQuestion.createdAt) }}</span>
        </p>
        <h3 class="mt-1.5 mb-3 font-display text-lg leading-[23px] font-bold wrap-anywhere">
          {{ openQuestion.text }}
        </h3>
        <VoteCount :votes="openQuestion.votes" />

        <h4 class="mt-6 mb-3 font-mono text-xs font-medium text-muted-foreground uppercase">
          {{ countAnswers(openQuestion.answers.length) }}
        </h4>
        <p v-if="openQuestion.answers.length === 0" class="text-sm text-muted-foreground">
          Nobody answered this before the board ended.
        </p>
        <ul class="space-y-3">
          <li
            v-for="answer in openQuestion.answers"
            :key="answer.id"
            class="rounded-[3px] border bg-card p-3"
          >
            <p class="font-mono text-xs font-medium">
              <AuthorName :name="answer.author" :verified="answer.authorVerified" />
              <span class="text-muted-foreground"> · {{ formatAgo(answer.createdAt) }}</span>
            </p>
            <p class="my-2 text-[15px] leading-[22px] wrap-anywhere">{{ answer.text }}</p>
            <div class="flex items-center justify-between">
              <VoteCount :votes="answer.votes" />
              <span v-if="answer.helpful" :class="tag" class="bg-chip text-link">Helpful</span>
            </div>
          </li>
        </ul>
      </template>

      <p v-else-if="questions.length === 0" class="text-sm text-muted-foreground">
        Nobody asked a question on this board.
      </p>
      <ul v-else class="space-y-[22px]">
        <li
          v-for="question in questions"
          :key="question.id"
          class="group relative rounded-[3px] border bg-card px-3 pt-2.5 pb-5 hover:bg-accent"
        >
          <p class="pr-6 font-mono text-xs leading-[18px] font-medium">
            <AuthorName :name="question.author" :verified="question.authorVerified" />
            <span class="text-muted-foreground"> · {{ formatAgo(question.createdAt) }}</span>
          </p>
          <h3 class="mt-1 mb-2 font-display text-lg leading-[22px] font-bold wrap-anywhere">
            <!-- The button's ::after covers the card, so all of it can be clicked. -->
            <button
              type="button"
              class="cursor-pointer text-left after:absolute after:inset-0"
              @click="openId = question.id"
            >
              {{ question.text }}
            </button>
          </h3>
          <ArrowUpRight
            aria-hidden="true"
            class="absolute top-2.5 right-3 size-4 text-link opacity-0 group-focus-within:opacity-100 group-hover:opacity-100 pointer-coarse:opacity-100"
          />
          <div class="flex min-h-[22px] items-center justify-between">
            <span v-if="isHelped(question)" :class="tag" class="bg-chip text-link">Helpful</span>
            <span
              v-else-if="question.answers.length === 0"
              :class="tag"
              class="text-muted-foreground"
            >
              Unanswered
            </span>
            <span class="ml-auto font-mono text-xs text-muted-foreground">
              {{ countAnswers(question.answers.length) }}
            </span>
          </div>
          <VoteCount :votes="question.votes" class="absolute -bottom-3 left-3" />
        </li>
      </ul>
    </div>

    <footer class="border-t px-[18px] py-3.5 text-sm leading-5 text-muted-foreground">
      {{ closedMessage }}
    </footer>
  </aside>
</template>
