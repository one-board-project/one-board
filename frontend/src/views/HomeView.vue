<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import dotGrid from '@/assets/figma/dot-grid.svg'
import ActiveBoardCard from '@/components/home/ActiveBoardCard.vue'
import BoardReadyDialog from '@/components/home/BoardReadyDialog.vue'
import CreateBoardButton from '@/components/home/CreateBoardButton.vue'
import CreateBoardDialog from '@/components/home/CreateBoardDialog.vue'
import HomeBackdrop from '@/components/home/HomeBackdrop.vue'
import HomeCard from '@/components/home/HomeCard.vue'
import HomeGreeting from '@/components/home/HomeGreeting.vue'
import JoinCard from '@/components/home/JoinCard.vue'
import PastBoards from '@/components/home/PastBoards.vue'
import SecondaryButton from '@/components/home/SecondaryButton.vue'
import AppHeader from '@/components/layout/AppHeader.vue'
import { boardService, type ActiveBoard, type PastBoard } from '@/services/boards'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const firstName = computed(() => auth.user?.fullName.trim().split(/\s+/)[0] ?? '')

const status = ref<'loading' | 'ready' | 'error'>('loading')
const activeBoard = ref<ActiveBoard | null>(null)
const pastBoards = ref<PastBoard[]>([])

const createOpen = ref(false)
const readyOpen = ref(false)

/** FR-02.5: joining and creating are only offered when there is no active board. */
const idle = computed(() => status.value === 'ready' && !activeBoard.value)
const firstVisit = computed(() => status.value === 'ready' && pastBoards.value.length === 0)

async function load() {
  status.value = 'loading'
  try {
    const home = await boardService.getHome()
    activeBoard.value = home.activeBoard
    pastBoards.value = home.pastBoards
    status.value = 'ready'
  } catch {
    status.value = 'error'
  }
}
onMounted(async () => {
  await load()
  // The Create button on other pages leads here with `?create=true`.
  if (!route.query.create) return
  if (idle.value) createOpen.value = true
  await router.replace({ query: { ...route.query, create: undefined } })
})

function onCreated(board: ActiveBoard) {
  activeBoard.value = board
  createOpen.value = false
  readyOpen.value = true
}

function onJoined(board: ActiveBoard) {
  activeBoard.value = board
  openBoard(board)
}

/** The board page (#8) does not exist yet. When it does, use `router.push` here instead. */
function openBoard(board: ActiveBoard) {
  readyOpen.value = false
  showNotice(`${board.courseCode} ${board.topic} will open once the board page is built.`)
}

const notice = ref('')
let noticeTimer: number | undefined

function showNotice(message: string) {
  notice.value = message
  window.clearTimeout(noticeTimer)
  noticeTimer = window.setTimeout(() => (notice.value = ''), 5000)
}
onBeforeUnmount(() => window.clearTimeout(noticeTimer))
</script>

<template>
  <div class="flex min-h-dvh flex-col">
    <AppHeader>
      <template #actions>
        <CreateBoardButton v-if="idle" @click="createOpen = true" />
      </template>
    </AppHeader>

    <main
      class="flex flex-1 flex-col bg-position-[12px_12px]"
      :style="{ backgroundImage: `url(${dotGrid})` }"
      :aria-busy="status === 'loading'"
    >
      <div class="relative flex flex-col" :class="{ 'flex-1': firstVisit }">
        <HomeBackdrop :first-visit="firstVisit" />

        <div
          class="relative mx-auto grid w-full max-w-[1440px] gap-9 px-[clamp(16px,6vw,86px)] lg:grid-cols-[minmax(0,1fr)_minmax(0,466px)] lg:items-end lg:gap-14"
          :class="
            firstVisit
              ? 'flex-1 content-center pt-10 pb-[calc(8vh+40px)]'
              : 'pt-10 pb-9 sm:pt-14 sm:pb-12 lg:min-h-[454px] lg:content-start lg:pt-[88px] lg:pb-0'
          "
        >
          <HomeGreeting :first-name="firstName" />

          <HomeCard v-if="status === 'error'" role="alert" title="We couldn’t load your boards">
            <p class="mb-4 text-muted-foreground">Check your connection, then try again.</p>
            <SecondaryButton @click="load">Try again</SecondaryButton>
          </HomeCard>
          <ActiveBoardCard
            v-else-if="activeBoard"
            :board="activeBoard"
            @open="openBoard(activeBoard)"
          />
          <JoinCard v-else-if="idle" @joined="onJoined" />
        </div>
      </div>

      <PastBoards
        v-if="pastBoards.length > 0"
        :boards="pastBoards"
        class="mx-auto w-full max-w-[1440px] px-[clamp(16px,6vw,86px)] pt-6 pb-16"
      />
    </main>

    <CreateBoardDialog v-model:open="createOpen" @created="onCreated" />
    <BoardReadyDialog
      v-if="activeBoard"
      v-model:open="readyOpen"
      :board="activeBoard"
      @open-board="openBoard(activeBoard)"
    />

    <div role="status">
      <p
        v-if="notice"
        class="fixed bottom-6 left-1/2 w-max max-w-[calc(100vw-2rem)] -translate-x-1/2 rounded-[4px] bg-foreground px-4.5 py-3 font-medium text-background"
      >
        {{ notice }}
      </p>
    </div>
  </div>
</template>
