<script setup>
import { OctagonAlert, RefreshCw } from 'lucide-vue-next'

// Satu tempat untuk tiga keadaan: memuat (kerangka), galat, dan kosong.
// Atribut (mis. class) hanya dipasang pada tampilan keadaan, bukan pada isi slot.
defineOptions({ inheritAttrs: false })
defineProps({
  memuat: Boolean,
  galat: { type: String, default: null },
  kosong: Boolean,
  pesanKosong: { type: String, default: 'Tidak ada data.' },
  baris: { type: Number, default: 4 },
})
defineEmits(['ulang'])
</script>

<template>
  <div v-if="memuat" v-bind="$attrs" class="space-y-2.5 py-2" aria-busy="true" aria-label="Memuat">
    <div v-for="i in baris" :key="i" class="kerangka h-4" :style="{ width: `${92 - ((i * 17) % 35)}%` }" />
  </div>
  <div
    v-else-if="galat"
    v-bind="$attrs"
    class="flex items-start gap-2.5 rounded-md border border-kritis/35 bg-kritis-latar px-3.5 py-3 text-[13px] text-kritis-teks"
    role="alert"
  >
    <OctagonAlert class="size-4 mt-0.5 shrink-0 text-kritis" :stroke-width="2.2" />
    <div class="flex-1 min-w-0">
      <div class="font-semibold">Gagal memuat data</div>
      <div class="mt-0.5 break-words">{{ galat }}</div>
    </div>
    <button class="tombol t-kedua t-kecil shrink-0" @click="$emit('ulang')">
      <RefreshCw class="size-3.5" /> Coba lagi
    </button>
  </div>
  <div v-else-if="kosong" v-bind="$attrs" class="py-8 text-center text-[13px] text-tinta-3">{{ pesanKosong }}</div>
  <slot v-else />
</template>
