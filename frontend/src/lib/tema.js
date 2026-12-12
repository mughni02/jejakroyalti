// Tema tampilan: 'sistem' (ikut pengaturan OS), 'terang', atau 'gelap'. Disimpan di localStorage.
// Warna UI berganti lewat variabel CSS di :root[data-theme="dark"] (lihat style.css);
// komponen yang menggambar di canvas/SVG (Cytoscape, grafik) membaca `tema.mode` secara reaktif.
import { reactive } from 'vue'

const KUNCI = 'jejakroyalti:tema'
export const URUTAN_TEMA = ['sistem', 'terang', 'gelap']
export const NAMA_TEMA = { sistem: 'Ikuti sistem', terang: 'Terang', gelap: 'Gelap' }

const media = window.matchMedia('(prefers-color-scheme: dark)')

export const tema = reactive({
  pilihan: URUTAN_TEMA.includes(localStorage.getItem(KUNCI)) ? localStorage.getItem(KUNCI) : 'sistem',
  mode: 'light', // hasil akhir: 'light' | 'dark'
})

function terapkan() {
  tema.mode = tema.pilihan === 'gelap' || (tema.pilihan === 'sistem' && media.matches) ? 'dark' : 'light'
  document.documentElement.dataset.theme = tema.mode
}

export function aturTema(pilihan) {
  tema.pilihan = pilihan
  localStorage.setItem(KUNCI, pilihan)
  terapkan()
}

export function temaBerikutnya() {
  aturTema(URUTAN_TEMA[(URUTAN_TEMA.indexOf(tema.pilihan) + 1) % URUTAN_TEMA.length])
}

media.addEventListener('change', terapkan)
terapkan()
