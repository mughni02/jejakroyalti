<script setup>
import { computed } from 'vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { Maximize2 } from 'lucide-vue-next'
import { fmtToken, fmtUsd } from '../../lib/format.js'
import { adaGraf, pendek } from '../../lib/percakapan.js'
import BlokCypher from '../BlokCypher.vue'
import GrafView from '../GrafView.vue'
import KeadaanMuat from '../KeadaanMuat.vue'
import TabelHasil from '../TabelHasil.vue'

// Satu tanya-jawab: balon pertanyaan, lalu isi jawaban sesuai pilihan di rel (jawaban, langkah, Cypher, tabel).
const props = defineProps({ entri: { type: Object, required: true } })
const emit = defineEmits(['ulang', 'perbesar'])
const h = computed(() => props.entri.hasil)

const md = (teks) => DOMPurify.sanitize(marked.parse(teks || '', { breaks: false }))
// Jawaban LLM berformat "### Maksud", "### Langkah", "### Hasil", "### Catatan".
// Bagian maksud jadi balon pertama, graf buktinya menyusul, lalu sisanya.
const balon = computed(() => {
  const bagian = (h.value?.jawaban || '').split(/^(?=#{1,4} )/m).filter((b) => b.trim())
  const maksud = bagian.findIndex((b) => /^#+ *maksud/i.test(b))
  if (maksud < 0 || bagian.length < 2) return { buka: '', isi: md(h.value?.jawaban) }
  return { buka: md(bagian.slice(0, maksud + 1).join('')), isi: md(bagian.slice(maksud + 1).join('')) }
})

const KET_BUKTI = {
  query: 'Node dan relasi diambil langsung dari hasil query yang dijalankan agen.',
  royalti: 'Jalur perhitungan royalti: tempat usaha → rekaman yang paling sering diputar → lagu → pencipta, pelaku, label → LMK (maks. 5 rekaman teratas).',
  otomatis: 'Dicocokkan otomatis dari ID dan nama di hasil query, karena query tidak mengembalikan node. Nama yang sama bisa merujuk ke node berbeda.',
}

const ALAT = { cari_entitas: 'Mencari entitas', jalankan_cypher: 'Menjalankan query Cypher', estimasi_royalti: 'Menghitung estimasi royalti' }
const ringkasArg = (a) => {
  const s = JSON.stringify(a ?? {})
  return s.length > 140 ? s.slice(0, 140) + '…' : s
}

const tabel = computed(() => {
  const t = h.value?.tabel
  if (!t) return null
  return {
    kolom: t.kolom.map((k, i) => ({ kunci: 'k' + i, judul: k, kanan: t.baris.every((b) => b[i] == null || typeof b[i] === 'number') })),
    baris: t.baris.map((b, j) => ({ _i: j, ...Object.fromEntries(b.map((v, i) => ['k' + i, v])) })),
  }
})
// graf tanpa relasi dan jalur pendek tidak perlu kartu setinggi graf penuh
const tinggiGraf = computed(() => {
  const { nodes, edges } = h.value.elements
  return !edges.length && nodes.length <= 5 ? '190px' : nodes.length > 16 ? '430px' : '350px'
})
</script>

<template>
  <div class="balon saya">{{ entri.pertanyaan }}</div>

  <div v-if="entri.status === 'memuat'" class="balon dia flex items-center gap-3" aria-live="polite">
    <i class="piringan" />
    <span>Agen sedang mencari entitas dan menjalankan query… <span class="text-tinta-2">{{ pendek(entri.model) }}</span></span>
  </div>

  <KeadaanMuat v-else-if="entri.status === 'galat'" class="max-w-[600px]" :galat="entri.galat" @ulang="emit('ulang')" />

  <template v-else-if="h">
    <template v-if="entri.tab === 'jawaban'">
      <div v-if="balon.buka" class="balon dia prosa" v-html="balon.buka" />
      <section v-if="adaGraf(entri)" class="kartu-bukti" aria-label="Graf bukti">
        <header>
          <b>Bukti di graf Neo4j</b>
          <span>{{ h.elements.nodes.length }} node, {{ h.elements.edges.length }} relasi</span>
          <button type="button" class="pil !h-8 !px-3" @click="emit('perbesar')"><Maximize2 class="!size-[14px]" /> Perbesar</button>
        </header>
        <GrafView
          polos
          :elements="h.elements"
          :tata="h.elements.nodes.some((n) => n.tanda === 'akar') ? 'pohon' : 'cose'"
          :tinggi="tinggiGraf"
          kembali="Kembali ke jawaban"
          :sebar="!entri.mini"
          @mini="(m) => (entri.mini ??= m)"
        />
        <p>Klik lagu, rekaman, musisi, atau label untuk membuka halamannya. {{ KET_BUKTI[h.bukti?.sumber] ?? KET_BUKTI.query }}</p>
      </section>
      <div class="balon dia lebar prosa" v-html="balon.isi" />
      <p v-if="!adaGraf(entri) && h.langkah?.length" class="meta">
        Tidak ada node yang bisa ditampilkan untuk jawaban ini, karena hasilnya hanya angka atau teks.
      </p>
    </template>

    <ol v-else-if="entri.tab === 'langkah'" class="balon dia lebar deret-langkah">
      <li v-for="l in h.langkah" :key="l.no">
        <b class="no" :class="l.error && '!bg-kritis-latar !text-kritis-teks'">{{ l.no }}</b>
        <div class="min-w-0">
          {{ ALAT[l.alat] ?? 'Memakai alat' }} <code>{{ l.alat }}</code>
          <span class="block text-tinta-2">{{ l.ringkasan }}</span>
          <span class="block mt-0.5 font-mono text-[11.5px] text-tinta-2 break-all">{{ ringkasArg(l.argumen) }}</span>
          <span v-if="l.error" class="block mt-1 text-[13px] text-kritis-teks">{{ l.error }}</span>
        </div>
      </li>
    </ol>

    <BlokCypher v-else-if="entri.tab === 'cypher'" class="lebar" :cypher="h.cypher" judul="Cypher yang dijalankan agen" terbuka />

    <div v-else-if="entri.tab === 'tabel'" class="panel lebar overflow-hidden flex-none">
      <TabelHasil v-bind="tabel" kunci-baris="_i" tinggi-maks="460px" />
      <p v-if="h.tabel.terpotong" class="px-5 py-2.5 border-t border-garis text-[12.5px] text-tinta-2">Hasil dipotong pada 200 baris.</p>
    </div>

    <p class="meta">
      {{ pendek(h.model) }}<template v-if="h.durasi_detik != null">, {{ String(h.durasi_detik).replace('.', ',') }} detik</template>, {{ fmtToken(h.biaya?.token_masuk) }} token masuk,
      {{ fmtToken(h.biaya?.token_keluar) }} token keluar, {{ fmtUsd(h.biaya?.usd) }}
    </p>
  </template>
</template>
