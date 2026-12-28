// Isi percakapan chatbot. Disimpan di luar halaman supaya menutup jendela tidak membuang jawaban
// yang sedang ditunggu (setiap jawaban memakai kredit LLM). Riwayat bertahan sampai tab browser ditutup.
import { computed, reactive, ref, watch } from 'vue'
import { api } from '../api/klien.js'
import { kesehatan } from './muat.js'

const KUNCI_SIMPAN = 'jejakroyalti:riwayat-tanya'

export const riwayat = ref(JSON.parse(sessionStorage.getItem(KUNCI_SIMPAN) || '[]').filter((e) => e.status !== 'memuat'))
watch(riwayat, (v) => sessionStorage.setItem(KUNCI_SIMPAN, JSON.stringify(v)), { deep: true })

// Hal-hal yang harus sama saat jendela dibuka lagi: tulisan di kotak tanya, posisi gulir, jawaban yang sedang dilihat
export const layar = reactive({ masukan: '', gulir: 0, aktif: null, terlihat: false, belumDibaca: false })

export const pendek = (m) => (m || '').split('/').pop()
const pilihanModel = ref('utama')
const model = computed(() => ({
  utama: kesehatan.data?.llm?.model_utama ?? 'anthropic/claude-haiku-5.5',
  pembanding: kesehatan.data?.llm?.model_pembanding ?? 'openai/gpt-6-luna',
}))
export const modelDipakai = computed(() => model.value[pilihanModel.value])
export const modelLain = computed(() => model.value[pilihanModel.value === 'utama' ? 'pembanding' : 'utama'])
export const gantiModel = () => (pilihanModel.value = pilihanModel.value === 'utama' ? 'pembanding' : 'utama')

export const sedangMemuat = computed(() => riwayat.value.some((e) => e.status === 'memuat'))
export const biayaSesi = computed(() => riwayat.value.reduce((a, e) => a + (e.hasil?.biaya?.usd ?? 0), 0))
export const adaGraf = (e) => !!e?.hasil?.elements?.nodes?.length

// Tandai node yang namanya disebut di teks jawaban (dipakai untuk sorotan di graf)
function tandaiDisebut(hasil) {
  const teks = (hasil?.jawaban || '').toLowerCase()
  for (const n of hasil?.elements?.nodes ?? []) {
    const nama = (n.nama || '').toLowerCase()
    n.disebut = nama.length >= 3 && teks.includes(nama)
  }
}

// 3 tanya-jawab terakhir ikut dikirim supaya pertanyaan lanjutan ("jelaskan langkahnya") bisa dijawab
const konteks = () =>
  riwayat.value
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

// Kirim satu pertanyaan. `saatDicatat` dipanggil begitu pertanyaannya masuk daftar (sebelum jawabannya datang).
export async function tanyakan(teks, saatDicatat) {
  const pertanyaan = (teks ?? '').trim()
  if (!pertanyaan || sedangMemuat.value) return
  const riwayatKirim = konteks()
  riwayat.value.push({ id: Date.now(), pertanyaan, model: modelDipakai.value, status: 'memuat', hasil: null, galat: null, tab: 'jawaban' })
  const e = riwayat.value.at(-1)
  layar.aktif = e.id
  saatDicatat?.(e)
  try {
    const hasil = await api.post('/tanya', { pertanyaan, model: e.model, riwayat: riwayatKirim })
    tandaiDisebut(hasil)
    e.hasil = hasil
    e.status = 'selesai'
  } catch (err) {
    e.galat = err.message
    e.status = 'galat'
  }
  if (!layar.terlihat && riwayat.value.includes(e)) layar.belumDibaca = true
}

// Buang pertanyaan ini dan semua sesudahnya
export function potongDari(e) {
  const i = riwayat.value.findIndex((x) => x.id === e.id)
  if (i < 0) return
  riwayat.value = riwayat.value.slice(0, i)
  layar.aktif = riwayat.value.at(-1)?.id ?? null
}

export function kosongkan() {
  riwayat.value = []
  layar.aktif = null
  layar.gulir = 0
}
