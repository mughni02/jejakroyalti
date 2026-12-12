// Pengurai CSV kecil (mendukung kolom berkutip, koma & baris baru di dalam kutip).
export function uraiCsv(teks) {
  const baris = []
  let kini = []
  let sel = ''
  let kutip = false
  for (let i = 0; i < teks.length; i++) {
    const c = teks[i]
    if (kutip) {
      if (c === '"') {
        if (teks[i + 1] === '"') {
          sel += '"'
          i++
        } else kutip = false
      } else sel += c
    } else if (c === '"') kutip = true
    else if (c === ',') {
      kini.push(sel)
      sel = ''
    } else if (c === '\n' || c === '\r') {
      if (c === '\r' && teks[i + 1] === '\n') i++
      kini.push(sel)
      sel = ''
      if (kini.length > 1 || kini[0] !== '') baris.push(kini)
      kini = []
    } else sel += c
  }
  if (sel !== '' || kini.length) {
    kini.push(sel)
    baris.push(kini)
  }
  const [kepala, ...isi] = baris
  const kunci = kepala.map((k) => k.replace(/^﻿/, '').trim())
  return isi.map((b) => Object.fromEntries(kunci.map((k, j) => [k, b[j] ?? ''])))
}
