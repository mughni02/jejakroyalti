<script setup>
// Bola pembuka: pohon cover Bengawan Solo yang sebenarnya (1 lagu, rekaman asli, 9 cover, 1 tanpa lisensi aktif).
const ASLI = [107.7, 87.5]
const COVER = [
  { p: [88, 51.8], dari: ASLI },
  { p: [117.8, 39.9], dari: ASLI },
  { p: [150, 57.7], dari: ASLI },
  { p: [163.6, 94], dari: ASLI },
  { p: [150, 129.7], dari: ASLI },
  { p: [116, 151.7], dari: ASLI },
  { p: [78, 151.7], dari: ASLI },
  { p: [56, 59.5], dari: [88, 51.8], tanpaLisensi: true },
  { p: [35.7, 87.5], dari: [56, 59.5] },
]
</script>

<template>
  <svg viewBox="0 0 196 196" class="bola" role="img" aria-label="Pohon cover lagu Bengawan Solo">
    <defs>
      <radialGradient id="isi-bola" cx="0.33" cy="0.28" r="0.8">
        <stop offset="0" stop-color="#3BA3C2" />
        <stop offset="0.5" stop-color="#124254" />
        <stop offset="1" stop-color="#05080B" />
      </radialGradient>
    </defs>
    <circle cx="98" cy="98" r="97.5" fill="url(#isi-bola)" stroke="#8fd0e3" stroke-opacity="0.5" />
    <g stroke="#fff" stroke-opacity="0.55" stroke-width="1.4">
      <line pathLength="1" x1="79.7" y1="103.5" :x2="ASLI[0]" :y2="ASLI[1]" />
      <line
        v-for="(c, i) in COVER"
        :key="i"
        pathLength="1"
        :x1="c.dari[0]"
        :y1="c.dari[1]"
        :x2="c.p[0]"
        :y2="c.p[1]"
        :style="{ animationDelay: `${c.dari === ASLI ? 200 : i === 7 ? 650 : 1000}ms` }"
      />
    </g>
    <circle v-for="(c, i) in COVER" :key="i" :cx="c.p[0]" :cy="c.p[1]" :r="c.tanpaLisensi ? 8 : 6" fill="#E76624" :stroke="c.tanpaLisensi ? '#FF8F8F' : 'none'" stroke-width="3" />
    <circle :cx="ASLI[0]" :cy="ASLI[1]" r="8" fill="#E76624" stroke="#fff" stroke-width="2" />
    <circle cx="79.7" cy="103.5" r="11" fill="#338CED" stroke="#fff" stroke-width="2" />
  </svg>
</template>

<style scoped>
.bola {
  border-radius: 50%;
  box-shadow: 0 0 90px 10px #17688166;
}
line {
  stroke-dasharray: 1;
  animation: tarik 450ms cubic-bezier(0.2, 0, 0, 1) backwards;
}
@keyframes tarik {
  from { stroke-dashoffset: 1; }
}
@media (prefers-reduced-motion: reduce) {
  line { animation: none; }
}
</style>
