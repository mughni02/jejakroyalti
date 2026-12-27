<script setup>
import { computed, nextTick, onMounted, watch } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { MessageCircle, GitFork, Route, ChartColumn, PenLine, Sun, Moon, Monitor, ArrowLeft } from 'lucide-vue-next'
import { MENU } from './router.js'
import { kesehatan, periksaKesehatan } from './lib/muat.js'
import { MODE_CONTOH } from './api/klien.js'
import { tema, temaBerikutnya, NAMA_TEMA, URUTAN_TEMA } from './lib/tema.js'
import CatatanKaki from './components/CatatanKaki.vue'

const IKON = { MessageCircle, GitFork, Route, ChartColumn, PenLine }
const IKON_TEMA = { sistem: Monitor, terang: Sun, gelap: Moon }
const temaLanjut = computed(() => NAMA_TEMA[URUTAN_TEMA[(URUTAN_TEMA.indexOf(tema.pilihan) + 1) % URUTAN_TEMA.length]])
const route = useRoute()
const router = useRouter()
const aktif = (m) => route.name === m.nama

onMounted(periksaKesehatan)

// Di HP menu bisa digeser ke samping: pastikan menu yang aktif selalu terlihat
watch(
  () => route.name,
  () => nextTick(() => document.querySelector('nav [aria-current="page"]')?.scrollIntoView({ inline: 'center', block: 'nearest' })),
)

const baris = computed(() => {
  const d = kesehatan.data
  if (!kesehatan.dimuat) return [{ nama: 'Backend', nilai: 'memeriksa…', nada: 'netral' }]
  if (!d) return [{ nama: 'Backend', nilai: 'tidak terhubung', nada: 'kritis', ket: kesehatan.galat }]
  if (d.mock) {
    return [
      { nama: 'Data', nilai: 'CSV data/final', nada: 'info' },
      { nama: 'Neo4j', nilai: 'tidak dipakai', nada: 'netral' },
      { nama: 'LLM', nilai: 'jawaban contoh', nada: 'netral' },
    ]
  }
  return [
    { nama: 'Neo4j', nilai: d.neo4j?.terhubung ? d.neo4j.versi : 'terputus', nada: d.neo4j?.terhubung ? 'baik' : 'kritis' },
    { nama: 'GDS', nilai: d.neo4j?.gds_versi ?? '—', nada: d.neo4j?.gds_versi ? 'baik' : 'peringatan' },
    {
      nama: 'LLM',
      nilai: d.llm?.siap ? (d.llm.model_utama || '').split('/').pop() : 'API key kosong',
      nada: d.llm?.siap ? 'baik' : 'peringatan',
    },
  ]
})

// Satu kalimat untuk rel kiri; rinciannya muncul saat kursor di atasnya
const status = computed(() => {
  const b = baris.value
  const masalah = b.find((x) => x.nada === 'kritis') ?? b.find((x) => x.nada === 'peringatan')
  if (!kesehatan.dimuat) return { teks: 'Memeriksa…', nada: 'netral' }
  if (MODE_CONTOH) return { teks: 'Data contoh', nada: 'info' }
  if (!masalah) return { teks: 'Neo4j siap', nada: 'baik' }
  return { teks: `${masalah.nama} ${masalah.nada === 'kritis' ? 'terputus' : 'belum siap'}`, nada: masalah.nada }
})

const WARNA_TITIK = { baik: 'bg-baik', kritis: 'bg-kritis', peringatan: 'bg-peringatan', info: 'bg-info', netral: 'bg-tinta-3' }

// Halaman ini dibuka dengan mengeklik node di graf → sediakan jalan kembali ke tempat asalnya
const dariGraf = computed(() => (route.fullPath, window.history.state?.dariGraf ?? null))
</script>

<template>
  <div class="margin-bingkai h-dvh">
    <div class="bingkai h-full flex flex-col lg:flex-row min-h-0">
      <!-- Rel menu: bulat berikon di laptop, pil berlabel di layar sempit -->
      <aside
        class="relative z-30 shrink-0 lg:w-[116px] flex flex-col lg:items-center gap-3 lg:gap-0 px-4 lg:px-0 pt-4 lg:pt-10 pb-3 lg:pb-8 border-b lg:border-b-0 border-garis"
      >
        <div class="flex items-center lg:block">
          <RouterLink to="/" class="text-[14px] font-bold tracking-[-0.01em]">JejakRoyalti</RouterLink>
          <span class="lg:hidden ml-auto mr-3 inline-flex items-center gap-1.5 text-[12px] text-tinta-2">
            <span class="size-[7px] rounded-full" :class="WARNA_TITIK[status.nada]" />{{ status.teks }}
          </span>
          <button class="lg:hidden bulat !size-9" :aria-label="`Tema: ${NAMA_TEMA[tema.pilihan]}. Ganti ke ${temaLanjut}`" @click="temaBerikutnya">
            <component :is="IKON_TEMA[tema.pilihan]" class="size-4" :stroke-width="1.8" />
          </button>
        </div>
        <div class="hidden lg:block w-11 h-px bg-garis my-3.5" />

        <nav class="flex lg:flex-col gap-2 lg:gap-3 max-lg:overflow-x-auto max-lg:-mx-4 max-lg:px-4 [scrollbar-width:none]" aria-label="Menu utama">
          <div v-for="m in MENU" :key="m.nama" class="punya-petunjuk relative shrink-0">
            <RouterLink
              :to="m.jalur"
              class="bulat max-lg:!flex max-lg:!w-auto max-lg:!h-9 max-lg:items-center max-lg:gap-2 max-lg:px-3.5"
              :class="aktif(m) && 'aktif'"
              :aria-label="m.judul"
              :aria-current="aktif(m) ? 'page' : undefined"
            >
              <component :is="IKON[m.ikon]" class="size-[18px] max-lg:size-4" :stroke-width="1.8" />
              <span class="lg:hidden text-[13px] font-medium whitespace-nowrap">{{ m.judul }}</span>
            </RouterLink>
            <div class="petunjuk max-lg:hidden" role="presentation">
              <div class="font-semibold">{{ m.judul }}</div>
              <div class="text-tinta-2">{{ m.ket }}</div>
            </div>
          </div>
        </nav>

        <div class="hidden lg:flex flex-col items-center gap-4 mt-auto">
          <div class="punya-petunjuk relative">
            <button class="bulat" :aria-label="`Tema: ${NAMA_TEMA[tema.pilihan]}. Ganti ke ${temaLanjut}`" @click="temaBerikutnya">
              <component :is="IKON_TEMA[tema.pilihan]" class="size-[18px]" :stroke-width="1.8" />
            </button>
            <div class="petunjuk" role="presentation">
              <div class="font-semibold">Tema: {{ NAMA_TEMA[tema.pilihan] }}</div>
              <div class="text-tinta-2">Klik untuk {{ temaLanjut.toLowerCase() }}</div>
            </div>
          </div>
          <div class="punya-petunjuk relative">
            <button type="button" class="flex items-center gap-1.5 text-[12px] text-tinta-2 cursor-default" aria-label="Status sistem">
              <span class="size-[7px] rounded-full" :class="WARNA_TITIK[status.nada]" />{{ status.teks }}
            </button>
            <dl class="petunjuk !top-auto !bottom-0 !translate-y-0 space-y-1">
              <div v-for="b in baris" :key="b.nama" class="flex items-center gap-2">
                <span class="size-1.5 rounded-full shrink-0" :class="WARNA_TITIK[b.nada]" />
                <dt class="w-14 text-tinta-2">{{ b.nama }}</dt>
                <dd class="truncate">{{ b.ket || b.nilai }}</dd>
              </div>
              <div class="pt-1 text-tinta-3">Tanggal acuan 5 Des 2026, pemutaran Sep–Nov 2026</div>
            </dl>
          </div>
        </div>
      </aside>

      <!-- Isi halaman. Tanya Royalti mengatur gulirannya sendiri karena kotak tanya menetap di bawah. -->
      <main class="flex-1 min-w-0 min-h-0 flex flex-col">
        <div v-if="MODE_CONTOH" class="tepi-halaman pt-3 text-[12.5px] text-info-teks">
          <span class="font-semibold">Mode contoh.</span>
          Data dari CSV <code class="font-mono text-[11.5px]">data/final</code>, GDS dihitung di browser, jawaban LLM contoh tetap.
        </div>
        <div v-if="dariGraf" class="tepi-halaman pt-4">
          <button class="pil" @click="router.back()"><ArrowLeft class="size-4" /> {{ dariGraf }}</button>
        </div>

        <RouterView v-slot="{ Component }">
          <component :is="Component" v-if="route.name === 'tanya'" />
          <div v-else-if="route.name" id="gulir" class="gulir flex-1 min-h-0">
            <div class="min-h-full flex flex-col">
              <div class="flex-1"><component :is="Component" /></div>
              <CatatanKaki class="tepi-halaman pb-7 pt-2" />
            </div>
          </div>
        </RouterView>
      </main>
    </div>
  </div>
</template>
