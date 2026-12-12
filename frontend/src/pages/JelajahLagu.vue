<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Search } from 'lucide-vue-next'
import { api } from '../api/klien.js'
import { useMuat } from '../lib/muat.js'
import {
  fmtAngka,
  fmtPersen,
  STATUS_HAK,
  STATUS_LISENSI,
  JENIS_HAK,
  PERAN,
  JENIS_REKAMAN,
  KATEGORI_LAGU,
  kapital,
} from '../lib/format.js'
import { gayaLabel } from '../lib/warna.js'
import KepalaHalaman from '../components/KepalaHalaman.vue'
import KeadaanMuat from '../components/KeadaanMuat.vue'
import Lencana from '../components/Lencana.vue'
import StripStat from '../components/StripStat.vue'
import GrafView from '../components/GrafView.vue'
import TabelHasil from '../components/TabelHasil.vue'
import BlokCypher from '../components/BlokCypher.vue'
import JejakLangkah from '../components/JejakLangkah.vue'

const route = useRoute()
const router = useRouter()

// ---- daftar lagu (dimuat sekali, disaring di browser)
const daftar = useMuat(() => api.get('/lagu', { limit: 500 }))
const saring = ref('')
const kategori = ref('semua')
const laguTampil = computed(() => {
  const q = saring.value.trim().toLowerCase()
  return (daftar.data.value ?? []).filter(
    (l) => (kategori.value === 'semua' || l.kategori === kategori.value) && (!q || l.judul.toLowerCase().includes(q)),
  )
})
onMounted(() => daftar.jalankan())

// ---- detail lagu terpilih
const id = computed(() => route.params.id || null)
const detail = useMuat(async (laguId) => {
  const [lagu, turunan, hak] = await Promise.all([
    api.get(`/lagu/${encodeURIComponent(laguId)}`),
    api.get(`/lagu/${encodeURIComponent(laguId)}/turunan`),
    api.get(`/lagu/${encodeURIComponent(laguId)}/pemegang-hak`),
  ])
  return { lagu, turunan, hak }
})
watch(id, (v) => v && detail.jalankan(v), { immediate: true })

const pilih = (l) => router.push({ name: 'lagu', params: { id: l.lagu_id } })

const lagu = computed(() => detail.data.value?.lagu)
const turunan = computed(() => detail.data.value?.turunan)
const hak = computed(() => detail.data.value?.hak)

const statStrip = computed(() => {
  const r = turunan.value?.ringkasan
  if (!r) return []
  return [
    { label: 'Rekaman', nilai: fmtAngka(r.jumlah_rekaman) },
    { label: 'Asli', nilai: fmtAngka(r.asli) },
    { label: 'Cover', nilai: fmtAngka(r.cover) },
    { label: 'Sampling', nilai: fmtAngka(r.sampling) },
    { label: 'Generasi terdalam', nilai: fmtAngka(r.generasi_terdalam), sub: 'cover dari cover' },
    {
      label: 'Tanpa lisensi aktif',
      nilai: fmtAngka(r.tanpa_lisensi_aktif),
      nada: r.tanpa_lisensi_aktif > 0 ? 'kritis' : undefined,
      sub: lagu.value?.status_hak === 'ekspresi_budaya_tradisional' ? 'tidak berlaku (EBT)' : 'cover & sampling',
    },
  ]
})

// rantai terdalam: rekaman generasi tertinggi → asal → … → lagu
const rantai = computed(() => {
  const t = turunan.value
  if (!t?.rekaman?.length || !lagu.value) return []
  const peta = new Map(t.rekaman.map((r) => [r.rekaman_id, r]))
  let kini = [...t.rekaman].sort((a, b) => b.generasi - a.generasi)[0]
  if (!kini || kini.generasi < 2) return []
  const simpul = (r) => ({ id: r.rekaman_id, label: 'Rekaman', nama: r.pelaku?.[0] ? `${r.judul} · ${r.pelaku[0]}` : r.judul })
  const langkah = []
  let jaga = 0
  while (kini && jaga++ < 10) {
    const asal = kini.asal_id ? peta.get(kini.asal_id) : null
    if (asal) {
      langkah.push({ dari: simpul(kini), tipe: kini.jenis === 'sampling' ? 'SAMPLING_DARI' : 'COVER_DARI', arah: 'maju', ke: simpul(asal) })
    } else {
      langkah.push({ dari: simpul(kini), tipe: 'MEREKAM', arah: 'maju', ke: { id: lagu.value.lagu_id, label: 'Lagu', nama: lagu.value.judul } })
    }
    kini = asal
  }
  return langkah
})

const kolomRekaman = [
  { kunci: 'generasi', judul: 'Gen', lebar: '56px' },
  { kunci: 'judul', judul: 'Rekaman' },
  { kunci: 'jenis', judul: 'Jenis', lebar: '96px' },
  { kunci: 'label', judul: 'Label', lebar: '140px' },
  { kunci: 'status_lisensi', judul: 'Lisensi', lebar: '150px' },
  { kunci: 'putar_bulan_ini', judul: 'Putar Nov', kanan: true, lebar: '90px' },
  { kunci: 'putar_total', judul: 'Total putar', kanan: true, lebar: '96px' },
]

const kolomHak = [
  { kunci: 'nama', judul: 'Pemegang hak' },
  { kunci: 'peran', judul: 'Peran', lebar: '110px' },
  { kunci: 'jenis_hak', judul: 'Jenis hak', lebar: '110px' },
  { kunci: 'keterangan', judul: 'Dasar' },
  { kunci: 'lmk', judul: 'LMK penyalur' },
]
const barisHak = computed(() => (hak.value?.pemegang ?? []).map((p, i) => ({ ...p, _k: `${p.pihak_id}-${p.peran}-${i}` })))

const LABEL_TIPE = { Musisi: 'Musisi', Label: 'Label', Penerbit: 'Penerbit', Negara: 'LMK' }
</script>

<template>
  <div>
    <KepalaHalaman
      judul="Jelajah Lagu"
      deskripsi="Pilih lagu untuk melihat pohon turunannya (asli → cover → cover dari cover → sampling), status lisensi tiap versi, dan siapa saja pemegang haknya."
    />

    <div class="px-6 lg:px-8 pb-10 grid lg:grid-cols-[300px_minmax(0,1fr)] gap-6 items-start">
      <!-- Daftar lagu -->
      <aside class="panel overflow-hidden lg:sticky lg:top-4 flex flex-col max-h-[560px] lg:max-h-[calc(100vh-120px)]">
        <div class="p-3 border-b border-garis space-y-2.5">
          <div class="relative">
            <Search class="absolute left-2.5 top-1/2 -translate-y-1/2 size-3.5 text-tinta-3 pointer-events-none" />
            <input v-model="saring" class="input pl-8" placeholder="Cari judul lagu…" aria-label="Cari judul lagu" />
          </div>
          <div class="segmen w-full [&>button]:flex-1">
            <button :aria-pressed="kategori === 'semua'" @click="kategori = 'semua'">Semua</button>
            <button
              v-for="(nama, k) in KATEGORI_LAGU"
              :key="k"
              :aria-pressed="kategori === k"
              @click="kategori = k"
            >
              {{ nama }}
            </button>
          </div>
        </div>
        <div class="overflow-auto flex-1">
          <KeadaanMuat
            :memuat="daftar.memuat.value && !daftar.data.value"
            :galat="daftar.galat.value"
            :kosong="!laguTampil.length"
            pesan-kosong="Tidak ada lagu yang cocok."
            :baris="8"
            class="px-4"
            @ulang="daftar.jalankan()"
          >
            <ul>
              <li v-for="l in laguTampil" :key="l.lagu_id">
                <button
                  class="w-full text-left px-4 py-2 flex items-center gap-3 border-l-2 transition-colors"
                  :class="id === l.lagu_id ? 'bg-sorot border-tinta' : 'border-transparent hover:bg-sorot/60'"
                  @click="pilih(l)"
                >
                  <span class="min-w-0 flex-1">
                    <span class="block truncate text-[13.5px] font-medium">{{ l.judul }}</span>
                    <span class="block truncate text-[11.5px] text-tinta-3">
                      {{ [l.genre, l.tahun].filter(Boolean).join(' · ') }}
                      <template v-if="l.status_hak === 'ekspresi_budaya_tradisional'"> · EBT</template>
                    </span>
                  </span>
                  <span class="font-mono text-[11px] text-tinta-3 tabular-nums whitespace-nowrap">{{ l.jumlah_cover }} cover</span>
                </button>
              </li>
            </ul>
          </KeadaanMuat>
        </div>
        <div class="px-4 py-2 border-t border-garis text-[11px] text-tinta-3">
          {{ laguTampil.length }} dari {{ daftar.data.value?.length ?? 0 }} lagu
        </div>
      </aside>

      <!-- Detail -->
      <section class="min-w-0">
        <div v-if="!id" class="panel px-6 py-14 text-center">
          <div class="mx-auto max-w-md">
            <h2 class="text-[16px] font-semibold">Pilih lagu di sebelah kiri</h2>
            <p class="mt-1.5 text-[13.5px] text-tinta-2">
              Coba <strong>Bengawan Solo</strong>: punya rantai cover tiga generasi. Lagu daerah berlabel
              <span class="font-mono text-[12px]">EBT</span> (ekspresi budaya tradisional) hak ciptanya dipegang negara.
            </p>
          </div>
        </div>

        <KeadaanMuat
          v-else
          :memuat="detail.memuat.value"
          :galat="detail.galat.value"
          :baris="6"
          @ulang="detail.jalankan(id)"
        >
          <div v-if="lagu" class="space-y-8">
            <!-- Identitas lagu -->
            <div>
              <div class="flex flex-wrap items-center gap-2">
                <span class="label-bagian">{{ KATEGORI_LAGU[lagu.kategori] ?? lagu.kategori }}</span>
                <Lencana v-bind="STATUS_HAK[lagu.status_hak]" />
              </div>
              <h2 class="mt-1.5 text-[28px] leading-tight font-bold tracking-[-0.025em]">{{ lagu.judul }}</h2>
              <p class="mt-1 text-[13px] text-tinta-2">
                {{ [kapital(lagu.genre), lagu.tahun, lagu.bahasa?.toUpperCase()].filter(Boolean).join(' · ') }}
                <span class="text-tinta-3"> · sumber {{ lagu.sumber }}</span>
              </p>

              <dl class="mt-5 grid sm:grid-cols-3 gap-x-8 gap-y-4 text-[13px]">
                <div>
                  <dt class="label-bagian mb-1">Pencipta</dt>
                  <dd v-if="lagu.pencipta?.length" class="space-y-0.5">
                    <div v-for="p in lagu.pencipta" :key="p.musisi_id">
                      <span class="font-medium">{{ p.nama }}</span>
                      <span class="text-tinta-3"> · {{ p.peran }} · {{ fmtPersen(p.porsi) }}</span>
                    </div>
                  </dd>
                  <dd v-else class="text-tinta-2">
                    {{ lagu.status_hak === 'ekspresi_budaya_tradisional' ? 'Tidak ada (dipegang negara, UU 28/2014 Ps. 38)' : '—' }}
                  </dd>
                </div>
                <div>
                  <dt class="label-bagian mb-1">Penerbit</dt>
                  <dd class="text-tinta-2">
                    {{ lagu.penerbit?.length ? lagu.penerbit.map((p) => p.nama).join(', ') : '—' }}
                  </dd>
                </div>
                <div>
                  <dt class="label-bagian mb-1">Daerah asal</dt>
                  <dd class="text-tinta-2">{{ lagu.daerah?.nama ?? '—' }}</dd>
                </div>
              </dl>
            </div>

            <StripStat :item="statStrip" />

            <!-- Pohon turunan -->
            <div>
              <div class="flex items-baseline justify-between gap-4 mb-2.5">
                <h3 class="text-[15px] font-semibold">Pohon turunan</h3>
                <span class="text-[12px] text-tinta-3">Arah panah = arah relasi di Neo4j (cover → sumbernya)</span>
              </div>
              <GrafView :elements="turunan?.elements" tata="pohon" tinggi="460px" />
              <div v-if="rantai.length" class="mt-4">
                <div class="label-bagian mb-2">Rantai terdalam · {{ rantai.length }} lompatan</div>
                <JejakLangkah :langkah="rantai" />
              </div>
            </div>

            <!-- Tabel rekaman -->
            <div>
              <h3 class="text-[15px] font-semibold mb-2.5">Rekaman & status lisensi</h3>
              <div class="panel overflow-hidden">
                <TabelHasil :kolom="kolomRekaman" :baris="turunan?.rekaman ?? []" kunci-baris="rekaman_id">
                  <template #sel-generasi="{ nilai }">
                    <span class="font-mono text-[12px] text-tinta-2">G{{ nilai }}</span>
                  </template>
                  <template #sel-judul="{ baris }">
                    <div class="font-medium leading-snug">{{ baris.judul }}</div>
                    <div class="text-[11.5px] text-tinta-3 leading-snug" :title="baris.asal_judul ? 'Dari: ' + baris.asal_judul : undefined">
                      {{ baris.pelaku?.join(', ') || 'pelaku tidak tercatat' }}
                      <template v-if="baris.jenis === 'sampling'"> · lagu “{{ baris.lagu_judul }}”</template>
                    </div>
                  </template>
                  <template #sel-jenis="{ nilai }">
                    <span class="inline-flex items-center gap-1.5 text-[12.5px]">
                      <span
                        class="size-2.5 rounded-full"
                        :class="{
                          'border-2 border-tinta': nilai === 'asli',
                          'border-[1.5px] border-dashed border-tinta': nilai === 'sampling',
                        }"
                        :style="{ background: gayaLabel('Rekaman').warna }"
                      />
                      {{ JENIS_REKAMAN[nilai] ?? nilai }}
                    </span>
                  </template>
                  <template #sel-label="{ nilai }">
                    <span class="text-[12.5px] text-tinta-2">{{ nilai?.length ? nilai.join(', ') : '—' }}</span>
                  </template>
                  <template #sel-status_lisensi="{ baris }">
                    <div class="flex flex-col items-start gap-0.5 py-1">
                      <Lencana v-bind="STATUS_LISENSI[baris.status_lisensi] ?? { teks: baris.status_lisensi }" />
                      <span v-if="baris.no_lisensi" class="font-mono text-[10.5px] text-tinta-3">{{ baris.no_lisensi }}</span>
                    </div>
                  </template>
                </TabelHasil>
              </div>
            </div>

            <!-- Pemegang hak -->
            <div>
              <div class="flex items-baseline justify-between gap-4 mb-2.5">
                <h3 class="text-[15px] font-semibold">Pemegang hak</h3>
                <span class="text-[12px] text-tinta-3">Hak cipta → pencipta/penerbit · hak terkait → pelaku & label</span>
              </div>
              <div class="panel overflow-hidden">
                <TabelHasil :kolom="kolomHak" :baris="barisHak" kunci-baris="_k" tinggi-maks="440px">
                  <template #sel-nama="{ baris }">
                    <span class="inline-flex items-center gap-2">
                      <span class="size-2 rounded-full shrink-0" :style="{ background: gayaLabel(LABEL_TIPE[baris.tipe]).warna }" />
                      <span class="font-medium">{{ baris.nama }}</span>
                    </span>
                  </template>
                  <template #sel-peran="{ nilai }">{{ PERAN[nilai] ?? nilai }}</template>
                  <template #sel-jenis_hak="{ nilai }">
                    <span class="text-[12.5px]" :class="nilai === 'hak_cipta' ? 'text-tinta' : 'text-tinta-2'">{{ JENIS_HAK[nilai] }}</span>
                  </template>
                  <template #sel-keterangan="{ nilai }">
                    <span class="text-[12.5px] text-tinta-2">{{ nilai }}</span>
                  </template>
                  <template #sel-lmk="{ nilai }">
                    <span v-if="nilai" class="text-[12.5px]">{{ nilai.nama }}</span>
                    <Lencana v-else nada="peringatan" teks="Ditahan di LMKN" />
                  </template>
                </TabelHasil>
              </div>
            </div>

            <BlokCypher :cypher="[turunan?.cypher, hak?.cypher].filter(Boolean)" />
          </div>
        </KeadaanMuat>
      </section>
    </div>
  </div>
</template>
