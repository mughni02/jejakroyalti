<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, provide, ref, shallowReactive, shallowRef, watch } from 'vue'
import { RouterView, routeLocationKey, START_LOCATION, useRouter } from 'vue-router'
import { ArrowLeft } from 'lucide-vue-next'
import latar from './assets/latar.webp'
import { MENU, jalurAplikasi, siapkanHalaman } from './router.js'
import { MODE_CONTOH } from './api/klien.js'
import { gerakJendela, TENANG } from './lib/gerak.js'
import { kabari, tutupKabar } from './lib/kabar.js'
import { periksaKesehatan } from './lib/muat.js'
import { masalahStatus } from './lib/status.js'
import CatatanKaki from './components/CatatanKaki.vue'
import Dok from './components/Dok.vue'
import Kabar from './components/Kabar.vue'
import Kaca from './components/Kaca.vue'
import KepalaJendela from './components/KepalaJendela.vue'
import PanelTampilan from './components/PanelTampilan.vue'

/*
  Keadaan awal: hanya latar dan dok. Setiap aplikasi adalah rute, dan rute itulah yang membuka jendela:
  / = jendela tertutup, /tanya, /lagu/123, … = jendela terbuka. Jadi tautan, tombol Kembali, dan muat ulang tetap jalan.
*/
const router = useRouter()
const panggung = ref(null)
const jendela = ref(null)
const dok = ref(null)

// Rute yang digambar di jendela. Saat ditutup, isinya bertahan sampai animasinya selesai.
const rute = shallowRef(null)
const terbuka = ref(false)
const mapan = ref(false) // animasi buka sudah selesai
const app = computed(() => MENU.find((m) => m.nama === rute.value?.name))

// Halaman di dalam jendela membaca rute jendela, bukan rute browser yang sudah berpindah ke "/" saat menutup
const ruteHalaman = {}
for (const k of Object.keys(START_LOCATION)) Object.defineProperty(ruteHalaman, k, { get: () => (rute.value ?? START_LOCATION)[k], enumerable: true })
provide(routeLocationKey, shallowReactive(ruteHalaman))

let gerak = null
async function mainkan(arah, nama) {
  if (TENANG.matches) return true
  if (!gerak) gerak = gerakJendela(jendela.value.el, panggung.value.querySelector('.rel'), dok.value.tempat(nama))
  const ini = gerak
  if (!(await ini.mainkan(arah)) || gerak !== ini) return false
  gerak = null
  ini.batal()
  return true
}

async function buka(ke) {
  const pindah = terbuka.value
  rute.value = ke
  terbuka.value = true
  panelTampilan.value = false
  await nextTick()
  if (pindah) return
  tutupKabar()
  jendela.value.segarkan()
  panggung.value.querySelector('[data-fokus]')?.focus({ preventScroll: true })
  if (await mainkan(1, ke.name)) mapan.value = true
}

async function tutup() {
  if (!terbuka.value) return
  const nama = rute.value.name
  if (panggung.value.contains(document.activeElement)) dok.value.fokus(nama)
  terbuka.value = mapan.value = false
  if (await mainkan(-1, nama)) rute.value = null
}

watch(router.currentRoute, (ke) => (ke.name === 'awal' ? tutup() : ke.name && buka(ke)))

// Klik ikon di dok: buka, pindah, atau tutup kalau jendelanya memang sedang terbuka
const klikDok = (m) => router.push(terbuka.value && rute.value?.name === m.nama ? '/' : jalurAplikasi(m))

const panelTampilan = ref(false)
function klikLuar(ev) {
  if (panelTampilan.value && !ev.target.closest('.panel-tampilan, [data-app="tampilan"]')) panelTampilan.value = false
}
function tombol(ev) {
  if (ev.key !== 'Escape' || ev.defaultPrevented) return
  if (terbuka.value) router.push('/')
}
// Panel tampilan berada paling atas, jadi Esc menutupnya lebih dulu sebelum isi jendela ikut membaca tombolnya
function tombolPanel(ev) {
  if (ev.key !== 'Escape' || !panelTampilan.value) return
  ev.preventDefault()
  panelTampilan.value = false
}

// Halaman ini dibuka dengan mengeklik node di graf → sediakan jalan kembali ke tempat asalnya
const dariGraf = computed(() => (rute.value, window.history.state?.dariGraf ?? null))

watch(masalahStatus, (m) => m && kabari(m, 9000))
onMounted(() => {
  periksaKesehatan()
  addEventListener('pointerdown', klikLuar)
  addEventListener('keydown', tombol)
  addEventListener('keydown', tombolPanel, true)
  ;(window.requestIdleCallback ?? setTimeout)(siapkanHalaman)
})
onBeforeUnmount(() => {
  removeEventListener('pointerdown', klikLuar)
  removeEventListener('keydown', tombol)
  removeEventListener('keydown', tombolPanel, true)
})
</script>

<template>
  <div class="latar" :class="terbuka && 'mundur'"><img :src="latar" alt="" /></div>

  <main ref="panggung" class="panggung" :class="{ terbuka, mapan }" :inert="!terbuka">
    <Kaca ref="jendela" tag="section" class="jendela" :class="app?.nama === 'tanya' && 'dengan-rel'" role="dialog" :aria-label="app?.judul" :tebal="20" :kuat="100">
      <template #lapis><i class="k k-lidah" aria-hidden="true" /></template>
      <div class="isi-jendela">
        <RouterView v-if="rute" v-slot="{ Component }" :route="rute">
          <component :is="Component" v-if="app?.nama === 'tanya'" class="ganti" />
          <div v-else-if="app" :key="app.nama" class="ganti h-full flex flex-col">
            <KepalaJendela :judul="app.judul" :ket="app.ket">
              <template #gambar><img :src="app.ikon" alt="" class="size-11 rounded-[24%]" /></template>
              <span v-if="MODE_CONTOH" class="text-[13px] font-semibold text-info-teks">Data contoh</span>
              <button v-if="dariGraf" type="button" class="pil" @click="router.back()"><ArrowLeft class="size-4" /> {{ dariGraf }}</button>
              <div id="aksi-jendela" class="contents" />
            </KepalaJendela>
            <div id="gulir" class="gulir flex-1 min-h-0">
              <component :is="Component" />
              <CatatanKaki class="tepi-halaman pt-2 pb-14" />
            </div>
          </div>
        </RouterView>
      </div>
    </Kaca>
    <div id="samping" />
  </main>

  <PanelTampilan :tampil="panelTampilan" />
  <Kabar :class="terbuka && 'di-atas'" />
  <Dok ref="dok" :terbuka="terbuka ? app?.nama : null" :panel-tampilan="panelTampilan" @buka="klikDok" @tampilan="panelTampilan = !panelTampilan" />
</template>
