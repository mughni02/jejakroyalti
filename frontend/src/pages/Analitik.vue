<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { RefreshCw } from 'lucide-vue-next'
import { api } from '../api/klien.js'
import { useMuat } from '../lib/muat.js'
import { fmtAngka, fmtDesimal, fmtBulan, kapital, JENIS_TEMPAT, STATUS_LISENSI, JENIS_REKAMAN } from '../lib/format.js'
import { warnaSeri, gayaLabel } from '../lib/warna.js'
import KepalaHalaman from '../components/KepalaHalaman.vue'
import KeadaanMuat from '../components/KeadaanMuat.vue'
import TabelHasil from '../components/TabelHasil.vue'
import StripStat from '../components/StripStat.vue'
import DiagramBatang from '../components/DiagramBatang.vue'
import DiagramKolom from '../components/DiagramKolom.vue'
import BlokCypher from '../components/BlokCypher.vue'
import Lencana from '../components/Lencana.vue'

const route = useRoute()
const router = useRouter()

const TAB = [
  { kunci: 'ringkasan', judul: 'Ringkasan' },
  { kunci: 'pagerank', judul: 'PageRank' },
  { kunci: 'betweenness', judul: 'Betweenness' },
  { kunci: 'komunitas', judul: 'Komunitas' },
  { kunci: 'statistik', judul: 'Cover dan lisensi' },
]
const tab = computed(() => (TAB.some((t) => t.kunci === route.params.tab) ? route.params.tab : 'ringkasan'))
const keTab = (k) => router.replace({ name: 'analitik', params: { tab: k === 'ringkasan' ? undefined : k } })

// ---- data per tab (dimuat saat tab dibuka)
const pagerank = useMuat(() => api.get('/analitik/pagerank', { limit: 25 }))
const betweenness = useMuat(() => api.get('/analitik/betweenness', { limit: 25 }))
const komunitas = useMuat(() => api.get('/analitik/komunitas'))
const statistik = useMuat(async () => {
  const [ringkasan, cover, putar, masalah] = await Promise.all([
    api.get('/statistik/ringkasan'),
    api.get('/statistik/cover-terbanyak', { limit: 10 }),
    api.get('/statistik/pemutaran'),
    api.get('/statistik/lisensi-bermasalah', { limit: 50 }),
  ])
  return { ringkasan, cover, putar, masalah }
})
const PEMUAT = { pagerank, betweenness, komunitas, statistik }
const muatTab = (k, paksa = false) => {
  if (k === 'ringkasan') return ['statistik', 'pagerank', 'komunitas'].forEach((x) => muatTab(x, paksa && x !== 'statistik'))
  const m = PEMUAT[k]
  if (paksa || (!m.data.value && !m.memuat.value)) m.jalankan()
}
watch(tab, (k) => muatTab(k), { immediate: true })

// ---- hitung ulang GDS
const hitungUlang = useMuat(() => api.post('/analitik/hitung-ulang'))
async function jalankanHitungUlang() {
  const h = await hitungUlang.jalankan()
  if (h) {
    pagerank.data.value = null
    betweenness.data.value = null
    komunitas.data.value = null
    muatTab(tab.value, true)
  }
}

// ---- peringkat
const PENJELASAN = {
  pagerank:
    'Pengaruh musisi di jaringan kolaborasi: dua musisi terhubung jika terlibat di lagu yang sama (sebagai pencipta atau pembawa rekaman) atau satu band. Bobot = jumlah lagu bersama. Nilai tinggi = prioritas pengawasan hak.',
  betweenness:
    'Seberapa sering seorang musisi berada di jalur terpendek antara musisi lain. Nilai tinggi = penghubung antarkomunitas, kandidat perantara negosiasi lisensi.',
  komunitas:
    'Kelompok musisi yang lebih rapat berkolaborasi satu sama lain (Louvain berbobot). Genre = genre lagu terbanyak di komunitas itu. Berguna untuk segmentasi skena.',
}
const dataPeringkat = computed(() => (tab.value === 'betweenness' ? betweenness : pagerank))
const barisPeringkat = computed(() => (dataPeringkat.value.data.value ?? []).map((b, i) => ({ ...b, peringkat: i + 1 })))
const maksPeringkat = computed(() => Math.max(1e-12, ...barisPeringkat.value.map((b) => b.nilai)))
const kolomPeringkat = computed(() => [
  { kunci: 'peringkat', judul: '#', lebar: '52px' },
  { kunci: 'nama', judul: 'Musisi' },
  { kunci: 'komunitas', judul: 'Komunitas', lebar: '220px' },
  { kunci: 'nilai', judul: tab.value === 'betweenness' ? 'Betweenness' : 'PageRank', kanan: true, lebar: '260px' },
])

// ---- komunitas
const KOMUNITAS_TAMPIL = 12
const komunitasTampil = computed(() => (komunitas.data.value ?? []).filter((k) => k.jumlah_anggota > 1).slice(0, KOMUNITAS_TAMPIL))
const komunitasSisa = computed(() => (komunitas.data.value?.length ?? 0) - komunitasTampil.value.length)

const jumlahKomunitas = computed(() => (komunitas.data.value ?? []).filter((k) => k.jumlah_anggota > 1).length)

// ---- statistik
const s = computed(() => statistik.data.value)
const stripStatistik = computed(() => {
  const r = s.value?.ringkasan
  if (!r) return []
  const lisAktif = r.lisensi_per_status.filter((x) => x.status === 'aktif').reduce((a, x) => a + x.jumlah, 0)
  const lisTotal = r.lisensi_per_status.reduce((a, x) => a + x.jumlah, 0)
  const nov = r.putar_per_bulan.find((p) => p.bulan === '2026-11')?.jumlah
  return [
    { label: 'Kali putar, Sep sampai Nov', nilai: fmtAngka(r.total_putar), sub: `${fmtAngka(nov)} di November` },
    { label: `Rekaman dari ${fmtAngka(r.node.Lagu)} lagu`, nilai: fmtAngka(r.node.Rekaman), sub: `${fmtAngka(r.node.Label)} label` },
    { label: 'Musisi', nilai: fmtAngka(r.node.Musisi), sub: jumlahKomunitas.value ? `${jumlahKomunitas.value} komunitas` : undefined },
    { label: 'Lisensi aktif', nilai: `${fmtAngka(lisAktif)} / ${fmtAngka(lisTotal)}` },
    { label: 'Sengketa simulasi', nilai: fmtAngka(r.node.Sengketa), sub: 'semua fiktif' },
  ]
})
const dataCover = computed(() =>
  (s.value?.cover ?? []).map((c) => ({
    kunci: c.lagu_id,
    label: c.judul,
    nilai: c.jumlah_cover,
    sub: c.generasi_terdalam > 1 ? `${c.generasi_terdalam} generasi` : '',
  })),
)
const bulanPutar = computed(() => [...new Set((s.value?.putar ?? []).map((p) => p.bulan))].sort())
const seriBulan = computed(() =>
  bulanPutar.value.map((b, i) => ({ kunci: b, label: fmtBulan(b, true), warna: warnaSeri()[i % 3] })),
)
const kategoriTempat = computed(() => {
  const total = new Map()
  for (const p of s.value?.putar ?? []) total.set(p.jenis, (total.get(p.jenis) ?? 0) + p.jumlah)
  return [...total].sort((a, b) => b[1] - a[1]).map(([k]) => ({ kunci: k, label: JENIS_TEMPAT[k] ?? k }))
})
const nilaiPutar = (jenis, bulan) => s.value?.putar.find((p) => p.jenis === jenis && p.bulan === bulan)?.jumlah ?? 0

const kolomMasalah = [
  { kunci: 'judul', judul: 'Rekaman' },
  { kunci: 'lagu_judul', judul: 'Lagu' },
  { kunci: 'jenis', judul: 'Jenis', lebar: '90px' },
  { kunci: 'masalah', judul: 'Masalah', lebar: '150px' },
  { kunci: 'putar_bulan_ini', judul: 'Putar Nov', kanan: true, lebar: '92px' },
  { kunci: 'putar_total', judul: 'Total', kanan: true, lebar: '80px' },
]
</script>

<template>
  <div>
    <KepalaHalaman
      judul="Analitik"
      deskripsi="Siapa yang paling berpengaruh, dan di mana musiknya paling sering diputar."
    >
      <button class="tombol t-kedua" :disabled="hitungUlang.memuat.value" @click="jalankanHitungUlang">
        <RefreshCw class="size-3.5" :class="hitungUlang.memuat.value && 'animate-spin'" />
        {{ hitungUlang.memuat.value ? 'Menghitung…' : 'Hitung ulang GDS' }}
      </button>
    </KepalaHalaman>

    <div class="tepi-halaman pb-10">
      <div v-if="hitungUlang.data.value || hitungUlang.galat.value" class="mb-5 space-y-2">
        <KeadaanMuat :galat="hitungUlang.galat.value" @ulang="jalankanHitungUlang">
          <div class="flex flex-wrap items-center gap-2 text-[13px]">
            <Lencana nada="baik" teks="Selesai" />
            <span>{{ hitungUlang.data.value.pesan }}</span>
            <span class="font-mono text-[11.5px] text-tinta-3">{{ hitungUlang.data.value.durasi_detik }} dtk</span>
          </div>
          <BlokCypher class="mt-2" :cypher="hitungUlang.data.value.cypher" judul="Cypher hitung ulang GDS" />
        </KeadaanMuat>
      </div>

      <nav class="deret-tab mb-7" role="tablist">
        <button
          v-for="t in TAB"
          :key="t.kunci"
          role="tab"
          :aria-selected="tab === t.kunci"
          @click="keTab(t.kunci)"
        >
          {{ t.judul }}
        </button>
      </nav>

      <!-- Ringkasan -->
      <section v-if="tab === 'ringkasan'" class="space-y-8">
        <KeadaanMuat :memuat="statistik.memuat.value" :galat="statistik.galat.value" :baris="3" @ulang="muatTab('statistik', true)">
          <StripStat v-if="s" :item="stripStatistik" />
        </KeadaanMuat>
        <div class="grid xl:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)] gap-5 items-stretch">
          <div class="panel !rounded-[28px] p-6">
            <h2 class="text-[17px] font-semibold">Musisi paling berpengaruh</h2>
            <p class="text-[13.5px] text-tinta-2 mb-3">Nilai PageRank di jaringan kolaborasi</p>
            <KeadaanMuat :memuat="pagerank.memuat.value" :galat="pagerank.galat.value" :baris="8" @ulang="muatTab('pagerank', true)">
              <ol class="divide-y divide-garis">
                <li v-for="m in (pagerank.data.value ?? []).slice(0, 8)" :key="m.musisi_id" class="flex items-center justify-between gap-4 py-2">
                  <span class="min-w-0">
                    <span class="block text-[14.5px] font-medium truncate">{{ m.nama }}</span>
                    <span v-if="m.komunitas != null" class="block text-[12.5px] text-tinta-2 truncate">Komunitas {{ m.komunitas }}, {{ m.komunitas_genre }}</span>
                  </span>
                  <span class="text-[14px] tabular-nums">{{ fmtDesimal(m.nilai, 3) }}</span>
                </li>
              </ol>
              <button class="tombol t-kedua t-kecil mt-3" @click="keTab('pagerank')">Lihat 25 teratas</button>
            </KeadaanMuat>
          </div>
          <div class="panel !rounded-[28px] p-6 min-w-0">
            <h2 class="text-[17px] font-semibold">Pemutaran per jenis tempat usaha</h2>
            <p class="text-[13.5px] text-tinta-2 mb-4">Jumlah putar per bulan, 2026</p>
            <KeadaanMuat :memuat="statistik.memuat.value" :galat="statistik.galat.value" :baris="8" @ulang="muatTab('statistik', true)">
              <DiagramKolom v-if="s" :kategori="kategoriTempat" :seri="seriBulan" :nilai="nilaiPutar" :tinggi="400" />
            </KeadaanMuat>
          </div>
        </div>
      </section>

      <!-- PageRank & Betweenness -->
      <section v-else-if="tab === 'pagerank' || tab === 'betweenness'">
        <p class="text-[14.5px] text-tinta-2 max-w-[80ch] mb-5">{{ PENJELASAN[tab] }}</p>
        <KeadaanMuat
          :memuat="dataPeringkat.memuat.value"
          :galat="dataPeringkat.galat.value"
          :baris="10"
          @ulang="muatTab(tab, true)"
        >
          <div class="panel overflow-hidden">
            <TabelHasil :kolom="kolomPeringkat" :baris="barisPeringkat" kunci-baris="musisi_id">
              <template #sel-peringkat="{ nilai }">
                <span class="font-mono text-[12px] text-tinta-3">{{ nilai }}</span>
              </template>
              <template #sel-nama="{ baris }">
                <span class="font-medium">{{ baris.nama }}</span>
                <span class="ml-2 text-[11.5px] text-tinta-3">{{ baris.tipe === 'Group' ? 'grup' : 'perorangan' }}</span>
              </template>
              <template #sel-komunitas="{ baris }">
                <span v-if="baris.komunitas != null" class="text-[12.5px]">
                  <span class="font-mono text-tinta-3">K{{ baris.komunitas }}</span>
                  <span class="text-tinta-2"> · {{ baris.komunitas_genre }}</span>
                </span>
                <span v-else class="text-tinta-3">—</span>
              </template>
              <template #sel-nilai="{ nilai }">
                <div class="flex items-center justify-end gap-3">
                  <div class="w-[140px] flex">
                    <div class="h-2 rounded-r-[4px] bg-aksen" :style="{ width: Math.max(1, (nilai / maksPeringkat) * 100) + '%' }" />
                  </div>
                  <span class="w-[72px] text-right tabular-nums">{{ fmtDesimal(nilai, tab === 'betweenness' ? 1 : 3) }}</span>
                </div>
              </template>
            </TabelHasil>
          </div>
          <BlokCypher class="mt-4" :cypher="tab === 'betweenness' ? '// Penghubung antar-komunitas (hasil GDS sudah tersimpan di node)\nMATCH (m:Musisi)\nRETURN m.nama AS musisi, m.betweenness AS nilai, m.komunitas AS komunitas\nORDER BY nilai DESC\nLIMIT 25' : '// Musisi paling berpengaruh (hasil GDS sudah tersimpan di node)\nMATCH (m:Musisi)\nRETURN m.nama AS musisi, m.pagerank AS nilai, m.komunitas AS komunitas\nORDER BY nilai DESC\nLIMIT 25'" />
        </KeadaanMuat>
      </section>

      <!-- Komunitas -->
      <section v-else-if="tab === 'komunitas'">
        <p class="text-[14.5px] text-tinta-2 max-w-[80ch] mb-5">{{ PENJELASAN.komunitas }}</p>
        <KeadaanMuat :memuat="komunitas.memuat.value" :galat="komunitas.galat.value" :baris="8" @ulang="muatTab('komunitas', true)">
          <div class="grid sm:grid-cols-2 xl:grid-cols-3 gap-4">
            <article v-for="k in komunitasTampil" :key="k.komunitas" class="panel p-6">
              <header class="flex items-baseline justify-between gap-3">
                <div class="min-w-0">
                  <span class="font-mono text-[11.5px] text-tinta-3">K{{ k.komunitas }}</span>
                  <h3 class="text-[15px] font-semibold truncate">{{ kapital(k.genre) }}</h3>
                </div>
                <span class="text-[12px] text-tinta-2 whitespace-nowrap">
                  <span class="font-semibold text-tinta tabular-nums">{{ k.jumlah_anggota }}</span> musisi
                </span>
              </header>
              <ol class="mt-3 space-y-1.5">
                <li v-for="a in k.anggota" :key="a.musisi_id" class="grid grid-cols-[minmax(0,1fr)_64px] items-center gap-3 text-[12.5px]">
                  <span class="truncate">{{ a.nama }}</span>
                  <span class="flex">
                    <span
                      class="h-1.5 rounded-r-[3px]"
                      :style="{ width: Math.max(4, (a.pagerank / (k.anggota[0]?.pagerank || 1)) * 100) + '%', background: gayaLabel('Musisi').warna }"
                    />
                  </span>
                </li>
              </ol>
              <p v-if="k.jumlah_anggota > k.anggota.length" class="mt-2 text-[11.5px] text-tinta-3">
                dan {{ k.jumlah_anggota - k.anggota.length }} lainnya. Panjang batang = PageRank.
              </p>
            </article>
          </div>
          <p v-if="komunitasSisa > 0" class="mt-4 text-[12.5px] text-tinta-3">
            {{ komunitasSisa }} komunitas kecil lainnya (termasuk musisi tanpa kolaborasi) tidak ditampilkan.
          </p>
          <BlokCypher
            class="mt-4"
            cypher="// Komunitas (Louvain): ukuran dan genre dominan. Komunitas -1 = tidak berkolaborasi.
MATCH (m:Musisi)
WHERE m.komunitas > 0
RETURN m.komunitas AS komunitas, m.komunitas_genre AS genre, count(m) AS anggota
ORDER BY anggota DESC"
          />
        </KeadaanMuat>
      </section>

      <!-- Statistik -->
      <section v-else-if="tab === 'statistik'">
        <KeadaanMuat :memuat="statistik.memuat.value" :galat="statistik.galat.value" :baris="10" @ulang="muatTab('statistik', true)">
          <div v-if="s" class="space-y-8">
            <div class="space-y-8">
              <div class="panel p-6">
                <h3 class="text-[16px] font-semibold">Lagu dengan cover terbanyak</h3>
                <p class="text-[13px] text-tinta-2 mb-3">Termasuk cover dari cover. Klik lagu untuk membuka pohonnya.</p>
                <DiagramBatang
                  :data="dataCover"
                  judul-label="Lagu"
                  judul-nilai="Jumlah cover"
                  dapat-dipilih
                  @pilih="(d) => router.push({ name: 'lagu', params: { id: d.kunci } })"
                />
              </div>
              <div class="min-w-0">
              <div class="flex items-baseline justify-between gap-4 mb-2.5">
                <h3 class="text-[15px] font-semibold">Cover dan sampling tanpa lisensi aktif</h3>
                <span class="text-[13px] text-tinta-3">Hanya lagu berpencipta, urut dari yang paling sering diputar</span>
              </div>
              <div class="panel overflow-hidden">
                <TabelHasil :kolom="kolomMasalah" :baris="s.masalah" kunci-baris="rekaman_id" tinggi-maks="460px">
                  <template #sel-judul="{ baris }">
                    <div class="font-medium leading-snug">{{ baris.judul }}</div>
                    <div class="text-[11.5px] text-tinta-3">{{ baris.pelaku?.join(', ') }}</div>
                  </template>
                  <template #sel-jenis="{ nilai }">{{ JENIS_REKAMAN[nilai] ?? nilai }}</template>
                  <template #sel-masalah="{ nilai }">
                    <Lencana v-bind="STATUS_LISENSI[nilai] ?? { teks: nilai }" />
                  </template>
                </TabelHasil>
              </div>
            </div>

            </div>

            <BlokCypher :cypher="s.ringkasan.cypher" judul="Contoh Cypher agregasi" />
          </div>
        </KeadaanMuat>
      </section>
    </div>
  </div>
</template>
