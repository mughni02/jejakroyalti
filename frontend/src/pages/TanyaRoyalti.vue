<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { ArrowUp, Braces, Cpu, ListOrdered, MessageCircle, Minimize2, RotateCcw, Table2, Waypoints } from 'lucide-vue-next'
import { MODE_CONTOH } from '../api/klien.js'
import { judulTanya } from '../lib/pertanyaan.js'
import {
  adaGraf, gantiModel, kosongkan, layar, modelDipakai, modelLain, pendek, potongDari, riwayat, sedangMemuat, tanyakan,
} from '../lib/percakapan.js'
import CatatanKaki from '../components/CatatanKaki.vue'
import GrafView from '../components/GrafView.vue'
import Kaca from '../components/Kaca.vue'
import KepalaJendela from '../components/KepalaJendela.vue'
import DaftarTanya from '../components/tanya/DaftarTanya.vue'
import Jawaban from '../components/tanya/Jawaban.vue'
import Wajah from '../components/tanya/Wajah.vue'

const utas = ref(null)
const kotak = ref(null)
const aktif = computed(() => riwayat.value.find((e) => e.id === layar.aktif) ?? riwayat.value.at(-1) ?? null)

const ket = computed(() => {
  const e = aktif.value
  if (!e) return MODE_CONTOH ? 'Mode contoh: data dari CSV, jawaban contoh tanpa LLM' : 'Jawaban disusun dari graf Neo4j'
  const nomor = riwayat.value.length > 1 ? `Pertanyaan ${riwayat.value.indexOf(e) + 1} dari ${riwayat.value.length}. ` : ''
  if (e.status === 'memuat') return nomor + 'Sedang menelusuri graf'
  if (e.status === 'galat') return nomor + 'Gagal dijawab'
  return nomor + (e.hasil?.durasi_detik != null ? `Selesai dalam ${String(e.hasil.durasi_detik).replace('.', ',')} detik` : 'Selesai')
})

// ---- Rel di sisi kiri jendela: ganti isi jawaban yang sedang dilihat
const REL = [
  { kunci: 'jawaban', judul: 'Jawaban', ikon: MessageCircle, ada: (h) => !!h },
  { kunci: 'langkah', judul: 'Langkah', ikon: ListOrdered, ada: (h) => h?.langkah?.length },
  { kunci: 'cypher', judul: 'Cypher', ikon: Braces, ada: (h) => h?.cypher?.length },
  { kunci: 'tabel', judul: 'Tabel', ikon: Table2, ada: (h) => h?.tabel?.baris?.length },
]
function gantiTab(kunci) {
  penuh.value = false
  aktif.value.tab = kunci
  nextTick(() => gulirKe(aktif.value, 'instant'))
}

// ---- Gulir: jawaban yang sedang dilihat menentukan judul, rel, dan baris yang menyala di daftar
const artikel = (e) => document.getElementById('tanya-' + e.id)
function gulirKe(e, behavior = 'smooth') {
  const el = artikel(e)
  if (el) utas.value.scrollTo({ top: el.offsetTop - 6, behavior })
}
function digulir() {
  layar.gulir = utas.value.scrollTop
  const terlihat = riwayat.value.findLast((e) => (artikel(e)?.offsetTop ?? Infinity) <= layar.gulir + 140)
  if (terlihat) layar.aktif = terlihat.id
}
function lompatKe(e) {
  const dariGraf = penuh.value
  penuh.value = false
  layar.aktif = e.id
  nextTick(() => gulirKe(e, dariGraf ? 'instant' : 'smooth'))
}

// ---- Kirim, ulangi, reset
async function kirim(teks) {
  const isi = teks ?? layar.masukan
  if (!isi.trim() || sedangMemuat.value) return
  layar.masukan = ''
  penuh.value = false
  aturTinggi()
  await tanyakan(isi, (e) => nextTick(() => gulirKe(e)))
}
// Coba lagi pertanyaan yang gagal
function cobaLagi(e) {
  riwayat.value = riwayat.value.filter((x) => x.id !== e.id)
  kirim(e.pertanyaan)
}
// Buang pertanyaan ini dan semua sesudahnya, lalu taruh teksnya di kotak tanya.
// Tidak langsung dikirim, jadi tidak memakai kredit sebelum tombol kirim ditekan.
function ulangiDari(e) {
  potongDari(e)
  layar.masukan = e.pertanyaan
  penuh.value = false
  aturTinggi()
  kotak.value?.focus()
}
function reset() {
  kosongkan()
  layar.masukan = ''
  penuh.value = false
  aturTinggi()
  kotak.value?.focus()
}
function mulaiDari(teks) {
  kosongkan()
  kirim(teks)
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
    el.style.height = Math.min(el.scrollHeight, 132) + 'px'
  })
}

// ---- Graf bukti diperbesar memenuhi jendela
const penuh = ref(false)
function esc(ev) {
  if (ev.key !== 'Escape' || ev.defaultPrevented || !penuh.value) return
  ev.preventDefault()
  penuh.value = false
}

onMounted(() => {
  layar.terlihat = true
  layar.belumDibaca = false
  utas.value.scrollTop = layar.gulir
  aturTinggi()
  addEventListener('keydown', esc, true)
})
onBeforeUnmount(() => {
  layar.terlihat = false
  removeEventListener('keydown', esc, true)
})
</script>

<template>
  <div class="tanya">
    <DaftarTanya @tanya="kirim" @mulai-dari="mulaiDari" @lompat="lompatKe" @ulangi="ulangiDari" />

    <div class="ruang">
      <KepalaJendela :judul="aktif ? judulTanya(aktif.pertanyaan) : 'Percakapan baru'" :ket="ket">
        <template #gambar><Wajah :entri="aktif" /></template>
        <button v-if="adaGraf(aktif)" type="button" class="bulat" :title="penuh ? 'Kembali ke jawaban' : 'Lihat graf bukti'" :aria-label="penuh ? 'Kembali ke jawaban' : 'Lihat graf bukti'" @click="penuh = !penuh">
          <component :is="penuh ? Minimize2 : Waypoints" class="size-[18px]" :stroke-width="2" />
        </button>
        <button v-if="aktif && aktif.status !== 'memuat'" type="button" class="bulat" title="Tulis ulang pertanyaan ini" aria-label="Tulis ulang pertanyaan ini" @click="ulangiDari(aktif)">
          <RotateCcw class="size-[18px]" :stroke-width="2" />
        </button>
      </KepalaJendela>

      <div v-if="penuh && adaGraf(aktif)" class="flex-1 min-h-0">
        <GrafView :key="aktif.id" polos besar :elements="aktif.hasil.elements" :tata="aktif.hasil.elements.nodes.some((n) => n.tanda === 'akar') ? 'pohon' : 'cose'" tinggi="100%" kembali="Kembali ke jawaban" />
      </div>
      <div v-show="!penuh" ref="utas" class="utas" tabindex="-1" @scroll.passive="digulir">
        <div v-if="!riwayat.length" class="m-auto max-w-[470px] text-center">
          <h2 class="text-[31px] leading-[1.2] font-bold tracking-[-0.025em] text-balance">Lagu mana yang mau ditelusuri?</h2>
          <p class="mt-3 text-[15px] text-tinta-2 text-balance">Pilih pertanyaan di kiri atau tulis sendiri. Setiap jawaban disertai node Neo4j yang membuktikannya.</p>
          <CatatanKaki class="mt-7" />
        </div>
        <article v-for="e in riwayat" :id="'tanya-' + e.id" :key="e.id">
          <Jawaban :entri="e" @ulang="cobaLagi(e)" @perbesar="((layar.aktif = e.id), (penuh = true))" />
        </article>
      </div>

      <form class="penulis" @submit.prevent="kirim()">
        <button type="button" class="pil" :title="`Model: ${modelDipakai}. Klik untuk memakai ${pendek(modelLain)}`" @click="gantiModel"><Cpu class="size-4" /> {{ pendek(modelDipakai) }}</button>
        <button v-if="riwayat.length" type="button" class="pil" title="Hapus semua pertanyaan dan mulai dari awal" @click="reset"><RotateCcw class="size-4" /> Reset</button>
        <textarea
          ref="kotak"
          v-model="layar.masukan"
          data-fokus
          rows="1"
          :placeholder="riwayat.length ? 'Tanyakan lanjutannya, misalnya: jelaskan langkahnya' : 'Tulis pertanyaan Anda'"
          aria-label="Pertanyaan"
          @keydown="tombol"
          @input="aturTinggi"
        />
        <button type="submit" class="bulat kirim" :disabled="!layar.masukan.trim() || sedangMemuat" title="Kirim" aria-label="Kirim pertanyaan">
          <ArrowUp class="size-[19px]" :stroke-width="2.3" />
        </button>
      </form>
    </div>

    <Teleport to="#samping">
      <Kaca tag="nav" class="rel" role="tablist" aria-label="Isi jawaban" :tebal="18" :kuat="80">
        <button v-for="r in REL" :key="r.kunci" type="button" role="tab" :aria-selected="!!aktif?.hasil && aktif.tab === r.kunci" :disabled="!r.ada(aktif?.hasil)" @click="gantiTab(r.kunci)">
          <component :is="r.ikon" class="size-[21px]" :stroke-width="1.9" />{{ r.judul }}
        </button>
      </Kaca>
    </Teleport>
  </div>
</template>
