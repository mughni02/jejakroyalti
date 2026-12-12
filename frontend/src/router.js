import { createRouter, createWebHistory } from 'vue-router'

export const MENU = [
  { nama: 'tanya', jalur: '/', judul: 'Tanya Royalti', ikon: 'MessagesSquare', ket: 'Tanya jawab dengan agen LLM' },
  { nama: 'lagu', jalur: '/lagu', judul: 'Jelajah Lagu', ikon: 'GitFork', ket: 'Pohon turunan & pemegang hak' },
  { nama: 'jalur', jalur: '/jalur', judul: 'Jalur Kolaborasi', ikon: 'Route', ket: 'Jalur kenalan terpendek' },
  { nama: 'analitik', jalur: '/analitik', judul: 'Analitik', ikon: 'ChartColumn', ket: 'GDS & statistik' },
  { nama: 'kelola', jalur: '/kelola', judul: 'Kelola Data', ikon: 'PenLine', ket: 'Tambah, ubah, hapus' },
]

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'tanya', component: () => import('./pages/TanyaRoyalti.vue') },
    { path: '/lagu/:id?', name: 'lagu', component: () => import('./pages/JelajahLagu.vue') },
    { path: '/jalur', name: 'jalur', component: () => import('./pages/JalurKolaborasi.vue') },
    { path: '/analitik/:tab?', name: 'analitik', component: () => import('./pages/Analitik.vue') },
    { path: '/kelola', name: 'kelola', component: () => import('./pages/KelolaData.vue') },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior: () => ({ top: 0 }),
})

router.afterEach((ke) => {
  const item = MENU.find((m) => m.nama === ke.name)
  document.title = item ? `${item.judul} · JejakRoyalti` : 'JejakRoyalti'
})
