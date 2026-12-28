<script setup>
import { computed, ref, watch } from 'vue'
import { Search, X } from 'lucide-vue-next'
import { api } from '../api/klien.js'
import { JENIS_REKAMAN, JENIS_TEMPAT } from '../lib/format.js'

/*
  Kotak isian dengan saran otomatis (autocomplete).
  v-model berisi objek terpilih { id, nama, ...baris asli } atau null.
*/
const props = defineProps({
  jenis: { type: String, required: true }, // lagu | musisi | label | pengguna | rekaman | lisensi
  modelValue: { type: Object, default: null },
  placeholder: { type: String, default: 'Ketik untuk mencari…' },
  params: { type: Object, default: () => ({}) },
  id: { type: String, default: undefined },
})
const emit = defineEmits(['update:modelValue'])

const KONFIG = {
  lagu: { path: '/lagu', id: 'lagu_id', nama: (r) => r.judul, meta: (r) => [r.genre, r.tahun].filter(Boolean).join(' · ') },
  musisi: { path: '/musisi', id: 'musisi_id', nama: (r) => r.nama, meta: (r) => (r.tipe === 'Group' ? 'Grup' : 'Perorangan') },
  label: { path: '/label', id: 'label_id', nama: (r) => r.nama, meta: () => 'Label', lokal: true },
  pengguna: {
    path: '/pengguna',
    id: 'pengguna_id',
    nama: (r) => r.nama,
    meta: (r) => [JENIS_TEMPAT[r.jenis] ?? r.jenis, r.kecamatan].filter(Boolean).join(' · '),
  },
  rekaman: {
    path: '/rekaman',
    id: 'rekaman_id',
    nama: (r) => r.judul,
    meta: (r) => [JENIS_REKAMAN[r.jenis] ?? r.jenis, (r.pelaku ?? []).join(', ')].filter(Boolean).join(' · '),
  },
  lisensi: {
    path: '/lisensi',
    id: 'lisensi_id',
    nama: (r) => r.no_lisensi,
    meta: (r) => [r.jenis, r.status, r.pemegang].filter(Boolean).join(' · '),
  },
}
const k = computed(() => KONFIG[props.jenis])

const teks = ref(props.modelValue?.nama ?? '')
const daftar = ref([])
const buka = ref(false)
const sorot = ref(0)
const memuat = ref(false)
let pewaktu = null
let nomor = 0
let cacheLokal = null

watch(
  () => props.modelValue,
  (v) => {
    teks.value = v?.nama ?? ''
  },
)

async function cari(q) {
  const ini = ++nomor
  memuat.value = true
  try {
    let hasil
    if (k.value.lokal) {
      cacheLokal ??= await api.get(k.value.path)
      const kecil = q.toLowerCase()
      hasil = cacheLokal.filter((r) => k.value.nama(r).toLowerCase().includes(kecil)).slice(0, 20)
    } else {
      hasil = await api.get(k.value.path, { cari: q, limit: 20, ...props.params })
    }
    if (ini !== nomor) return
    daftar.value = (hasil ?? []).map((r) => ({ ...r, id: r[k.value.id], nama: k.value.nama(r), meta: k.value.meta(r) }))
    sorot.value = 0
  } catch {
    if (ini === nomor) daftar.value = []
  } finally {
    if (ini === nomor) memuat.value = false
  }
}

function ketik(e) {
  teks.value = e.target.value
  buka.value = true
  if (props.modelValue) emit('update:modelValue', null)
  clearTimeout(pewaktu)
  pewaktu = setTimeout(() => cari(teks.value.trim()), 180)
}

function fokus() {
  buka.value = true
  if (!daftar.value.length) cari(props.modelValue ? '' : teks.value.trim())
}

function pilih(r) {
  emit('update:modelValue', r)
  teks.value = r.nama
  buka.value = false
}

function kosongkan() {
  emit('update:modelValue', null)
  teks.value = ''
  cari('')
}

function tombol(e) {
  if (!buka.value && (e.key === 'ArrowDown' || e.key === 'Enter')) {
    buka.value = true
    return
  }
  if (e.key === 'ArrowDown') {
    sorot.value = Math.min(sorot.value + 1, daftar.value.length - 1)
    e.preventDefault()
  } else if (e.key === 'ArrowUp') {
    sorot.value = Math.max(sorot.value - 1, 0)
    e.preventDefault()
  } else if (e.key === 'Enter' && daftar.value[sorot.value]) {
    pilih(daftar.value[sorot.value])
    e.preventDefault()
  } else if (e.key === 'Escape' && buka.value) {
    buka.value = false
    e.preventDefault() // jangan sampai jendelanya ikut tertutup
  }
}

function tutupNanti() {
  setTimeout(() => (buka.value = false), 120)
}
</script>

<template>
  <div class="relative">
    <Search class="absolute left-4 top-1/2 -translate-y-1/2 size-4 text-tinta-3 pointer-events-none" />
    <input
      :id="id"
      class="input pl-10 pr-10"
      :class="modelValue && 'font-semibold'"
      :value="teks"
      :placeholder="placeholder"
      role="combobox"
      :aria-expanded="buka"
      autocomplete="off"
      @input="ketik"
      @focus="fokus"
      @blur="tutupNanti"
      @keydown="tombol"
    />
    <button
      v-if="teks"
      class="absolute right-2.5 top-1/2 -translate-y-1/2 grid place-items-center size-6 rounded text-tinta-3 hover:text-tinta hover:bg-sorot"
      aria-label="Kosongkan"
      @mousedown.prevent
      @click="kosongkan"
    >
      <X class="size-3.5" />
    </button>
    <ul
      v-if="buka && (daftar.length || memuat)"
      class="absolute z-30 left-0 right-0 mt-1 max-h-72 overflow-auto rounded-[18px] border border-garis bg-panel p-1.5 shadow-[0_10px_30px_-12px_rgba(var(--bayangan),0.25)]"
      role="listbox"
    >
      <li v-if="memuat && !daftar.length" class="px-3 py-2 text-[12.5px] text-tinta-3">Mencari…</li>
      <li
        v-for="(r, i) in daftar"
        :key="r.id"
        role="option"
        :aria-selected="i === sorot"
        class="px-3 py-1.5 rounded-xl cursor-pointer flex items-baseline gap-2"
        :class="i === sorot ? 'bg-sorot' : ''"
        @mousedown.prevent="pilih(r)"
        @mouseenter="sorot = i"
      >
        <span class="text-[13px] font-medium truncate">{{ r.nama }}</span>
        <span class="ml-auto text-[11.5px] text-tinta-3 truncate max-w-[55%] text-right">{{ r.meta }}</span>
      </li>
    </ul>
  </div>
</template>
