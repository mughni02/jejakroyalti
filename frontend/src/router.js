import { createRouter, createWebHistory } from 'vue-router'
import ikonTanya from './assets/ikon-tanya.webp'
import ikonLagu from './assets/ikon-lagu.webp'
import ikonJalur from './assets/ikon-jalur.webp'
import ikonAnalitik from './assets/ikon-analitik.webp'
import ikonKelola from './assets/ikon-kelola.webp'

// Aplikasi di dok. Setiap aplikasi adalah satu halaman yang dibuka di jendela kaca.
export const MENU = [
  { nama: 'tanya', jalur: '/tanya', judul: 'Tanya Royalti', ikon: ikonTanya, ket: 'Tanya jawab dengan agen LLM' },
  { nama: 'lagu', jalur: '/lagu', judul: 'Jelajah Lagu', ikon: ikonLagu, ket: 'Pohon cover, status lisensi, dan pemegang hak' },
  { nama: 'jalur', jalur: '/jalur', judul: 'Jalur Kolaborasi', ikon: ikonJalur, ket: 'Perantara tercepat dari label atau musisi ke seorang pencipta' },
  { nama: 'analitik', jalur: '/analitik', judul: 'Analitik', ikon: ikonAnalitik, ket: 'Siapa yang paling berpengaruh, dan di mana musiknya paling sering diputar' },
  { nama: 'kelola', jalur: '/kelola', judul: 'Kelola Data', ikon: ikonKelola, ket: 'Tambah dan ubah data lewat form. LLM tidak pernah menulis ke database' },
]

const HALAMAN = {
  tanya: () => import('./pages/TanyaRoyalti.vue'),
  lagu: () => import('./pages/JelajahLagu.vue'),
  jalur: () => import('./pages/JalurKolaborasi.vue'),
  analitik: () => import('./pages/Analitik.vue'),
  kelola: () => import('./pages/KelolaData.vue'),
}
// Dipanggil saat browser menganggur, supaya jendela langsung terbuka ketika ikonnya diklik
export const siapkanHalaman = () => Object.values(HALAMAN).forEach((muat) => muat().catch(() => {}))

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'awal', component: { render: () => null } }, // hanya latar dan dok
    { path: '/tanya', name: 'tanya', component: HALAMAN.tanya },
    { path: '/lagu/:id?', name: 'lagu', component: HALAMAN.lagu },
    { path: '/jalur', name: 'jalur', component: HALAMAN.jalur },
    { path: '/analitik/:tab?', name: 'analitik', component: HALAMAN.analitik },
    { path: '/kelola', name: 'kelola', component: HALAMAN.kelola },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  // Yang bergulir adalah elemen #gulir di dalam jendela. Tombol Kembali memulihkan posisi terakhir.
  // Chatbot mengatur posisi gulirnya sendiri (lib/percakapan.js).
  scrollBehavior(ke, dari, tersimpan) {
    const el = document.getElementById('gulir')
    if (el && ke.name !== 'tanya' && ke.name !== 'awal') el.scrollTop = tersimpan ? (posisiGulir.get(ke.fullPath) ?? 0) : 0
    return false
  },
})

const posisiGulir = new Map()
// Halaman terakhir tiap aplikasi: membuka ikonnya lagi kembali ke lagu atau tab yang sama
const terakhir = {}
export const jalurAplikasi = (m) => terakhir[m.nama] ?? m.jalur

router.beforeEach((ke, dari) => {
  posisiGulir.set(dari.fullPath, document.getElementById('gulir')?.scrollTop ?? 0)
})

router.afterEach((ke) => {
  const item = MENU.find((m) => m.nama === ke.name)
  if (item) terakhir[item.nama] = ke.fullPath
  document.title = item ? `${item.judul} · JejakRoyalti` : 'JejakRoyalti'
})
