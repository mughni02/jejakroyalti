<script setup>
import { computed, ref } from 'vue'
import TabelHasil from './TabelHasil.vue'

/*
  Grafik batang horizontal satu seri (peringkat).
  data: [{ kunci, label, nilai, sub? }]
  Batang tipis (≤ 14px), ujung data membulat 4px, pangkal rata; nilai di ujung batang; tooltip saat hover.
*/
const props = defineProps({
  data: { type: Array, default: () => [] },
  format: { type: Function, default: (v) => new Intl.NumberFormat('id-ID').format(v) },
  warna: { type: String, default: null }, // null = warna info (ikut tema)
  judulLabel: { type: String, default: 'Nama' },
  judulNilai: { type: String, default: 'Nilai' },
  dapatDipilih: Boolean,
})
const emit = defineEmits(['pilih'])

const mode = ref('grafik')
const maks = computed(() => Math.max(1e-12, ...props.data.map((d) => d.nilai ?? 0)))
const lebar = (v) => `${Math.max(0.6, ((v ?? 0) / maks.value) * 100)}%`
const melayang = ref(null)
</script>

<template>
  <div>
    <div class="flex justify-end mb-2">
      <div class="segmen">
        <button :aria-pressed="mode === 'grafik'" @click="mode = 'grafik'">Grafik</button>
        <button :aria-pressed="mode === 'tabel'" @click="mode = 'tabel'">Tabel</button>
      </div>
    </div>

    <ol v-if="mode === 'grafik'" class="space-y-px" role="list">
      <li
        v-for="(d, i) in data"
        :key="d.kunci"
        class="relative grid grid-cols-[minmax(0,44%)_minmax(0,1fr)] items-center gap-3 h-8 px-2 -mx-2 rounded"
        :class="[dapatDipilih && 'cursor-pointer', melayang === i && 'bg-sorot/70']"
        @mouseenter="melayang = i"
        @mouseleave="melayang = null"
        @click="dapatDipilih && emit('pilih', d)"
      >
        <div class="min-w-0 flex items-baseline gap-2">
          <span class="font-mono text-[11px] text-tinta-3 w-5 shrink-0 text-right tabular-nums">{{ i + 1 }}</span>
          <span class="truncate text-[13px] font-medium" :title="d.label">{{ d.label }}</span>
        </div>
        <div class="flex items-center gap-2 min-w-0">
          <div class="h-3 rounded-r-[4px] shrink-0" :class="!warna && 'bg-info'" :style="{ width: `calc(${lebar(d.nilai)} * 0.78)`, background: warna || undefined }" />
          <span class="text-[12px] text-tinta-2 tabular-nums whitespace-nowrap">{{ format(d.nilai) }}</span>
          <span v-if="d.sub" class="text-[11px] text-tinta-3 whitespace-nowrap truncate">{{ d.sub }}</span>
        </div>
        <div
          v-if="melayang === i"
          class="absolute z-10 right-2 -top-8 rounded-md bg-tinta text-kertas text-[11.5px] px-2 py-1 pointer-events-none whitespace-nowrap"
        >
          {{ d.label }} · <span class="font-semibold">{{ format(d.nilai) }}</span>
        </div>
      </li>
    </ol>

    <TabelHasil
      v-else
      :kolom="[
        { kunci: 'label', judul: judulLabel },
        { kunci: 'sub', judul: 'Keterangan' },
        { kunci: 'nilai', judul: judulNilai, kanan: true, format: (v) => format(v) },
      ]"
      :baris="data"
      kunci-baris="kunci"
    />
  </div>
</template>
