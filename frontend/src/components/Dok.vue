<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { MENU } from '../router.js'
import { TENANG } from '../lib/gerak.js'
import { layar } from '../lib/percakapan.js'
import ikonTampilan from '../assets/ikon-tampilan.webp'
import Kaca from './Kaca.vue'

const props = defineProps({
  terbuka: { type: String, default: null }, // nama aplikasi yang jendelanya sedang terbuka
  panelTampilan: Boolean,
})
const emit = defineEmits(['buka', 'tampilan'])
const router = useRouter()

// Ikon membesar mengikuti kursor, seperti dok macOS
const wadah = ref(null)
let app = []
let dasar = 60
let rangka = 0
function ukur() {
  const el = wadah.value
  if (!el) return
  app = [...el.querySelectorAll('.app')].map((b) => ({ b }))
  app.forEach((a) => a.b.style.removeProperty('--w'))
  dasar = app[0].b.offsetWidth
  for (const a of app) {
    const r = a.b.getBoundingClientRect()
    a.lebar = a.tuju = dasar
    a.pusat = r.left + r.width / 2 - innerWidth / 2
  }
}
function langkah() {
  let gerak = false
  for (const a of app) {
    a.lebar += (a.tuju - a.lebar) * 0.24
    if (Math.abs(a.tuju - a.lebar) > 0.2) gerak = true
    else a.lebar = a.tuju
    a.b.style.setProperty('--w', a.lebar.toFixed(2) + 'px')
  }
  if (!gerak && app.every((a) => a.tuju === dasar)) app.forEach((a) => a.b.style.removeProperty('--w')) // kembali persis seperti semula
  rangka = gerak ? requestAnimationFrame(langkah) : 0
}
function sentuh(ev) {
  if (ev.pointerType !== 'mouse' || TENANG.matches) return
  const x = ev.clientX - innerWidth / 2
  for (const a of app) {
    const jarak = Math.min(1, Math.abs(x - a.pusat) / 150)
    a.tuju = dasar * (1 + 0.42 * Math.cos((jarak * Math.PI) / 2) ** 2)
  }
  rangka ||= requestAnimationFrame(langkah)
}
function lepas() {
  app.forEach((a) => (a.tuju = dasar))
  rangka ||= requestAnimationFrame(langkah)
}
onMounted(() => {
  ukur()
  addEventListener('resize', ukur)
})
onBeforeUnmount(() => {
  removeEventListener('resize', ukur)
  cancelAnimationFrame(rangka)
})

// Titik tengah ikon di layar: tempat jendela dituang
function tempat(nama) {
  const r = wadah.value.querySelector(`[data-app="${nama}"]`).getBoundingClientRect()
  return { x: r.left + r.width / 2, w: r.width }
}
const fokus = (nama) => wadah.value.querySelector(`[data-app="${nama}"]`)?.focus({ preventScroll: true })
defineExpose({ tempat, fokus })
</script>

<template>
  <Kaca tag="nav" class="dok" aria-label="Aplikasi" :tebal="26" :kuat="110" @pointermove="sentuh" @pointerleave="lepas">
    <div ref="wadah" class="isi-dok">
      <a
        v-for="m in MENU"
        :key="m.nama"
        class="app"
        :data-app="m.nama"
        :href="router.resolve(m.jalur).href"
        :aria-label="m.judul"
        :aria-current="terbuka === m.nama ? 'page' : undefined"
        draggable="false"
        @click.exact.prevent="emit('buka', m)"
      >
        <img :src="m.ikon" alt="" draggable="false" />
        <span class="nama">{{ m.judul }}</span>
        <i v-if="terbuka === m.nama" class="titik" />
        <i v-if="m.nama === 'tanya' && layar.belumDibaca" class="baru" aria-label="Ada jawaban baru" role="img" />
      </a>
      <i class="pemisah" />
      <button type="button" class="app" data-app="tampilan" aria-label="Tampilan dan status" aria-haspopup="dialog" :aria-expanded="panelTampilan" @click="emit('tampilan')">
        <img :src="ikonTampilan" alt="" draggable="false" />
        <span class="nama">Tampilan</span>
      </button>
    </div>
  </Kaca>
</template>
