<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { ArrowUp, Eraser, CornerDownLeft } from 'lucide-vue-next'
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
    e.hasil = await api.post('/tanya', { pertanyaan, model: e.model, riwayat: konteks })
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

function bersihkan() {
  riwayat.value = []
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
  if (h.elements?.nodes?.length) t.push({ kunci: 'graf', judul: 'Graf', n: h.elements.nodes.length })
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
      <button v-if="riwayat.length" class="tombol t-hantu" @click="bersihkan">
        <Eraser class="size-3.5" /> Bersihkan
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
          <article v-for="(e, i) in riwayat" :key="e.id" class="py-6 border-b border-garis last:border-b-0 scroll-mt-4">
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

                <div v-if="e.tab === 'jawaban'" class="prosa" v-html="md(e.hasil.jawaban)" />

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

                <GrafView
                  v-else-if="e.tab === 'graf'"
                  :elements="e.hasil.elements"
                  :tata="e.hasil.elements.nodes.some((n) => n.tanda === 'akar') ? 'pohon' : 'cose'"
                  tinggi="420px"
                />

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
      <form class="max-w-[920px]" @submit.prevent="kirim()">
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
