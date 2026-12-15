<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { ArrowUp, RotateCcw, CornerDownLeft, ListChecks, ChevronDown, X, Network } from 'lucide-vue-next'
import { api } from '../api/klien.js'
import { kesehatan } from '../lib/muat.js'
import { fmtUsd, fmtToken } from '../lib/format.js'
import { PERTANYAAN_UJI, CONTOH_LAIN } from '../lib/pertanyaan.js'
import KepalaHalaman from '../components/KepalaHalaman.vue'
import BlokCypher from '../components/BlokCypher.vue'
import TabelHasil from '../components/TabelHasil.vue'
import GrafView from '../components/GrafView.vue'
import KeadaanMuat from '../components/KeadaanMuat.vue'

const KUNCI_SIMPAN = 'jejakroyalti:riwayat-tanya'
const riwayat = ref(JSON.parse(sessionStorage.getItem(KUNCI_SIMPAN) || '[]').filter((e) => e.status !== 'memuat'))
watch(riwayat, (v) => sessionStorage.setItem(KUNCI_SIMPAN, JSON.stringify(v)), { deep: true })

const masukan = ref('')
const kotak = ref(null)
const daftarEl = ref(null)

const modelUtama = computed(() => kesehatan.data?.llm?.model_utama ?? 'anthropic/claude-haiku-5.5')
const modelPembanding = computed(() => kesehatan.data?.llm?.model_pembanding ?? 'openai/gpt-6-luna')
const pilihanModel = ref('utama')
const modelDipakai = computed(() => (pilihanModel.value === 'utama' ? modelUtama.value : modelPembanding.value))
const pendek = (m) => (m || '').split('/').pop()

const sedangMemuat = computed(() => riwayat.value.some((e) => e.status === 'memuat'))
const biayaSesi = computed(() => riwayat.value.reduce((a, e) => a + (e.hasil?.biaya?.usd ?? 0), 0))

const KET_BUKTI = {
  query: 'Node dan relasi diambil langsung dari hasil query yang dijalankan agen.',
  royalti: 'Jalur perhitungan royalti: tempat usaha → rekaman yang paling sering diputar → lagu → pencipta, pelaku, label → LMK (maks. 5 rekaman teratas).',
  otomatis:
    'Dicocokkan otomatis dari ID dan nama di hasil query, karena query tidak mengembalikan node. Nama yang sama bisa merujuk ke node berbeda.',
}

// Tandai node yang namanya disebut di teks jawaban (dipakai untuk sorotan di graf)
function tandaiDisebut(hasil) {
  const teks = (hasil?.jawaban || '').toLowerCase()
  for (const n of hasil?.elements?.nodes ?? []) {
    const nama = (n.nama || '').toLowerCase()
    n.disebut = nama.length >= 3 && teks.includes(nama)
  }
}

const document = window.document // dipakai di template untuk lompat ke graf bukti
const md = (teks) => DOMPurify.sanitize(marked.parse(teks || '', { breaks: false }))

async function kirim(teks) {
  const pertanyaan = (teks ?? masukan.value).trim()
  if (!pertanyaan || sedangMemuat.value) return
  masukan.value = ''
  aturTinggi()
  const entri = {
    id: Date.now(),
    pertanyaan,
    model: modelDipakai.value,
    status: 'memuat',
    hasil: null,
    galat: null,
    tab: 'jawaban',
  }
  // 3 tanya-jawab terakhir ikut dikirim supaya pertanyaan lanjutan ("jelaskan langkahnya") bisa dijawab
  const konteks = riwayat.value
    .filter((x) => x.status === 'selesai' && x.hasil)
    .slice(-3)
    .map((x) => ({
      pertanyaan: x.pertanyaan,
      jawaban: (x.hasil.jawaban || '').slice(0, 6000),
      cypher: (x.hasil.cypher || []).slice(0, 4).map((c) => c.slice(0, 1500)),
      langkah: (x.hasil.langkah || [])
        .slice(0, 8)
        .map((l) => `${l.alat} ${JSON.stringify(l.argumen).slice(0, 120)} → ${l.error ? 'error: ' + l.error : l.ringkasan}`),
    }))
  riwayat.value.push(entri)
  const e = riwayat.value[riwayat.value.length - 1]
  await nextTick()
  daftarEl.value?.lastElementChild?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  try {
    const hasil = await api.post('/tanya', { pertanyaan, model: e.model, riwayat: konteks })
    tandaiDisebut(hasil)
    e.hasil = hasil
    e.status = 'selesai'
  } catch (err) {
    e.galat = err.message
    e.status = 'galat'
  }
}

function ulangi(e) {
  riwayat.value = riwayat.value.filter((x) => x !== e)
  kirim(e.pertanyaan)
}

// ---- Panel "Pertanyaan": preview pertanyaan yang sudah diajukan + pertanyaan contoh
const panelBuka = ref(false)
const tungguKonfirmasi = ref(null)   // teks pertanyaan yang menunggu klik kedua
let pewaktuKonfirmasi = null

const SEMUA_CONTOH = [
  ...PERTANYAAN_UJI.map((q) => ({ kode: q.kode, teks: q.teks })),
  ...CONTOH_LAIN.map((teks, i) => ({ kode: String(i + 1), teks })),
]
const ringkas = (t, n = 70) => (t.length > n ? t.slice(0, n).trimEnd() + '…' : t)

function lompatKe(e) {
  panelBuka.value = false
  document.getElementById('tanya-' + e.id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

// Reset dari awal lalu tanya pertanyaan ini. Memakai kredit LLM, jadi kalau sudah ada percakapan perlu klik dua kali.
function mulaiDari(teks) {
  if (sedangMemuat.value) return
  if (riwayat.value.length && tungguKonfirmasi.value !== teks) {
    tungguKonfirmasi.value = teks
    clearTimeout(pewaktuKonfirmasi)
    pewaktuKonfirmasi = setTimeout(() => (tungguKonfirmasi.value = null), 3500)
    return
  }
  tungguKonfirmasi.value = null
  riwayat.value = []
  panelBuka.value = false
  kirim(teks)
}

// Ulangi dari sebuah pertanyaan: buang pertanyaan itu dan semua sesudahnya, lalu taruh teksnya di kotak tanya
// (tidak langsung dikirim, jadi tidak memakai kredit sebelum Anda menekan kirim).
function ulangiDari(e) {
  const i = riwayat.value.indexOf(e)
  if (i < 0) return
  riwayat.value = riwayat.value.slice(0, i)
  masukan.value = e.pertanyaan
  panelBuka.value = false
  aturTinggi()
  nextTick(() => kotak.value?.focus())
}

function resetPertanyaan() {
  riwayat.value = []
  masukan.value = ''
  tungguKonfirmasi.value = null
  panelBuka.value = false
  aturTinggi()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function tombol(ev) {
  if (ev.key === 'Enter' && !ev.shiftKey && !ev.isComposing) {
    ev.preventDefault()
    kirim()
  }
}

function aturTinggi() {
  nextTick(() => {
    const el = kotak.value
    if (!el) return
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 180) + 'px'
  })
}

function tabTersedia(e) {
  const h = e.hasil
  if (!h) return []
  const t = [{ kunci: 'jawaban', judul: 'Jawaban' }]
  if (h.langkah?.length) t.push({ kunci: 'langkah', judul: 'Langkah agen', n: h.langkah.length })
  if (h.cypher?.length) t.push({ kunci: 'cypher', judul: 'Cypher', n: h.cypher.length })
  if (h.tabel?.baris?.length) t.push({ kunci: 'tabel', judul: 'Tabel', n: h.tabel.baris.length })
  return t
}

function tabelDari(t) {
  return {
    kolom: t.kolom.map((k, i) => ({
      kunci: 'k' + i,
      judul: k,
      kanan: t.baris.every((b) => b[i] == null || typeof b[i] === 'number'),
    })),
    baris: t.baris.map((b, j) => ({ _i: j, ...Object.fromEntries(b.map((v, i) => ['k' + i, v])) })),
  }
}

const ringkasArg = (a) => {
  const s = JSON.stringify(a ?? {})
  return s.length > 140 ? s.slice(0, 140) + '…' : s
}
</script>

<template>
  <div class="flex flex-col min-h-[calc(100vh-57px)]">
    <KepalaHalaman
      judul="Tanya Royalti"
      deskripsi="Tulis pertanyaan bisnis dalam bahasa Indonesia. Agen LLM mencari entitas, menyusun Cypher baca-saja, lalu menjawab hanya dari hasil query."
    >
      <div class="segmen" role="group" aria-label="Pilih model">
        <button :aria-pressed="pilihanModel === 'utama'" :title="modelUtama" @click="pilihanModel = 'utama'">
          {{ pendek(modelUtama) }}
        </button>
        <button :aria-pressed="pilihanModel === 'pembanding'" :title="modelPembanding" @click="pilihanModel = 'pembanding'">
          {{ pendek(modelPembanding) }}
        </button>
      </div>
      <div class="h-9 px-3 rounded-md border border-garis bg-panel flex items-center gap-2 text-[12px]">
        <span class="text-tinta-3">Biaya sesi</span>
        <span class="font-mono font-semibold">{{ fmtUsd(biayaSesi) }}</span>
      </div>
      <button v-if="riwayat.length" class="tombol t-kedua" title="Hapus semua pertanyaan dan mulai dari awal" @click="resetPertanyaan">
        <RotateCcw class="size-3.5" /> Reset pertanyaan
      </button>
    </KepalaHalaman>

    <div class="flex-1 px-6 lg:px-8">
      <div class="max-w-[920px]">
        <!-- Keadaan awal -->
        <section v-if="!riwayat.length" class="pt-2 pb-10">
          <div class="label-bagian mb-3">Tiga pertanyaan uji</div>
          <ol class="panel divide-y divide-garis overflow-hidden">
            <li v-for="q in PERTANYAAN_UJI" :key="q.kode">
              <button
                class="w-full text-left grid grid-cols-[44px_minmax(0,1fr)] gap-x-2 px-4 py-4 hover:bg-sorot/60 transition-colors group"
                @click="kirim(q.teks)"
              >
                <span class="font-mono text-[12px] font-semibold text-tinta-3 group-hover:text-tinta pt-0.5">{{ q.kode }}</span>
                <span>
                  <span class="block text-[14px] leading-relaxed">{{ q.teks }}</span>
                  <span class="mt-2 flex flex-wrap gap-1.5">
                    <span
                      v-for="o in q.operasi"
                      :key="o"
                      class="font-mono text-[10.5px] text-tinta-2 border border-garis rounded px-1.5 py-0.5"
                      >{{ o }}</span
                    >
                  </span>
                </span>
              </button>
            </li>
          </ol>

          <div class="label-bagian mt-8 mb-3">Contoh lain</div>
          <div class="flex flex-wrap gap-2">
            <button
              v-for="c in CONTOH_LAIN"
              :key="c"
              class="h-8 px-3 rounded-full border border-garis-kuat bg-panel text-[12.5px] text-tinta-2 hover:text-tinta hover:border-tinta transition-colors"
              @click="kirim(c)"
            >
              {{ c }}
            </button>
          </div>
        </section>

        <!-- Transkrip -->
        <div ref="daftarEl">
          <article v-for="(e, i) in riwayat" :id="'tanya-' + e.id" :key="e.id" class="py-6 border-b border-garis last:border-b-0 scroll-mt-4">
            <div class="grid grid-cols-[36px_minmax(0,1fr)] gap-x-2">
              <span class="font-mono text-[11px] text-tinta-3 pt-1">#{{ i + 1 }}</span>
              <h2 class="text-[16px] font-semibold leading-snug tracking-[-0.01em]">{{ e.pertanyaan }}</h2>
            </div>

            <div class="mt-3 ml-[44px]">
              <!-- memuat -->
              <div v-if="e.status === 'memuat'" class="space-y-3" aria-live="polite">
                <div class="flex items-center gap-2 text-[12.5px] text-tinta-2">
                  <span class="relative flex size-2">
                    <span class="absolute inset-0 rounded-full bg-tinta/40 animate-ping" />
                    <span class="relative size-2 rounded-full bg-tinta" />
                  </span>
                  Agen sedang mencari entitas dan menjalankan query…
                  <span class="font-mono text-[11px] text-tinta-3">{{ pendek(e.model) }}</span>
                </div>
                <div class="kerangka h-3.5 w-[86%]" />
                <div class="kerangka h-3.5 w-[72%]" />
                <div class="kerangka h-3.5 w-[54%]" />
              </div>

              <!-- galat -->
              <div v-else-if="e.status === 'galat'">
                <KeadaanMuat :galat="e.galat" @ulang="ulangi(e)" />
              </div>

              <!-- hasil -->
              <template v-else-if="e.hasil">
                <nav v-if="tabTersedia(e).length > 1" class="flex gap-5 border-b border-garis mb-4 overflow-x-auto" role="tablist">
                  <button
                    v-for="t in tabTersedia(e)"
                    :key="t.kunci"
                    role="tab"
                    :aria-selected="e.tab === t.kunci"
                    class="-mb-px h-9 border-b-2 text-[12.5px] font-semibold whitespace-nowrap transition-colors"
                    :class="e.tab === t.kunci ? 'border-tinta text-tinta' : 'border-transparent text-tinta-3 hover:text-tinta-2'"
                    @click="e.tab = t.kunci"
                  >
                    {{ t.judul }}
                    <span v-if="t.n" class="ml-1 font-mono text-[10.5px] font-normal text-tinta-3">{{ t.n }}</span>
                  </button>
                </nav>

                <template v-if="e.tab === 'jawaban'">
                  <button
                    v-if="e.hasil.elements?.nodes?.length"
                    type="button"
                    class="mb-1 inline-flex items-center gap-1.5 h-7 px-2.5 rounded-full border border-info/40 bg-info-latar text-info-teks text-[12px] font-semibold hover:border-info transition-colors"
                    @click="document.getElementById('bukti-' + e.id)?.scrollIntoView({ behavior: 'smooth', block: 'center' })"
                  >
                    <Network class="size-3.5" /> Lihat graf bukti · {{ e.hasil.elements.nodes.length }} node
                  </button>
                  <div class="prosa" v-html="md(e.hasil.jawaban)" />

                  <!-- Graf bukti: node & relasi di Neo4j yang mendasari jawaban -->
                  <section v-if="e.hasil.elements?.nodes?.length" :id="'bukti-' + e.id" class="mt-5 scroll-mt-4" aria-label="Graf bukti">
                    <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 mb-2">
                      <h3 class="text-[13.5px] font-semibold">Bukti di graf Neo4j</h3>
                      <span class="font-mono text-[11px] text-tinta-3">
                        {{ e.hasil.elements.nodes.length }} node · {{ e.hasil.elements.edges.length }} relasi
                      </span>
                    </div>
                    <GrafView
                      :elements="e.hasil.elements"
                      :tata="e.hasil.elements.nodes.some((n) => n.tanda === 'akar') ? 'pohon' : 'cose'"
                      :tinggi="e.hasil.elements.nodes.length > 20 ? '520px' : '400px'"
                    />
                    <p class="mt-1.5 text-[11.5px] text-tinta-3 leading-relaxed">
                      {{ KET_BUKTI[e.hasil.bukti?.sumber] ?? KET_BUKTI.query }}
                      Node bergaris biru muda = disebut di jawaban. Klik node untuk melihat detail.
                    </p>
                  </section>
                  <p v-else-if="e.hasil.langkah?.length" class="mt-4 text-[12px] text-tinta-3">
                    Tidak ada node yang bisa ditampilkan untuk jawaban ini (hasilnya berupa angka atau teks saja).
                  </p>
                </template>

                <ol v-else-if="e.tab === 'langkah'" class="relative space-y-0">
                  <li
                    v-for="l in e.hasil.langkah"
                    :key="l.no"
                    class="grid grid-cols-[28px_minmax(0,1fr)] gap-x-2 pb-4 relative before:absolute before:left-[9px] before:top-6 before:bottom-0 before:w-px before:bg-garis last:before:hidden"
                  >
                    <span
                      class="size-[19px] rounded-full border text-[10.5px] font-mono grid place-items-center bg-panel"
                      :class="l.error ? 'border-kritis text-kritis-teks' : 'border-garis-kuat text-tinta-2'"
                      >{{ l.no }}</span
                    >
                    <div class="min-w-0">
                      <div class="flex flex-wrap items-baseline gap-x-2">
                        <code class="font-mono text-[12.5px] font-semibold">{{ l.alat }}</code>
                        <span class="text-[12.5px] text-tinta-2">{{ l.ringkasan }}</span>
                      </div>
                      <div class="mt-0.5 font-mono text-[11px] text-tinta-3 break-all">{{ ringkasArg(l.argumen) }}</div>
                      <div v-if="l.error" class="mt-1 text-[12px] text-kritis-teks">{{ l.error }}</div>
                    </div>
                  </li>
                </ol>

                <div v-else-if="e.tab === 'cypher'" class="space-y-2">
                  <BlokCypher :cypher="e.hasil.cypher" judul="Cypher yang dijalankan agen" terbuka />
                </div>

                <div v-else-if="e.tab === 'tabel'" class="panel overflow-hidden">
                  <TabelHasil v-bind="tabelDari(e.hasil.tabel)" kunci-baris="_i" tinggi-maks="420px" />
                  <div v-if="e.hasil.tabel.terpotong" class="px-4 py-2 border-t border-garis text-[12px] text-tinta-3">
                    Hasil dipotong pada 200 baris.
                  </div>
                </div>

                <div class="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[11px] text-tinta-3">
                  <span>{{ pendek(e.hasil.model) }}</span>
                  <span v-if="e.hasil.durasi_detik != null">{{ String(e.hasil.durasi_detik).replace('.', ',') }} dtk</span>
                  <span>{{ fmtToken(e.hasil.biaya?.token_masuk) }} masuk · {{ fmtToken(e.hasil.biaya?.token_keluar) }} keluar</span>
                  <span class="text-tinta-2 font-semibold">{{ fmtUsd(e.hasil.biaya?.usd) }}</span>
                </div>
              </template>
            </div>
          </article>
        </div>
      </div>
    </div>

    <!-- Kotak tanya -->
    <div class="sticky bottom-0 z-10 px-6 lg:px-8 pb-5 pt-3 bg-linear-to-t from-kertas via-kertas to-kertas/0">
      <form class="max-w-[920px] relative" @submit.prevent="kirim()">
        <!-- Panel preview pertanyaan -->
        <div class="flex items-center gap-2 mb-2 w-fit bg-kertas rounded-md">
          <button
            type="button"
            class="tombol t-kedua t-kecil"
            :aria-expanded="panelBuka"
            @click="panelBuka = !panelBuka"
          >
            <ListChecks class="size-3.5" /> Pertanyaan
            <span v-if="riwayat.length" class="font-mono text-[10.5px] text-tinta-3">{{ riwayat.length }} diajukan</span>
            <ChevronDown class="size-3.5 transition-transform duration-150" :class="panelBuka ? 'rotate-180' : ''" />
          </button>
          <button
            v-if="riwayat.length"
            type="button"
            class="tombol t-hantu t-kecil"
            @click="resetPertanyaan"
          >
            <RotateCcw class="size-3.5" /> Reset
          </button>
        </div>

        <div
          v-if="panelBuka"
          class="absolute bottom-full left-0 right-0 mb-2 max-h-[min(60vh,520px)] overflow-auto rounded-lg border border-garis-kuat bg-panel shadow-[0_16px_40px_-16px_rgba(var(--bayangan),0.35)]"
        >
          <div class="flex items-center justify-between px-4 h-10 border-b border-garis sticky top-0 bg-panel z-[1]">
            <span class="label-bagian">Preview pertanyaan</span>
            <button type="button" class="grid place-items-center size-7 rounded hover:bg-sorot text-tinta-3" aria-label="Tutup" @click="panelBuka = false">
              <X class="size-4" />
            </button>
          </div>

          <div v-if="riwayat.length" class="py-2 border-b border-garis">
            <div class="px-4 py-1 text-[11.5px] text-tinta-3">Sudah ditanyakan · klik untuk lompat ke jawabannya</div>
            <ul>
              <li v-for="(e, i) in riwayat" :key="e.id" class="group flex items-center gap-2 px-2">
                <button type="button" class="flex-1 min-w-0 text-left flex items-baseline gap-2 px-2 py-1.5 rounded hover:bg-sorot" @click="lompatKe(e)">
                  <span class="font-mono text-[11px] text-tinta-3 w-6 shrink-0">#{{ i + 1 }}</span>
                  <span class="truncate text-[13px]" :title="e.pertanyaan">{{ ringkas(e.pertanyaan, 90) }}</span>
                  <span v-if="e.status === 'memuat'" class="text-[11px] text-tinta-3 shrink-0">memuat…</span>
                  <span v-else-if="e.status === 'galat'" class="text-[11px] text-kritis-teks shrink-0">galat</span>
                </button>
                <button
                  type="button"
                  class="tombol t-hantu t-kecil shrink-0 opacity-0 group-hover:opacity-100 focus:opacity-100"
                  title="Buang pertanyaan ini dan semua sesudahnya, lalu isi kotak tanya dengan teks ini"
                  @click="ulangiDari(e)"
                >
                  <RotateCcw class="size-3" /> Ulangi dari sini
                </button>
              </li>
            </ul>
          </div>

          <div class="py-2">
            <div class="px-4 py-1 text-[11.5px] text-tinta-3">
              Pertanyaan contoh ·
              {{ riwayat.length ? 'klik dua kali untuk reset dari awal lalu menanyakannya' : 'klik untuk menanyakan' }}
            </div>
            <ul>
              <li v-for="c in SEMUA_CONTOH" :key="c.kode + c.teks" class="px-2">
                <button
                  type="button"
                  class="w-full text-left flex items-baseline gap-2 px-2 py-1.5 rounded transition-colors"
                  :class="tungguKonfirmasi === c.teks ? 'bg-kritis-latar text-kritis-teks' : 'hover:bg-sorot'"
                  :disabled="sedangMemuat"
                  @click="mulaiDari(c.teks)"
                >
                  <span class="font-mono text-[11px] w-6 shrink-0" :class="c.kode.startsWith('Q') ? 'font-semibold text-tinta-2' : 'text-tinta-3'">{{ c.kode.startsWith('Q') ? c.kode : '·' }}</span>
                  <span class="text-[13px] leading-snug" :title="c.teks">{{ ringkas(c.teks, 120) }}</span>
                  <span v-if="tungguKonfirmasi === c.teks" class="ml-auto text-[11.5px] font-semibold shrink-0">Klik lagi: reset & tanya</span>
                </button>
              </li>
            </ul>
          </div>
        </div>

        <div
          class="flex items-end gap-2 rounded-lg border border-garis-kuat bg-panel p-2 pl-3.5 shadow-[0_8px_30px_-16px_rgba(var(--bayangan),0.25)] focus-within:border-tinta transition-colors"
        >
          <textarea
            ref="kotak"
            v-model="masukan"
            rows="1"
            class="flex-1 resize-none bg-transparent py-1.5 text-[14px] leading-relaxed placeholder:text-tinta-3 focus:outline-none max-h-[180px]"
            placeholder="Contoh: Siapa pemegang hak lagu Sephia, dan lewat LMK mana royaltinya disalurkan?"
            aria-label="Pertanyaan"
            @keydown="tombol"
            @input="aturTinggi"
          />
          <button
            type="submit"
            class="tombol t-utama size-9 px-0 shrink-0"
            :disabled="!masukan.trim() || sedangMemuat"
            aria-label="Kirim pertanyaan"
          >
            <ArrowUp class="size-4" :stroke-width="2.4" />
          </button>
        </div>
        <div class="mt-1.5 flex items-center gap-1 text-[11px] text-tinta-3">
          <CornerDownLeft class="size-3" /> kirim · Shift + Enter baris baru · Cypher dari LLM hanya boleh membaca data
        </div>
      </form>
    </div>
  </div>
</template>
