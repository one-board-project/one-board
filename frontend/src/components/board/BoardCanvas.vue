<script setup lang="ts">
import { Hand, Maximize, Minus, Plus } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'

import { NOTE_SIZE, notePosition } from '@/lib/notePosition'
import type { BoardNote } from '@/services/boards'

import ReadOnlyNote from './ReadOnlyNote.vue'

/**
 * The desktop board: notes at fixed places on a surface that can be moved and zoomed.
 * `coveredRight` is how much of the right side the questions panel covers.
 */
const props = defineProps<{
  notes: BoardNote[]
  matches: (note: BoardNote) => boolean
  coveredRight: number
}>()
defineEmits<{ expand: [note: BoardNote] }>()

const MIN_ZOOM = 0.3
const MAX_ZOOM = 2
/** Space kept clear for the title row above and the zoom buttons below. */
const EDGE = 84

const canvas = ref<HTMLElement>()
/** How far the surface has moved, in screen pixels. */
const offset = ref({ x: 0, y: 0 })
const zoom = ref(1)
/** With the hand off, dragging selects text instead of moving the board. */
const handOn = ref(true)
const dragging = ref(false)

const placed = computed(() =>
  props.notes.map((note) => ({ note, ...notePosition(note.joinNumber) })),
)

function moveBy(x: number, y: number) {
  offset.value = { x: offset.value.x + x, y: offset.value.y + y }
}

/** The part of the canvas that nothing covers. */
function visibleArea() {
  const width = (canvas.value?.clientWidth ?? 0) - props.coveredRight
  const height = canvas.value?.clientHeight ?? 0
  return { width, height, centreX: width / 2, centreY: height / 2 }
}

/** Zooms while keeping the point at (x, y) on screen where it is. */
function zoomTo(value: number, x = visibleArea().centreX, y = visibleArea().centreY) {
  const next = Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, value))
  const change = next / zoom.value
  offset.value = {
    x: x - (x - offset.value.x) * change,
    y: y - (y - offset.value.y) * change,
  }
  zoom.value = next
}

/** One step is 10%, landing on round numbers. */
const zoomStep = (steps: number) => zoomTo(Math.round(zoom.value * 10 + steps) / 10)

function showAll() {
  if (placed.value.length === 0) return
  const left = Math.min(...placed.value.map((item) => item.x))
  const top = Math.min(...placed.value.map((item) => item.y))
  const width = Math.max(...placed.value.map((item) => item.x)) + NOTE_SIZE - left
  const height = Math.max(...placed.value.map((item) => item.y)) + NOTE_SIZE - top

  const area = visibleArea()
  const fit = Math.min((area.width - 40) / width, (area.height - 2 * EDGE) / height, 1)
  zoom.value = Math.max(MIN_ZOOM, fit)
  offset.value = {
    x: area.centreX - (left + width / 2) * zoom.value,
    y: area.centreY - (top + height / 2) * zoom.value,
  }
}

function centreOn(note: BoardNote) {
  const { x, y } = notePosition(note.joinNumber)
  const area = visibleArea()
  offset.value = {
    x: area.centreX - (x + NOTE_SIZE / 2) * zoom.value,
    y: area.centreY - (y + NOTE_SIZE / 2) * zoom.value,
  }
}
defineExpose({ centreOn })

/** Start where the Figma board does: with the user's own note in the second place. */
onMounted(() => {
  const mine = props.notes.find((note) => note.mine)
  if (!mine) return
  const start = notePosition(2)
  const own = notePosition(mine.joinNumber)
  offset.value = { x: start.x - own.x, y: start.y - own.y }
})

function startDrag(event: PointerEvent) {
  if (!handOn.value || event.button !== 0) return
  if ((event.target as HTMLElement).closest('button')) return
  dragging.value = true
  canvas.value?.setPointerCapture(event.pointerId)
}

function drag(event: PointerEvent) {
  if (dragging.value) moveBy(event.movementX, event.movementY)
}

function onWheel(event: WheelEvent) {
  // Ctrl + wheel is also what a trackpad pinch sends.
  if (event.ctrlKey || event.metaKey) {
    event.preventDefault()
    const box = canvas.value!.getBoundingClientRect()
    const x = event.clientX - box.left
    const y = event.clientY - box.top
    zoomTo(zoom.value * Math.exp(-event.deltaY / 300), x, y)
    return
  }
  // Over a long note, the wheel scrolls the note.
  const text = (event.target as HTMLElement).closest('[data-scrolls]')
  if (text && text.scrollHeight > text.clientHeight) return
  event.preventDefault()
  moveBy(-event.deltaX, -event.deltaY)
}

function onKey(event: KeyboardEvent) {
  if (event.ctrlKey || event.metaKey || event.altKey) return
  const actions: Record<string, () => void> = {
    ArrowLeft: () => moveBy(60, 0),
    ArrowRight: () => moveBy(-60, 0),
    ArrowUp: () => moveBy(0, 60),
    ArrowDown: () => moveBy(0, -60),
    '+': () => zoomStep(1),
    '=': () => zoomStep(1),
    '-': () => zoomStep(-1),
  }
  const action = actions[event.key]
  if (!action) return
  event.preventDefault()
  action()
}

/** Tabbing to a note that is off screen brings it into view. */
function onNoteFocus(event: FocusEvent, note: BoardNote) {
  if ((event.target as HTMLElement).matches(':focus-visible')) centreOn(note)
}

/** Browsers scroll a clipped box to show a focused button. The offset does that job here. */
function undoScroll() {
  canvas.value?.scrollTo(0, 0)
}

const toolButton =
  'flex size-[34px] cursor-pointer items-center justify-center rounded-[2px] hover:bg-accent disabled:cursor-default disabled:opacity-40'
</script>

<template>
  <div class="absolute inset-0">
    <div
      ref="canvas"
      role="region"
      aria-label="Board. Use the arrow keys to move and plus or minus to zoom."
      tabindex="0"
      class="absolute inset-0 touch-none overflow-hidden outline-offset-[-2px] bg-[radial-gradient(circle,var(--border)_1px,transparent_1.5px)]"
      :class="handOn && (dragging ? 'cursor-grabbing select-none' : 'cursor-grab select-none')"
      :style="{
        backgroundPosition: `${offset.x}px ${offset.y}px`,
        backgroundSize: `${24 * zoom}px ${24 * zoom}px`,
      }"
      @pointerdown="startDrag"
      @pointermove="drag"
      @pointerup="dragging = false"
      @pointercancel="dragging = false"
      @wheel="onWheel"
      @keydown.self="onKey"
      @scroll="undoScroll"
    >
      <div
        class="absolute top-0 left-0 origin-top-left"
        :style="{ transform: `translate(${offset.x}px, ${offset.y}px) scale(${zoom})` }"
      >
        <ReadOnlyNote
          v-for="{ note, x, y } in placed"
          :key="note.id"
          :note="note"
          fixed-size
          class="absolute! transition-opacity"
          :class="{ 'opacity-20': !matches(note) }"
          :style="{ left: `${x}px`, top: `${y}px` }"
          @focusin="onNoteFocus($event, note)"
          @expand="$emit('expand', note)"
        />
      </div>
    </div>

    <div
      role="toolbar"
      aria-label="Board view"
      class="absolute bottom-5 left-5 flex h-[45px] items-center gap-1 rounded-[3px] border bg-bar px-1"
    >
      <button
        type="button"
        :class="[toolButton, { 'bg-chip text-link': handOn }]"
        aria-label="Drag to move the board"
        :aria-pressed="handOn"
        @click="handOn = !handOn"
      >
        <Hand aria-hidden="true" class="size-[18px]" />
      </button>
      <span aria-hidden="true" class="h-5 w-px bg-border" />
      <button
        type="button"
        :class="toolButton"
        aria-label="Zoom out"
        :disabled="zoom <= MIN_ZOOM"
        @click="zoomStep(-1)"
      >
        <Minus aria-hidden="true" class="size-[18px]" />
      </button>
      <span class="w-11 text-center font-mono text-xs font-medium" aria-live="polite">
        {{ Math.round(zoom * 100) }}%
      </span>
      <button
        type="button"
        :class="toolButton"
        aria-label="Zoom in"
        :disabled="zoom >= MAX_ZOOM"
        @click="zoomStep(1)"
      >
        <Plus aria-hidden="true" class="size-[18px]" />
      </button>
      <span aria-hidden="true" class="h-5 w-px bg-border" />
      <button type="button" :class="toolButton" aria-label="Show all notes" @click="showAll">
        <Maximize aria-hidden="true" class="size-[18px]" />
      </button>
    </div>
  </div>
</template>
