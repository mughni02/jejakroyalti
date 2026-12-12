<script setup>
import { computed, onMounted } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'
import { MessagesSquare, GitFork, Route, ChartColumn, PenLine, Sun, Moon, Monitor } from 'lucide-vue-next'
import { MENU } from './router.js'
import { kesehatan, periksaKesehatan } from './lib/muat.js'
import { MODE_CONTOH } from './api/klien.js'
import { tema, temaBerikutnya, NAMA_TEMA, URUTAN_TEMA } from './lib/tema.js'
import LogoJejak from './components/LogoJejak.vue'

const IKON = { MessagesSquare, GitFork, Route, ChartColumn, PenLine }
const IKON_TEMA = { sistem: Monitor, terang: Sun, gelap: Moon }
const judulTema = computed(() => {
  const berikut = URUTAN_TEMA[(URUTAN_TEMA.indexOf(tema.pilihan) + 1) % URUTAN_TEMA.length]
  return `Tema: ${NAMA_TEMA[tema.pilihan]} (klik untuk ${NAMA_TEMA[berikut].toLowerCase()})`
})
const route = useRoute()
const aktif = (m) => route.name === m.nama

onMounted(periksaKesehatan)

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

const WARNA_TITIK = { baik: 'bg-baik', kritis: 'bg-kritis', peringatan: 'bg-peringatan', info: 'bg-info', netral: 'bg-tinta-3' }
</script>

<template>
  <div class="min-h-screen lg:grid lg:grid-cols-[236px_minmax(0,1fr)]">
    <!-- Sidebar -->
    <aside
      class="lg:sticky lg:top-0 lg:h-screen flex lg:flex-col border-b lg:border-b-0 lg:border-r border-garis bg-kertas z-20"
    >
      <div class="flex items-center gap-2.5 px-4 lg:px-5 h-14 lg:h-16 shrink-0">
        <LogoJejak class="size-7 shrink-0" />
        <div class="leading-tight min-w-0">
          <div class="text-[15px] font-bold tracking-[-0.01em]">JejakRoyalti</div>
          <div class="hidden lg:block text-[11px] text-tinta-3 truncate">Royalti · Pekanbaru</div>
        </div>
        <button
          class="ml-auto grid place-items-center size-8 rounded-md text-tinta-2 hover:text-tinta hover:bg-sorot transition-colors shrink-0"
          :title="judulTema"
          :aria-label="judulTema"
          @click="temaBerikutnya"
        >
          <component :is="IKON_TEMA[tema.pilihan]" class="size-4" :stroke-width="1.9" />
        </button>
      </div>

      <nav class="flex lg:flex-col gap-0.5 px-2 lg:px-3 lg:pt-2 overflow-x-auto items-center lg:items-stretch">
        <RouterLink
          v-for="m in MENU"
          :key="m.nama"
          :to="m.jalur"
          class="group flex items-center gap-2.5 h-9 px-2.5 rounded-md text-[13.5px] font-medium whitespace-nowrap transition-colors duration-150"
          :class="
            aktif(m)
              ? 'bg-panel text-tinta shadow-[0_0_0_1px_var(--color-garis)]'
              : 'text-tinta-2 hover:text-tinta hover:bg-sorot'
          "
        >
          <component
            :is="IKON[m.ikon]"
            class="size-4 shrink-0"
            :class="aktif(m) ? 'text-tinta' : 'text-tinta-3 group-hover:text-tinta-2'"
            :stroke-width="1.9"
          />
          <span>{{ m.judul }}</span>
        </RouterLink>
      </nav>

      <div class="hidden lg:block mt-auto px-5 pb-5">
        <div class="label-bagian mb-2.5">Sistem</div>
        <dl class="space-y-1.5 text-[12px]">
          <div v-for="b in baris" :key="b.nama" class="flex items-center gap-2" :title="b.ket">
            <span class="size-1.5 rounded-full shrink-0" :class="WARNA_TITIK[b.nada]" />
            <dt class="text-tinta-3 w-[68px] shrink-0">{{ b.nama }}</dt>
            <dd class="text-tinta-2 font-mono text-[11px] truncate">{{ b.nilai }}</dd>
          </div>
        </dl>
        <div class="mt-4 pt-3 border-t border-garis text-[11px] text-tinta-3 leading-relaxed">
          Tanggal acuan <span class="font-mono text-tinta-2">5 Des 2026</span><br />
          Pemutaran <span class="font-mono text-tinta-2">Sep–Nov 2026</span>
        </div>
      </div>
    </aside>

    <!-- Konten -->
    <div class="flex flex-col min-w-0 min-h-screen">
      <div
        v-if="MODE_CONTOH"
        class="flex items-center gap-2 px-6 lg:px-8 h-9 border-b border-garis bg-info-latar text-info-teks text-[12.5px]"
      >
        <span class="font-semibold">Mode contoh</span>
        <span class="text-info-teks/80 truncate">
          Data dibaca langsung dari CSV <code class="font-mono text-[11.5px]">data/final</code>; hasil GDS dihitung di
          browser dan jawaban LLM adalah contoh tetap.
        </span>
      </div>

      <main class="flex-1 min-w-0">
        <RouterView v-slot="{ Component }">
          <component :is="Component" />
        </RouterView>
      </main>

      <footer
        class="px-6 lg:px-8 py-4 border-t border-garis text-[12px] text-tinta-3 flex flex-wrap gap-x-6 gap-y-1 justify-between"
      >
        <p>
          <span class="text-tinta-2 font-medium">Data lisensi, pemutaran, sengketa, dan nilai rupiah adalah simulasi.</span>
          Bukan nasihat hukum.
        </p>
        <p>
          Sumber: MusicBrainz (CC0) · LaguQA, Hendianto (2026), Kaggle (CC BY-NC 4.0) · data sintetis
        </p>
      </footer>
    </div>
  </div>
</template>
