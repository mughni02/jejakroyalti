// Node graf → halaman yang membahasnya. Dipakai GrafView saat node diklik.
//   Lagu    → Jelajah Lagu            Musisi → Jalur Kolaborasi (sebagai tujuan)
//   Rekaman → Jelajah Lagu lagunya    Label  → Jalur Kolaborasi (sebagai asal)
// Label lain (LMK, lisensi, tempat usaha, …) tidak punya halaman sendiri: hanya tampil keterangannya.
import { api } from '../api/klien.js'

const HALAMAN = { Lagu: 'Jelajah Lagu', Rekaman: 'Jelajah Lagu', Musisi: 'Jalur Kolaborasi', Label: 'Jalur Kolaborasi' }
export const halamanNode = (node) => HALAMAN[node?.label] ?? null

let daftarRekaman = null

export async function tujuanNode(node) {
  const id = String(node.id)
  if (node.label === 'Lagu') return { name: 'lagu', params: { id } }
  if (node.label === 'Musisi') return { name: 'jalur', query: { ke: id } }
  if (node.label === 'Label') return { name: 'jalur', query: { dari: id } }
  if (node.label === 'Rekaman') {
    let r = daftarRekaman?.find((x) => x.rekaman_id === id)
    if (!r) {
      daftarRekaman = await api.get('/rekaman', { limit: 500 })
      r = daftarRekaman.find((x) => x.rekaman_id === id)
    }
    return r?.lagu_id ? { name: 'lagu', params: { id: r.lagu_id }, query: { rekaman: id } } : null
  }
  return null
}
