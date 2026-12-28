// Pesan singkat yang muncul sebentar lalu hilang
import { reactive } from 'vue'

export const pesan = reactive({ teks: '', tampil: false })
let pewaktu = null

export function kabari(teks, lama = 4000) {
  pesan.teks = teks
  pesan.tampil = true
  clearTimeout(pewaktu)
  pewaktu = setTimeout(() => (pesan.tampil = false), lama)
}
export const tutupKabar = () => (pesan.tampil = false)
