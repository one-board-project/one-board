<script setup lang="ts">
import { onMounted, ref } from 'vue'

defineProps<{ firstName: string }>()

/**
 * How wide the name is compared with its font size. The styles below use it to shrink
 * the title until the name fits, so "Oluwadamilola" works as well as "Bernard".
 */
const nameWidth = ref(5.4)
const name = ref<HTMLElement>()

onMounted(async () => {
  // Measure with the real font, not the fallback. Test browsers have no `document.fonts`.
  await document.fonts?.load('900 100px Archivo', name.value?.textContent ?? '').catch(() => {})
  if (!name.value?.offsetWidth) return
  nameWidth.value = name.value.offsetWidth / parseFloat(getComputedStyle(name.value).fontSize)
})
</script>

<template>
  <div class="greeting">
    <h1 :style="{ '--name-width': nameWidth }">
      Hi<br />
      <span ref="name" class="inline-block whitespace-nowrap">{{ firstName }}</span>
    </h1>
  </div>
</template>

<style scoped>
/* Archivo, the greeting's font on the Figma board. Vietnamese covers letters like ọ and ẹ. */
@font-face {
  font-family: Archivo;
  font-weight: 900;
  font-display: swap;
  src: url('@/assets/fonts/archivo-latin-900-normal.woff2') format('woff2');
  unicode-range:
    U+D, U+20-7E, U+A0-FF, U+131, U+152-153, U+1D5-1D8, U+1DB-1DC, U+1FA-1FB, U+22A-22D, U+2BC,
    U+2C6, U+2DA, U+2DC, U+300-304, U+308-30A, U+323, U+1EA0-1EA1, U+1EA4-1EAD, U+1EB8-1EB9,
    U+1EBE-1EC7, U+1ECC-1ECD, U+1ED0-1ED9, U+2009, U+2013-2014, U+2018-201A, U+201C-201E, U+2022,
    U+2026, U+2032-2033, U+2039-203A, U+2044, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF;
}
@font-face {
  font-family: Archivo;
  font-weight: 900;
  font-display: swap;
  src: url('@/assets/fonts/archivo-latin-ext-900-normal.woff2') format('woff2');
  unicode-range:
    U+D, U+20, U+A0, U+100-130, U+132-151, U+154-17F, U+18F, U+192, U+19D, U+1A0-1A1, U+1AF-1B0,
    U+1C4-1DC, U+1E6-1E7, U+1EA-1EB, U+1FA-21B, U+22A-22D, U+230-233, U+237, U+259, U+272,
    U+2B9-2BA, U+2BC, U+2C7, U+2C9, U+2DD, U+300-301, U+303-304, U+308-309, U+323, U+1E24-1E25,
    U+1E62-1E63, U+1E6C-1E6D, U+1E80-1E85, U+1E9E, U+1EF2-1EF9, U+2020, U+20A1, U+20A3-20A4,
    U+20A6-20A7, U+20A9, U+20AB, U+20AD, U+20B1-20B2, U+20B5, U+20B9-20BA, U+20BC-20BD, U+2113;
}
@font-face {
  font-family: Archivo;
  font-weight: 900;
  font-display: swap;
  src: url('@/assets/fonts/archivo-vietnamese-900-normal.woff2') format('woff2');
  unicode-range:
    U+D, U+20, U+A0, U+102-103, U+110-111, U+128-129, U+168-169, U+1A0-1A1, U+1AF-1B0, U+300-301,
    U+303-304, U+306, U+308-309, U+31B, U+323, U+1EA0-1EF9, U+20AB;
}

.greeting {
  container-type: inline-size;
}
h1 {
  /* 100cqi is the full width of .greeting. */
  font-size: min(141px, calc(98cqi / var(--name-width)));
  font-family: Archivo, 'Arial Black', sans-serif;
  font-weight: 900;
  line-height: 0.9;
  text-transform: uppercase;
}
</style>
