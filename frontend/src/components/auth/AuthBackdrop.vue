<script setup lang="ts">
import dotGrid from '@/assets/figma/dot-grid.svg'

/**
 * The blurred board behind the account cards. It is decoration, not real board data.
 * Positions are the ones on the Figma board, inside a 1360×880 (mobile 390×824) canvas
 * that stays centred.
 */
const desktopNotes = [
  'left-[70px] top-[84px]',
  'left-[-96px] top-[470px]',
  'left-[1030px] top-[60px]',
  'left-[1130px] top-[476px]',
  'left-[786px] top-[660px]',
]
const mobileNotes = ['left-[-70px] top-6', 'left-[210px] top-[-60px]', 'left-[200px] top-[690px]']

const desktopLines = [
  'top-[23px] w-[83.52px]',
  'top-[59px] w-[190.24px]',
  'top-[81px] w-[171.68px]',
  'top-[103px] w-[127.6px]',
]
const mobileLines = [
  'top-[23px] w-[65.52px]',
  'top-[59px] w-[149.24px]',
  'top-[81px] w-[134.68px]',
  'top-[103px] w-[100.1px]',
]

const canvases = [
  {
    frame: 'hidden h-[880px] w-[1360px] sm:block',
    size: 'size-[270px]',
    notes: desktopNotes,
    yours: 'left-[236px] top-[478px]',
    lines: desktopLines,
  },
  {
    frame: 'h-[824px] w-[390px] sm:hidden',
    size: 'size-[220px]',
    notes: mobileNotes,
    yours: 'left-[-40px] top-[660px]',
    lines: mobileLines,
  },
]
</script>

<template>
  <div aria-hidden="true" class="pointer-events-none absolute inset-0">
    <div
      class="absolute inset-0 bg-position-[12px_12px]"
      :style="{ backgroundImage: `url(${dotGrid})` }"
    />
    <div
      v-for="canvas in canvases"
      :key="canvas.size"
      class="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2"
      :class="canvas.frame"
    >
      <div
        v-for="note in canvas.notes"
        :key="note"
        class="absolute rounded-[3px] border bg-card"
        :class="[canvas.size, note]"
      >
        <span
          v-for="line in canvas.lines"
          :key="line"
          class="absolute left-[18px] h-2 rounded-[2px] bg-[#f2f0e912]"
          :class="line"
        />
      </div>
      <div
        class="absolute rounded-[3px] border border-link bg-primary"
        :class="[canvas.size, canvas.yours]"
      >
        <span
          v-for="line in canvas.lines"
          :key="line"
          class="absolute left-[18px] h-2 rounded-[2px] bg-[#12121038]"
          :class="line"
        />
      </div>
    </div>
    <div class="absolute inset-0 bg-background/68 backdrop-blur-[7px]" />
  </div>
</template>
