// Warna node graf per label Neo4j. Sama untuk mode terang dan gelap: semuanya warna tengah yang kontrasnya
// minimal 3:1 terhadap ikon putih di dalam node, dan masih terlihat di atas kaca terang maupun gelap.
// Ikon di dalam node (lib/ikon-node.js) adalah penanda kedua, jadi identitas tidak hanya bergantung pada warna.
import { tema } from './tema.js'

const LABEL = {
  Lagu: { warna: '#2f7fdc', nama: 'Lagu' },
  Rekaman: { warna: '#dc5a1b', nama: 'Rekaman' },
  Musisi: { warna: '#0a967a', nama: 'Musisi' },
  Label: { warna: '#b87700', nama: 'Label' },
  Pengguna: { warna: '#d8437f', nama: 'Tempat usaha' },
  LMK: { warna: '#168a2b', nama: 'LMK' },
  Lisensi: { warna: '#7a5ce6', nama: 'Lisensi' },
  Sengketa: { warna: '#d23536', nama: 'Sengketa' },
  Penerbit: { warna: '#6f7278', nama: 'Penerbit' },
  Daerah: { warna: '#8a7364', nama: 'Daerah' },
}
export const gayaLabel = (label) => LABEL[label] ?? { warna: '#6f7278', nama: label }

// Seri bulan untuk grafik kolom. Dibaca di dalam render/computed, jadi ikut berganti saat tema berubah.
const SERI = {
  light: ['#257de0', '#e2611f', '#00957a'],
  dark: ['#4b9bf2', '#ee7430', '#16b896'],
}
export const warnaSeri = () => SERI[tema.mode]

// Ambil nilai variabel warna UI saat ini (untuk Cytoscape yang menggambar di canvas).
export const warnaCss = (nama) =>
  getComputedStyle(document.documentElement).getPropertyValue(`--color-${nama}`).trim() || '#888888'
