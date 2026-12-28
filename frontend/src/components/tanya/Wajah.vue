<script setup>
import { computed } from 'vue'
import { MessageCircle } from 'lucide-vue-next'
import { MINI_UJI } from '../../lib/mini-uji.js'
import GrafMini from '../GrafMini.vue'

// Bulatan di depan pertanyaan: gambar mini graf buktinya, atau ikon percakapan kalau belum ada grafnya.
const props = defineProps({
  entri: { type: Object, default: null },
  kode: { type: String, default: '' }, // Q1, Q2, Q3: bentuk graf dari hasil evaluasi
})
const graf = computed(() => props.entri?.mini ?? (props.entri ? null : MINI_UJI[props.kode]) ?? null)
</script>

<template>
  <span class="wajah">
    <GrafMini v-if="graf" :graf="graf" />
    <MessageCircle v-else class="size-[20px]" :stroke-width="1.8" />
    <i v-if="entri?.status === 'memuat'" class="piringan absolute -right-0.5 -bottom-0.5 !size-[17px]" />
  </span>
</template>
