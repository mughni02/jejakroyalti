// Klien API tunggal. Semua halaman memanggil backend lewat sini.
// Mode contoh (VITE_MOCK=true, `npm run dev:mock`) mengalihkan panggilan ke src/api/mock (data dari CSV).
export const MODE_CONTOH = import.meta.env.VITE_MOCK === 'true'

export class GalatApi extends Error {
  constructor(pesan, status = 0) {
    super(pesan)
    this.status = status
  }
}

let modulContoh = null

function pesanDari(data) {
  if (!data) return null
  if (typeof data.detail === 'string') return data.detail
  if (Array.isArray(data.detail)) {
    // format bawaan FastAPI untuk error validasi (422)
    return data.detail.map((d) => `${(d.loc || []).slice(1).join('.') || 'input'}: ${d.msg}`).join('; ')
  }
  return null
}

function bersihkan(params) {
  if (!params) return {}
  return Object.fromEntries(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== ''))
}

async function minta(metode, path, { params, body } = {}) {
  const p = bersihkan(params)
  if (MODE_CONTOH) {
    modulContoh ??= await import('./mock/index.js')
    return modulContoh.tangani(metode, path, p, body)
  }
  const qs = Object.keys(p).length ? '?' + new URLSearchParams(p) : ''
  let res
  try {
    res = await fetch('/api' + path + qs, {
      method: metode,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new GalatApi('Tidak bisa menghubungi backend. Pastikan backend berjalan di http://localhost:8000.', 0)
  }
  const teks = await res.text()
  let data = null
  try {
    data = teks ? JSON.parse(teks) : null
  } catch {
    data = null
  }
  if (!res.ok) {
    const bawaan =
      res.status === 502 || res.status === 504
        ? 'Backend tidak menjawab (502/504). Cek apakah backend dan Neo4j berjalan.'
        : `Server membalas status ${res.status}.`
    throw new GalatApi(pesanDari(data) || bawaan, res.status)
  }
  return data
}

export const api = {
  get: (path, params) => minta('GET', path, { params }),
  post: (path, body) => minta('POST', path, { body }),
  patch: (path, body) => minta('PATCH', path, { body }),
  hapus: (path, params) => minta('DELETE', path, { params }),
}
