<script setup>
import { Monitor, Moon, Sun } from 'lucide-vue-next'
import { aturTema, tema, NAMA_TEMA, URUTAN_TEMA } from '../lib/tema.js'
import { barisStatus, masalahStatus } from '../lib/status.js'
import { TENANG } from '../lib/gerak.js'
import CatatanKaki from './CatatanKaki.vue'
import Kaca from './Kaca.vue'

defineProps({ tampil: Boolean })
const IKON = { sistem: Monitor, terang: Sun, gelap: Moon }
const WARNA_TITIK = { baik: 'bg-baik', kritis: 'bg-kritis', peringatan: 'bg-peringatan', info: 'bg-info', netral: 'bg-tinta-3' }

function pilih(t) {
  if (document.startViewTransition && !TENANG.matches) document.startViewTransition(() => aturTema(t))
  else aturTema(t)
}
</script>

<template>
  <Kaca class="melayang panel-tampilan" :class="tampil && 'tampil'" role="dialog" aria-label="Tampilan dan status" :inert="!tampil" :tebal="16" :kuat="60">
    <h2 class="text-[15px] font-bold">Tampilan</h2>
    <div class="mt-3 grid grid-cols-3 gap-1.5" role="radiogroup" aria-label="Tema">
      <button v-for="t in URUTAN_TEMA" :key="t" type="button" role="radio" class="pilih-tema" :aria-checked="tema.pilihan === t" @click="pilih(t)">
        <component :is="IKON[t]" class="size-5" :stroke-width="1.9" />{{ NAMA_TEMA[t] }}
      </button>
    </div>
    <h2 class="mt-5 text-[15px] font-bold">Status</h2>
    <dl class="mt-2 space-y-1.5 text-[13.5px]">
      <div v-for="b in barisStatus" :key="b.nama" class="flex items-center gap-2.5">
        <span class="size-2 rounded-full shrink-0" :class="WARNA_TITIK[b.nada]" />
        <dt class="w-16 text-tinta-2">{{ b.nama }}</dt>
        <dd class="font-semibold">{{ b.nilai }}</dd>
      </div>
    </dl>
    <p v-if="masalahStatus" class="mt-2.5 text-[13px] text-kritis-teks">{{ masalahStatus }}</p>
    <p class="mt-4 pt-4 border-t border-garis text-[12.5px] text-tinta-2">Tanggal acuan data 5 Desember 2026. Data pemutaran September sampai November 2026.</p>
    <CatatanKaki class="mt-2 !text-left" />
  </Kaca>
</template>
