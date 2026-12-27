// Format angka, tanggal, dan label status untuk tampilan bahasa Indonesia.
const fmtId = new Intl.NumberFormat('id-ID')
const NAMA_BULAN = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember']

export const BULAN_ACUAN = '2026-11'
export const TANGGAL_ACUAN = '2026-12-05'

export const fmtAngka = (n) => (n == null || n === '' ? '—' : fmtId.format(n))
export const fmtRupiah = (n) => (n == null ? '—' : 'Rp' + fmtId.format(Math.round(n)))
export const fmtUsd = (n) => '$' + Number(n ?? 0).toFixed(4).replace('.', ',')
export const fmtDesimal = (n, d = 3) =>
  n == null ? '—' : new Intl.NumberFormat('id-ID', { minimumFractionDigits: d, maximumFractionDigits: d }).format(n)
export const fmtPersen = (n) => (n == null ? '—' : Math.round(n * 100) + '%')
export const fmtRingkas = (n) =>
  n == null ? '—' : new Intl.NumberFormat('id-ID', { notation: 'compact', maximumFractionDigits: 1 }).format(n)

export function fmtBulan(b, pendek = false) {
  if (!b) return '—'
  const [y, m] = String(b).split('-')
  const nama = NAMA_BULAN[Number(m) - 1] ?? m
  return pendek ? `${nama.slice(0, 3)} ${y}` : `${nama} ${y}`
}

export function fmtTanggal(t) {
  if (!t) return '—'
  const [y, m, d] = String(t).split('-')
  return `${Number(d)} ${NAMA_BULAN[Number(m) - 1]?.slice(0, 3)} ${y}`
}

export function fmtToken(n) {
  if (n == null) return '—'
  return n >= 1000 ? (n / 1000).toFixed(1).replace('.', ',') + 'rb' : String(n)
}

// nada: baik | peringatan | kritis | netral | info  → dipetakan ke warna status + ikon di <Lencana>
export const STATUS_LISENSI = {
  aktif:         { teks: 'Aktif', nada: 'baik' },
  kedaluwarsa:   { teks: 'Kedaluwarsa', nada: 'peringatan' },
  dicabut:       { teks: 'Dicabut', nada: 'kritis' },
  tanpa_lisensi: { teks: 'Tanpa lisensi', nada: 'kritis' },
  tidak_perlu:   { teks: 'Tidak perlu', nada: 'netral' },
}

export const STATUS_HAK = {
  berpencipta: { teks: 'Berpencipta', nada: 'info' },
  ekspresi_budaya_tradisional: { teks: 'Ekspresi budaya tradisional', nada: 'netral' },
}

export const STATUS_DANA = {
  tersalurkan: { teks: 'Tersalurkan', nada: 'baik' },
  terutang: { teks: 'Terutang', nada: 'peringatan' },
  potensi: { teks: 'Potensi (tanpa lisensi)', nada: 'kritis' },
}

export const JENIS_HAK = { hak_cipta: 'Hak cipta', hak_terkait: 'Hak terkait' }
export const PERAN = { pencipta: 'Pencipta', penerbit: 'Penerbit', pelaku: 'Pelaku', produser: 'Produser' }
export const JENIS_REKAMAN = { asli: 'Asli', cover: 'Cover', sampling: 'Sampling' }
export const KATEGORI_LAGU = { populer: 'Populer', nasional: 'Nasional', daerah: 'Daerah' }
export const JENIS_TEMPAT = {
  kafe: 'Kafe', restoran: 'Restoran', hotel: 'Hotel', karaoke: 'Karaoke', pusat_perbelanjaan: 'Pusat belanja',
}

export const kapital = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s)
