<script setup lang="ts">
/**
 * The papers behind the greeting. They are decoration, not real board data.
 * `x` is the position across the page. `y` is the distance above or below the middle of
 * the greeting. `homeY` replaces `y` when past boards leave less room.
 */
defineProps<{ firstVisit: boolean }>()

const papers = [
  { x: '18.3%', y: '-460px', homeY: '-353px', size: '232px' },
  { x: '47%', y: '-280px', size: '212px' },
  { x: '87.4%', y: '-452px', homeY: '-326px', size: '236px' },
  { x: '-5.1%', y: '69px', size: '221px' },
  { x: '43.3%', y: '34px', size: '243px', gold: true },
  { x: '91.8%', y: '102px', size: '232px' },
  { x: '24.2%', y: '303px', size: '223px' },
  { x: '68.3%', y: '355px', size: '212px' },
]
const lines = [
  'top-4 w-[28%]',
  'top-11 w-[68%]',
  'top-[63px] w-[59%]',
  'top-[82px] w-[65%]',
  'top-[101px] w-[38%]',
]
</script>

<template>
  <div
    aria-hidden="true"
    class="pointer-events-none absolute inset-0 overflow-hidden mask-[linear-gradient(#000_70%,transparent)]"
  >
    <div
      v-for="paper in papers"
      :key="paper.x"
      class="absolute rounded-[3px] border max-sm:scale-70"
      :class="paper.gold ? 'border-[#6b531e] bg-[#594418]' : 'bg-[#181916]'"
      :style="{
        left: paper.x,
        top: `calc(${firstVisit ? '46%' : '217px'} + ${firstVisit ? paper.y : (paper.homeY ?? paper.y)})`,
        width: paper.size,
        height: paper.size,
      }"
    >
      <span
        v-for="line in lines"
        :key="line"
        class="absolute left-[18px] h-[7px] rounded-[2px]"
        :class="[line, paper.gold ? 'bg-[#42330f]' : 'bg-[#272822]']"
      />
      <span class="absolute -bottom-2.5 left-[18px] h-[19px] w-[27%] rounded-full border bg-card" />
    </div>
  </div>
</template>
