<script setup>
import { onBeforeUnmount, ref } from 'vue'
import { RotateCcw, ShieldCheck } from 'lucide-vue-next'
import { fmtUsd } from '../../lib/format.js'
import { PERTANYAAN_UJI, CONTOH_LAIN, judulTanya } from '../../lib/pertanyaan.js'
import { adaGraf, biayaSesi, layar, riwayat, sedangMemuat } from '../../lib/percakapan.js'
import Wajah from './Wajah.vue'

// Daftar di sisi kiri jendela: pertanyaan yang sudah diajukan dan pertanyaan contoh.
const emit = defineEmits(['tanya', 'mulai-dari', 'lompat', 'ulangi'])

// Menanyakan contoh saat sudah ada percakapan berarti reset dari awal dan memakai kredit LLM, jadi perlu klik dua kali.
const tunggu = ref(null)
let pewaktu = null
function pilih(teks) {
  if (sedangMemuat.value) return
  if (!riwayat.value.length) return emit('tanya', teks)
  clearTimeout(pewaktu)
  if (tunggu.value === teks) {
    tunggu.value = null
    return emit('mulai-dari', teks)
  }
  tunggu.value = teks
  pewaktu = setTimeout(() => (tunggu.value = null), 3500)
}
onBeforeUnmount(() => clearTimeout(pewaktu))

function keadaan(e) {
  if (e.status === 'memuat') return 'Agen sedang bekerja…'
  if (e.status === 'galat') return 'Gagal dijawab'
  return adaGraf(e) ? `${e.hasil.elements.nodes.length} node, ${e.hasil.elements.edges.length} relasi` : 'Selesai, tanpa graf'
}
</script>

<template>
  <aside class="daftar-tanya">
    <h2 class="px-3 text-[21px] font-bold tracking-[-0.02em]">Tanya Royalti</h2>

    <div class="gulir-biasa flex-1 min-h-0 mt-4 pb-3">
      <template v-if="riwayat.length">
        <h3 class="judul-daftar !pt-0">Percakapan ini</h3>
        <div v-for="e in riwayat" :key="e.id" class="relative group">
          <button type="button" class="orang" :aria-current="layar.aktif === e.id" :title="e.pertanyaan" @click="emit('lompat', e)">
            <Wajah :entri="e" />
            <span class="min-w-0">
              <b class="line-clamp-2">{{ judulTanya(e.pertanyaan) }}</b>
              <small :class="e.status === 'galat' && '!text-kritis-teks'">{{ keadaan(e) }}</small>
            </span>
          </button>
          <button
            type="button"
            class="ulangi"
            title="Buang pertanyaan ini dan semua sesudahnya, lalu tulis ulang di kotak tanya"
            :aria-label="`Ulangi dari: ${judulTanya(e.pertanyaan)}`"
            @click="emit('ulangi', e)"
          >
            <RotateCcw class="size-[15px]" />
          </button>
        </div>
        <h3 class="judul-daftar">Mulai lagi dari awal</h3>
        <button
          v-for="t in [...PERTANYAAN_UJI.map((q) => q.teks), ...CONTOH_LAIN]"
          :key="t"
          type="button"
          class="contoh"
          :class="tunggu === t && 'pasti'"
          :disabled="sedangMemuat"
          :title="t"
          @click="pilih(t)"
        >
          {{ tunggu === t ? 'Klik lagi untuk reset dan menanyakan ini' : judulTanya(t) }}
        </button>
      </template>

      <template v-else>
        <h3 class="judul-daftar !pt-0">Pertanyaan uji</h3>
        <button v-for="q in PERTANYAAN_UJI" :key="q.kode" type="button" class="orang" :title="q.teks" @click="pilih(q.teks)">
          <Wajah :kode="q.kode" />
          <span class="min-w-0"><b>{{ q.judul }}</b><small>{{ q.ringkas }}</small></span>
        </button>
        <h3 class="judul-daftar">Contoh lain</h3>
        <button v-for="t in CONTOH_LAIN" :key="t" type="button" class="contoh" @click="pilih(t)">{{ t }}</button>
      </template>
    </div>

    <div class="kaki-daftar">
      <ShieldCheck class="size-[15px] mt-px" :stroke-width="1.9" />
      <p>Cypher dari LLM hanya membaca data<br /><span class="tabular-nums">Biaya sesi {{ fmtUsd(biayaSesi) }}</span></p>
    </div>
  </aside>
</template>
