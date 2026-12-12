import { ref, reactive } from 'vue'
import { api } from '../api/klien.js'

// Bungkus pemanggilan async: data, status memuat, dan pesan galat.
// Panggilan yang lebih lama dari panggilan terbaru diabaikan (hindari hasil "balapan").
export function useMuat(fungsi) {
  const data = ref(null)
  const memuat = ref(false)
  const galat = ref(null)
  let nomor = 0
  async function jalankan(...args) {
    const ini = ++nomor
    memuat.value = true
    galat.value = null
    try {
      const hasil = await fungsi(...args)
      if (ini === nomor) data.value = hasil
      return hasil
    } catch (e) {
      if (ini === nomor) galat.value = e?.message || String(e)
      return undefined
    } finally {
      if (ini === nomor) memuat.value = false
    }
  }
  return { data, memuat, galat, jalankan }
}

// Status sistem untuk sidebar (diambil sekali saat aplikasi dibuka).
export const kesehatan = reactive({ dimuat: false, data: null, galat: null })
export async function periksaKesehatan() {
  try {
    kesehatan.data = await api.get('/kesehatan')
    kesehatan.galat = null
  } catch (e) {
    kesehatan.data = null
    kesehatan.galat = e.message
  } finally {
    kesehatan.dimuat = true
  }
}
