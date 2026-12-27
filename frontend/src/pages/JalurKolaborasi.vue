<script setup>
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Route as IkonJalur } from 'lucide-vue-next'
import { api } from '../api/klien.js'
import { useMuat } from '../lib/muat.js'
import KepalaHalaman from '../components/KepalaHalaman.vue'
import PencarianEntitas from '../components/PencarianEntitas.vue'
import KeadaanMuat from '../components/KeadaanMuat.vue'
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

// Dibuka dari klik node graf: /jalur?ke=<musisi_id> atau /jalur?dari=<label_id>
const route = useRoute()
const galatIsi = ref('')
watch(
  () => [route.query.dari, route.query.ke],
  async ([dari, ke]) => {
    if (!dari && !ke) return
    galatIsi.value = ''
    hasil.data.value = null
    try {
      if (dari) {
        const l = (await api.get('/label')).find((x) => x.label_id === dari)
        tipeAsal.value = 'label'
        asal.value = l ? { ...l, id: l.label_id } : null
      }
      if (ke) {
        const m = (await api.get('/musisi', { limit: 500 })).find((x) => x.musisi_id === ke)
        tujuan.value = m ? { ...m, id: m.musisi_id } : null
      }
      telusuri()
    } catch (e) {
      galatIsi.value = e.message
    }
  },
  { immediate: true },
)

// Kalimat per lompatan, dibaca searah relasinya di Neo4j
const KALIMAT = { MERILIS: 'merilis', MEREKAM: 'adalah rekaman dari lagu', MENCIPTAKAN: 'menciptakan', MEMBAWAKAN: 'membawakan', ANGGOTA_DARI: 'adalah anggota band' }
const kalimat = (tipe) => KALIMAT[tipe] ?? tipe.toLowerCase().replaceAll('_', ' ')
</script>

<template>
  <div>
    <KepalaHalaman judul="Jalur Kolaborasi" deskripsi="Cari perantara tercepat dari label atau musisi ke seorang pencipta." />

    <div class="tepi-halaman pb-10 space-y-5">
      <form class="panel !rounded-[28px] p-5 lg:p-6 grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto] items-end" @submit.prevent="telusuri">
        <div>
          <div class="flex items-center justify-between mb-2">
            <label class="label-isian !mb-0" for="asal">Dari label atau musisi</label>
            <div class="segmen !p-0.5 -my-1">
              <button type="button" :aria-pressed="tipeAsal === 'label'" @click="gantiTipe('label')">Label</button>
              <button type="button" :aria-pressed="tipeAsal === 'musisi'" @click="gantiTipe('musisi')">Musisi</button>
            </div>
          </div>
          <PencarianEntitas id="asal" :key="tipeAsal" v-model="asal" :jenis="tipeAsal" :placeholder="tipeAsal === 'label' ? 'Nama label' : 'Nama musisi'" />
        </div>
        <div>
          <label class="label-isian" for="tujuan">Ke musisi atau pencipta</label>
          <PencarianEntitas id="tujuan" v-model="tujuan" jenis="musisi" placeholder="Nama musisi atau pencipta" />
        </div>
        <button class="tombol t-utama" :disabled="!asal || !tujuan || hasil.memuat.value">Telusuri jalur</button>
      </form>

      <KeadaanMuat :memuat="hasil.memuat.value" :galat="hasil.galat.value || galatIsi || null" :baris="3" @ulang="telusuri">
        <section v-if="hasil.data.value?.ditemukan" class="kartu-graf rounded-[28px] overflow-hidden [--tinggi-jalur:540px] sm:[--tinggi-jalur:230px]">
          <h2 class="px-6 pt-5 text-[18px] font-semibold tracking-[-0.01em]">Terhubung dalam {{ hasil.data.value.panjang }} lompatan</h2>
          <GrafView polos :elements="hasil.data.value.elements" tata="jalur" tinggi="var(--tinggi-jalur)" kembali="Kembali ke jalur" />
        </section>
        <div v-else-if="hasil.data.value" class="panel px-7 py-8">
          <h2 class="text-[16px] font-semibold">Tidak ada jalur dalam 10 lompatan</h2>
          <p class="mt-1 text-[14px] text-tinta-2">
            Kedua pihak tidak terhubung lewat rilis, rekaman, cipta, atau keanggotaan band. Coba tujuan lain.
          </p>
        </div>
        <div v-else class="panel px-7 py-8 text-[14.5px] text-tinta-2">
          <template v-if="tujuan && !asal">Pilih label atau musisi asal untuk melihat jalur ke <strong class="text-tinta font-semibold">{{ tujuan.nama }}</strong>.</template>
          <template v-else-if="asal && !tujuan">Pilih musisi tujuan untuk melihat jalur dari <strong class="text-tinta font-semibold">{{ asal.nama }}</strong>.</template>
          <template v-else>Isi asal dan tujuan, atau pakai salah satu contoh di bawah.</template>
        </div>
      </KeadaanMuat>

      <div class="grid gap-x-12 gap-y-7 pt-3" :class="hasil.data.value?.ditemukan && 'lg:grid-cols-[minmax(0,1.8fr)_minmax(0,1fr)]'">
        <section v-if="hasil.data.value?.ditemukan">
          <h2 class="text-[16px] font-semibold mb-3">Cara membaca jalur ini</h2>
          <ol class="space-y-2 text-[14.5px] text-tinta-2 list-decimal pl-6 marker:text-tinta-3">
            <li v-for="(l, i) in hasil.data.value.langkah" :key="i">
              <span class="text-tinta">{{ l.arah === 'maju' ? l.dari.nama : l.ke.nama }}</span>
              {{ kalimat(l.tipe) }}
              <span class="text-tinta">{{ l.arah === 'maju' ? l.ke.nama : l.dari.nama }}</span>.
            </li>
          </ol>
          <BlokCypher class="mt-6" :cypher="hasil.data.value.cypher" />
        </section>
        <section>
          <h2 class="text-[16px] font-semibold mb-3">Coba jalur lain</h2>
          <div class="flex flex-wrap gap-2.5">
            <button v-for="c in CONTOH" :key="c.asal + c.tujuan" class="pil" @click="pakaiContoh(c)">
              <IkonJalur class="size-4" /> {{ c.asal }} ke {{ c.tujuan }}
            </button>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>
