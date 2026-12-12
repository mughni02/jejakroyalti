// Warna & bentuk node graf per label Neo4j, untuk mode terang dan gelap.
// Palet kategorikal dari panduan dataviz: urutan slot tetap; versi gelap adalah langkah warna yang sama
// yang sudah divalidasi untuk permukaan gelap (bukan sekadar dibalik).
// Bentuk node menjadi penanda kedua, jadi identitas tidak hanya bergantung pada warna.
import { tema } from './tema.js'

const BENTUK = {
  Lagu: { bentuk: 'round-rectangle', nama: 'Lagu' },
  Rekaman: { bentuk: 'ellipse', nama: 'Rekaman' },
  Musisi: { bentuk: 'ellipse', nama: 'Musisi' },
  Label: { bentuk: 'hexagon', nama: 'Label' },
  Pengguna: { bentuk: 'round-diamond', nama: 'Tempat usaha' },
  LMK: { bentuk: 'round-triangle', nama: 'LMK' },
  Lisensi: { bentuk: 'round-tag', nama: 'Lisensi' },
  Sengketa: { bentuk: 'star', nama: 'Sengketa' },
  Penerbit: { bentuk: 'barrel', nama: 'Penerbit' },
  Daerah: { bentuk: 'round-octagon', nama: 'Daerah' },
}

const PALET = {
  light: {
    Lagu: '#257de0', Rekaman: '#f47230', Musisi: '#00b894', Label: '#f2a600', Pengguna: '#ee7fac',
    LMK: '#008a17', Lisensi: '#6a4ce2', Sengketa: '#ec4647', Penerbit: '#6b6e75', Daerah: '#a8a29e',
  },
  dark: {
    Lagu: '#338ced', Rekaman: '#e76624', Musisi: '#00a888', Label: '#d28e05', Pengguna: '#e24d8b',
    LMK: '#0aac23', Lisensi: '#9887ef', Sengketa: '#eb6263', Penerbit: '#8b8e95', Daerah: '#8a847f',
  },
}

const SERI = {
  light: ['#257de0', '#f47230', '#00b894'],
  dark: ['#338ced', '#e76624', '#00a888'],
}

// Dibaca di dalam render/computed → otomatis ikut berganti saat tema berubah.
export const gayaLabel = (label) => ({
  warna: PALET[tema.mode][label] ?? '#8b8e95',
  bentuk: BENTUK[label]?.bentuk ?? 'ellipse',
  nama: BENTUK[label]?.nama ?? label,
})

// Seri bulan untuk grafik kolom (3 slot pertama lolos validasi semua-pasangan di kedua mode).
export const warnaSeri = () => SERI[tema.mode]

// Ambil nilai variabel warna UI saat ini (untuk Cytoscape yang menggambar di canvas).
export const warnaCss = (nama) =>
  getComputedStyle(document.documentElement).getPropertyValue(`--color-${nama}`).trim() || '#888888'
