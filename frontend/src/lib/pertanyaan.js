// Tiga pertanyaan uji (teks persis RANCANGAN §13) + contoh lain untuk demo.
export const PERTANYAAN_UJI = [
  {
    kode: 'Q1',
    judul: 'Cover Bengawan Solo',
    ringkas: 'Berapa cover-nya, dan mana yang belum berlisensi aktif?',
    teks: 'Lagu Bengawan Solo sudah dicover berapa kali, termasuk cover dari cover? Cover mana yang belum punya lisensi aktif, dan berapa kali cover itu diputar di tempat usaha Pekanbaru pada November 2026?',
    operasi: ['variable-length', 'filter lisensi', 'agregasi'],
  },
  {
    kode: 'Q2',
    judul: 'Royalti Kopi Kampus',
    ringkas: 'Siapa pemegang haknya, dan berapa bagian masing-masing?',
    teks: 'Kopi Kampus Tuah Madani banyak memutar lagu pada November 2026. Siapa saja pemegang hak (pencipta, penyanyi, label) yang berhak atas royaltinya, berapa estimasi bagian masing-masing, dan lewat LMK mana disalurkan?',
    operasi: ['multi-hop', 'aturan royalti', 'agregasi'],
  },
  {
    kode: 'Q3',
    judul: 'Karya bersengketa',
    ringkas: 'Siapa penciptanya yang paling berpengaruh di jaringan?',
    teks: 'Di antara pencipta yang karyanya pernah dilaporkan dalam sengketa, siapa yang paling berpengaruh di jaringan kolaborasi dan di komunitas mana ia berada? Apa keluhan utama dalam laporan-laporan sengketa itu, dan lewat jalur siapa label Rekam Teduh Records bisa menghubunginya paling cepat?',
    operasi: ['GDS', 'shortest path', 'rangkuman teks'],
  },
]

export const CONTOH_LAIN = [
  'Lagu apa yang paling banyak dicover?',
  'Apakah lisensi Kopi Serai Payung Sekaki masih aktif?',
  'Siapa pencipta lagu Sephia dan lewat LMK mana royaltinya disalurkan?',
  'Tempat usaha mana yang paling sering memutar lagu pada Oktober 2026?',
]

// Judul pendek untuk daftar dan baris judul: nama pertanyaan uji, atau teksnya sendiri
export const judulTanya = (teks) => PERTANYAAN_UJI.find((q) => q.teks === teks)?.judul ?? teks
