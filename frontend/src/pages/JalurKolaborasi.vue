<script setup>
import { ref } from 'vue'
import { ArrowRight, Route as IkonJalur } from 'lucide-vue-next'
import { api } from '../api/klien.js'
import { useMuat } from '../lib/muat.js'
import KepalaHalaman from '../components/KepalaHalaman.vue'
import PencarianEntitas from '../components/PencarianEntitas.vue'
import KeadaanMuat from '../components/KeadaanMuat.vue'
import JejakLangkah from '../components/JejakLangkah.vue'
import GrafView from '../components/GrafView.vue'
import BlokCypher from '../components/BlokCypher.vue'

const tipeAsal = ref('label')
const asal = ref(null)
const tujuan = ref(null)

const hasil = useMuat((dari, ke) => api.get('/jalur', { dari, ke }))

function gantiTipe(t) {
  if (tipeAsal.value === t) return
  tipeAsal.value = t
  asal.value = null
}

function telusuri() {
  if (asal.value && tujuan.value) hasil.jalankan(asal.value.id, tujuan.value.id)
}

const CONTOH = [
  { tipe: 'label', asal: 'Rekam Teduh Records', tujuan: 'Gesang Martohartono' },
  { tipe: 'label', asal: 'Akar Rumput Records', tujuan: 'Iwan Fals' },
  { tipe: 'musisi', asal: 'Didi Kempot', tujuan: 'Ahmad Dhani' },
]

async function pakaiContoh(c) {
  tipeAsal.value = c.tipe
  const [daftarAsal, daftarTujuan] = await Promise.all([
    c.tipe === 'label' ? api.get('/label') : api.get('/musisi', { cari: c.asal, limit: 5 }),
    api.get('/musisi', { cari: c.tujuan, limit: 5 }),
  ])
  const a = daftarAsal.find((x) => x.nama === c.asal)
  const t = daftarTujuan.find((x) => x.nama === c.tujuan)
  if (!a || !t) return
  asal.value = { ...a, id: a.label_id ?? a.musisi_id, nama: a.nama }
  tujuan.value = { ...t, id: t.musisi_id, nama: t.nama }
  telusuri()
}
</script>

<template>
  <div>
    <KepalaHalaman
      judul="Jalur Kolaborasi"
      deskripsi="Jalur kenalan terpendek dari label atau musisi ke seorang musisi/pencipta, lewat relasi rilis, membawakan, merekam, mencipta, dan keanggotaan band. Berguna untuk mencari perantara negosiasi lisensi."
    />

    <div class="px-6 lg:px-8 pb-10 space-y-6">
      <form
        class="panel p-4 grid gap-3 lg:grid-cols-[minmax(0,1fr)_20px_minmax(0,1fr)_auto] items-end"
        @submit.prevent="telusuri"
      >
        <div>
          <div class="flex items-center justify-between mb-1.5">
            <label class="label-isian mb-0" for="asal">Dari</label>
            <div class="segmen scale-90 origin-right">
              <button type="button" :aria-pressed="tipeAsal === 'label'" @click="gantiTipe('label')">Label</button>
              <button type="button" :aria-pressed="tipeAsal === 'musisi'" @click="gantiTipe('musisi')">Musisi</button>
            </div>
          </div>
          <PencarianEntitas
            id="asal"
            :key="tipeAsal"
            v-model="asal"
            :jenis="tipeAsal"
            :placeholder="tipeAsal === 'label' ? 'Nama label…' : 'Nama musisi…'"
          />
        </div>
        <ArrowRight class="hidden lg:block size-4 text-tinta-3 mb-2.5" />
        <div>
          <label class="label-isian" for="tujuan">Ke musisi / pencipta</label>
          <PencarianEntitas id="tujuan" v-model="tujuan" jenis="musisi" placeholder="Nama musisi atau pencipta…" />
        </div>
        <button class="tombol t-utama" :disabled="!asal || !tujuan || hasil.memuat.value">
          <IkonJalur class="size-4" /> Telusuri jalur
        </button>
      </form>

      <div class="flex flex-wrap items-center gap-2 -mt-2">
        <span class="text-[12px] text-tinta-3 mr-1">Contoh:</span>
        <button
          v-for="c in CONTOH"
          :key="c.asal + c.tujuan"
          class="h-7 px-2.5 rounded-full border border-garis-kuat bg-panel text-[12px] text-tinta-2 hover:text-tinta hover:border-tinta transition-colors"
          @click="pakaiContoh(c)"
        >
          {{ c.asal }} → {{ c.tujuan }}
        </button>
      </div>

      <KeadaanMuat :memuat="hasil.memuat.value" :galat="hasil.galat.value" :baris="3" @ulang="telusuri">
        <template v-if="hasil.data.value">
          <div v-if="!hasil.data.value.ditemukan" class="panel px-6 py-10 text-center">
            <h2 class="text-[15px] font-semibold">Tidak ada jalur dalam 10 lompatan</h2>
            <p class="mt-1 text-[13px] text-tinta-2">
              Kedua pihak tidak terhubung lewat rilis, rekaman, cipta, atau keanggotaan band. Coba tujuan lain.
            </p>
          </div>
          <div v-else class="space-y-6">
            <div>
              <div class="flex items-baseline gap-3 mb-3">
                <h2 class="text-[15px] font-semibold">Jalur terpendek</h2>
                <span class="font-mono text-[12px] text-tinta-2">{{ hasil.data.value.panjang }} lompatan</span>
                <span class="text-[12px] text-tinta-3">→ relasi searah · ← relasi berlawanan arah</span>
              </div>
              <div class="panel p-4 overflow-x-auto">
                <JejakLangkah :langkah="hasil.data.value.langkah" />
              </div>
            </div>
            <GrafView :elements="hasil.data.value.elements" tata="jalur" tinggi="300px" />
            <ol class="panel divide-y divide-garis text-[13px]">
              <li
                v-for="(l, i) in hasil.data.value.langkah"
                :key="i"
                class="grid grid-cols-[40px_minmax(0,1fr)] gap-2 px-4 py-2.5"
              >
                <span class="font-mono text-[11px] text-tinta-3 pt-0.5">{{ i + 1 }}</span>
                <span>
                  <strong class="font-semibold">{{ l.arah === 'maju' ? l.dari.nama : l.ke.nama }}</strong>
                  <code class="mx-1.5 font-mono text-[11.5px] text-tinta-2">{{ l.tipe }}</code>
                  <strong class="font-semibold">{{ l.arah === 'maju' ? l.ke.nama : l.dari.nama }}</strong>
                </span>
              </li>
            </ol>
            <BlokCypher :cypher="hasil.data.value.cypher" />
          </div>
        </template>
        <div v-else class="panel px-6 py-12 text-center text-[13.5px] text-tinta-2">
          Pilih asal dan tujuan, atau klik salah satu contoh di atas.
        </div>
      </KeadaanMuat>
    </div>
  </div>
</template>
