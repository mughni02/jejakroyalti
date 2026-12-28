<script setup>
import { computed } from 'vue'
import { gayaLabel } from '../lib/warna.js'

// Gambar kecil dari sebuah graf bukti: { titik: [[x, y, label, bermasalah?]], garis: [[i, j]] }, x dan y dari 0 sampai 1.
const props = defineProps({ graf: { type: Object, required: true } })
const S = 50
const R = 2.6
const TEPI = R + S * 0.14
const p = (v) => TEPI + v * (S - 2 * TEPI)
const garis = computed(() => props.graf.garis.map(([a, b]) => [props.graf.titik[a], props.graf.titik[b]]))
</script>

<template>
  <svg :viewBox="`0 0 ${S} ${S}`" class="size-full" aria-hidden="true">
    <line v-for="([a, b], i) in garis" :key="i" :x1="p(a[0])" :y1="p(a[1])" :x2="p(b[0])" :y2="p(b[1])" stroke="#fff" stroke-opacity=".5" stroke-width=".85" />
    <circle v-for="(t, i) in graf.titik" :key="i" :cx="p(t[0])" :cy="p(t[1])" :r="t[3] ? R * 1.35 : R" :fill="t[3] ? '#ff5a36' : gayaLabel(t[2]).warna" />
  </svg>
</template>
