<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { ArrowUp, RotateCcw, ListChecks, X, Network, Cpu, ShieldCheck, Music, Store, OctagonAlert } from 'lucide-vue-next'
import { api } from '../api/klien.js'
import { kesehatan } from '../lib/muat.js'
import { fmtUsd, fmtToken } from '../lib/format.js'
import { PERTANYAAN_UJI, CONTOH_LAIN } from '../lib/pertanyaan.js'
import BolaJejak from '../components/BolaJejak.vue'
import CatatanKaki from '../components/CatatanKaki.vue'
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
const gantiModel = () => (pilihanModel.value = pilihanModel.value === 'utama' ? 'pembanding' : 'utama')

const IKON_UJI = { Q1: Music, Q2: Store, Q3: OctagonAlert }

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

const adaGraf = (e) => !!e.hasil?.elements?.nodes?.length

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
  nextTick(() => kotak.value?.focus())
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
    el.style.height = Math.min(el.scrollHeight, 140) + 'px'
  })
}

// kotak tanya dipasang ulang saat pindah dari tengah ke bawah → ukur lagi tingginya
watch(kotak, (el) => el && aturTinggi())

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
  <div class="flex-1 min-h-0 flex flex-col">
    <!-- Isi yang bergulir: pembuka, atau jawaban + graf buktinya -->
    <div id="gulir" class="gulir" :class="riwayat.length ? 'flex-1 min-h-0 memudar' : 'flex-1 min-h-0'">
      <!-- Pembuka -->
      <div v-if="!riwayat.length" class="min-h-full flex flex-col items-center justify-center tepi-halaman lg:!pl-0 lg:!pr-[116px] pt-6 pb-2">
        <BolaJejak class="w-[clamp(104px,21cqh,196px)] h-auto" />
        <h1 class="mt-[clamp(16px,3.4cqh,32px)] text-center font-semibold tracking-[-0.025em] leading-[1.22] text-[clamp(27px,min(4.6vw,5.6cqh),42px)]">
          <span class="block text-tinta-3">Tanya Royalti</span>
          Lagu mana yang mau ditelusuri?
        </h1>
        <p class="mt-3 text-center text-[15px] text-tinta-2 max-w-[40ch] text-balance">
          Jawaban disusun dari graf Neo4j, lengkap dengan node yang membuktikannya.
        </p>
        <div id="tempat-kotak" class="w-full max-w-[760px] mt-[clamp(16px,3.4cqh,32px)]" />
        <div class="w-full max-w-[760px] mt-4 grid sm:grid-cols-3 gap-3.5">
          <button v-for="q in PERTANYAAN_UJI" :key="q.kode" class="panel !rounded-[20px] text-left px-5 py-4 hover:bg-sorot transition-colors cursor-pointer" :title="q.teks" @click="kirim(q.teks)">
            <span class="flex items-center gap-2.5 text-[14.5px] font-semibold">
              <component :is="IKON_UJI[q.kode]" class="size-[17px] shrink-0" :stroke-width="1.8" />{{ q.judul }}
            </span>
            <span class="mt-1.5 block text-[13px] leading-[1.45] text-tinta-2">{{ q.ringkas }}</span>
          </button>
        </div>
        <CatatanKaki class="mt-[clamp(14px,3cqh,32px)]" />
      </div>

      <!-- Transkrip -->
      <div v-else ref="daftarEl" class="tepi-halaman">
        <article
          v-for="(e, i) in riwayat"
          :id="'tanya-' + e.id"
          :key="e.id"
          class="pt-6 lg:pt-10 pb-8 border-b border-garis last:border-b-0 grid gap-x-12 gap-y-6 items-start"
          :class="[adaGraf(e) && 'xl:grid-cols-[minmax(0,1fr)_minmax(0,1.04fr)]', i === riwayat.length - 1 && 'min-h-[100cqh] content-start']"
        >
          <div class="min-w-0" :class="!adaGraf(e) && 'max-w-[860px]'">
            <p v-if="riwayat.length > 1" class="mb-1.5 text-[12.5px] text-tinta-3">Pertanyaan {{ i + 1 }} dari {{ riwayat.length }}</p>
            <h2 class="font-semibold tracking-[-0.015em] text-balance" :class="e.pertanyaan.length > 110 ? 'text-[19px] leading-[1.4]' : 'text-[22px] lg:text-[26px] leading-[1.3]'">
              {{ e.pertanyaan }}
            </h2>

            <div class="mt-4">
              <!-- memuat -->
              <div v-if="e.status === 'memuat'" class="space-y-3" aria-live="polite">
                <div class="flex items-center gap-2 text-[13.5px] text-tinta-2">
                  <span class="relative flex size-2">
                    <span class="absolute inset-0 rounded-full bg-aksen/50 animate-ping" />
                    <span class="relative size-2 rounded-full bg-aksen" />
                  </span>
                  Agen sedang mencari entitas dan menjalankan query…
                  <span class="text-tinta-3">{{ pendek(e.model) }}</span>
                </div>
                <div class="kerangka h-3.5 w-[86%]" />
                <div class="kerangka h-3.5 w-[72%]" />
                <div class="kerangka h-3.5 w-[54%]" />
              </div>

              <!-- galat -->
              <KeadaanMuat v-else-if="e.status === 'galat'" :galat="e.galat" @ulang="ulangi(e)" />

              <!-- hasil -->
              <template v-else-if="e.hasil">
                <nav v-if="tabTersedia(e).length > 1" class="deret-tab mb-5" role="tablist">
                  <button v-for="t in tabTersedia(e)" :key="t.kunci" role="tab" :aria-selected="e.tab === t.kunci" @click="e.tab = t.kunci">
                    {{ t.judul }}<template v-if="t.n"> ({{ t.n }})</template>
                  </button>
                </nav>

                <template v-if="e.tab === 'jawaban'">
                  <button
                    v-if="adaGraf(e)"
                    type="button"
                    class="pil xl:hidden mb-4"
                    @click="document.getElementById('bukti-' + e.id)?.scrollIntoView({ behavior: 'smooth', block: 'center' })"
                  >
                    <Network class="size-4" /> Lihat graf bukti, {{ e.hasil.elements.nodes.length }} node
                  </button>
                  <div class="prosa" v-html="md(e.hasil.jawaban)" />
                  <p v-if="!adaGraf(e) && e.hasil.langkah?.length" class="mt-4 text-[13px] text-tinta-3">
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
                      class="size-[19px] rounded-full border text-[10.5px] font-mono grid place-items-center bg-kertas"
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

                <p class="mt-5 text-[12.5px] text-tinta-3">
                  {{ pendek(e.hasil.model) }}<template v-if="e.hasil.durasi_detik != null">, {{ String(e.hasil.durasi_detik).replace('.', ',') }} detik</template>,
                  {{ fmtToken(e.hasil.biaya?.token_masuk) }} token masuk, {{ fmtToken(e.hasil.biaya?.token_keluar) }} token keluar,
                  <span class="text-tinta-2">{{ fmtUsd(e.hasil.biaya?.usd) }}</span>
                </p>
              </template>
            </div>
          </div>

          <!-- Graf bukti: node & relasi di Neo4j yang mendasari jawaban -->
          <section
            v-if="adaGraf(e)"
            :id="'bukti-' + e.id"
            class="kartu-graf rounded-[28px] overflow-hidden min-w-0 xl:sticky xl:top-10 flex flex-col h-[440px] xl:h-[max(340px,calc(100cqh-72px))] xl:max-h-[640px]"
            aria-label="Graf bukti"
          >
            <div class="flex items-baseline justify-between gap-4 px-6 pt-5">
              <h3 class="text-[15.5px] font-semibold">Bukti di graf Neo4j</h3>
              <span class="text-[13px] text-tinta-2 whitespace-nowrap">{{ e.hasil.elements.nodes.length }} node, {{ e.hasil.elements.edges.length }} relasi</span>
            </div>
            <div class="flex-1 min-h-0">
              <GrafView
                polos
                :elements="e.hasil.elements"
                :tata="e.hasil.elements.nodes.some((n) => n.tanda === 'akar') ? 'pohon' : 'cose'"
                tinggi="100%"
                kembali="Kembali ke jawaban"
              />
            </div>
            <p class="px-6 pb-5 pt-2 text-[12.5px] text-tinta-2 leading-relaxed">
              Klik lagu, rekaman, musisi, atau label untuk membuka halamannya.
              {{ KET_BUKTI[e.hasil.bukti?.sumber] ?? KET_BUKTI.query }}
            </p>
          </section>
        </article>
      </div>
    </div>

    <!-- Kotak tanya: di tengah saat pembuka, menetap di bawah saat sudah ada jawaban -->
    <Teleport :key="riwayat.length ? 'bawah' : 'tengah'" defer to="#tempat-kotak" :disabled="!!riwayat.length">
      <div class="relative w-full" :class="riwayat.length && 'px-4 sm:px-6 pb-4 lg:pb-5 pt-1 max-w-[808px] mx-auto'">
        <!-- Panel preview pertanyaan -->
        <div
          v-if="panelBuka"
          class="absolute left-0 right-0 z-30 overflow-auto rounded-[24px] border border-garis bg-panel shadow-[0_24px_60px_-20px_rgba(var(--bayangan),0.6)]"
          :class="riwayat.length ? 'bottom-full mx-4 sm:mx-6 mb-1 max-h-[min(56vh,520px)]' : 'bottom-full mb-2 max-h-[min(380px,46cqh)]'"
        >
          <div class="flex items-center justify-between px-5 h-12 border-b border-garis sticky top-0 bg-panel z-[1]">
            <span class="text-[14px] font-semibold">Preview pertanyaan</span>
            <button type="button" class="grid place-items-center size-7 rounded-md hover:bg-sorot text-tinta-3" aria-label="Tutup" @click="panelBuka = false">
              <X class="size-4" />
            </button>
          </div>

          <div v-if="riwayat.length" class="py-2 border-b border-garis">
            <div class="px-4 py-1 text-[11.5px] text-tinta-3">Sudah ditanyakan · klik untuk lompat ke jawabannya</div>
            <ul>
              <li v-for="(e, i) in riwayat" :key="e.id" class="group flex items-center gap-2 px-2">
                <button type="button" class="flex-1 min-w-0 text-left flex items-baseline gap-2 px-2 py-1.5 rounded-md hover:bg-sorot" @click="lompatKe(e)">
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
                  class="w-full text-left flex items-baseline gap-2 px-2 py-1.5 rounded-md transition-colors"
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

        <form class="kotak-tanya" :class="riwayat.length && 'padat'" @submit.prevent="kirim()">
          <div class="flex items-center gap-2 px-4 h-10 text-[13px]">
            <ShieldCheck class="size-4 shrink-0" :stroke-width="1.8" />
            <span class="truncate">Cypher dari LLM hanya boleh membaca data</span>
            <span class="ml-auto whitespace-nowrap tabular-nums">Biaya sesi {{ fmtUsd(biayaSesi) }}</span>
          </div>
          <div class="dalam">
            <button type="button" class="pil" :aria-expanded="panelBuka" @click="panelBuka = !panelBuka">
              <ListChecks class="size-4" /> Pertanyaan<span v-if="riwayat.length" class="text-tinta-2 tabular-nums">{{ riwayat.length }}</span>
            </button>
            <button type="button" class="pil max-sm:max-w-[116px]" :aria-label="`Model ${pendek(modelDipakai)}, klik untuk mengganti`" :title="`Model: ${modelDipakai}. Klik untuk memakai ${pendek(pilihanModel === 'utama' ? modelPembanding : modelUtama)}`" @click="gantiModel">
              <Cpu class="size-4 shrink-0" /> <span class="truncate" :class="riwayat.length && 'max-sm:hidden'">{{ pendek(modelDipakai) }}</span>
            </button>
            <button v-if="riwayat.length" type="button" class="pil" title="Hapus semua pertanyaan dan mulai dari awal" aria-label="Reset pertanyaan" @click="resetPertanyaan">
              <RotateCcw class="size-4" /> <span class="max-sm:hidden">Reset</span>
            </button>
            <textarea
              ref="kotak"
              v-model="masukan"
              rows="1"
              class="resize-none bg-transparent px-1 py-1.5 text-[15px] leading-normal placeholder:text-tinta-3 outline-none max-h-[140px]"
              :placeholder="riwayat.length ? 'Tanyakan lanjutannya, misalnya: jelaskan langkahnya' : 'Contoh: siapa pencipta lagu Sephia, dan lewat LMK mana royaltinya disalurkan?'"
              aria-label="Pertanyaan"
              @keydown="tombol"
              @input="aturTinggi"
            />
            <button type="submit" class="kirim bulat aktif shrink-0 disabled:opacity-45 disabled:pointer-events-none" :disabled="!masukan.trim() || sedangMemuat" aria-label="Kirim pertanyaan">
              <ArrowUp class="size-[18px]" :stroke-width="2.2" />
            </button>
          </div>
        </form>
        <CatatanKaki v-if="riwayat.length" ringkas class="mt-2.5 hidden sm:block" />
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
/* isi yang bergulir memudar halus sebelum menyentuh kotak tanya */
.memudar { mask-image: linear-gradient(to bottom, #000 calc(100% - 28px), transparent); }
</style>
