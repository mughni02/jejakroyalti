// "Database" mode contoh: memuat CSV data/final ke memori lalu menjawab query
// dengan logika yang sama seperti rancangan (RANCANGAN §3, §6, §9, §10).
// Hanya untuk pengembangan UI tanpa backend; sumber kebenaran tetap Neo4j.
import { uraiCsv } from './csv.js'

const BERKAS = import.meta.glob('../../../../data/final/*.csv', { query: '?raw', import: 'default' })
export const BULAN_ACUAN = '2026-11'

let db = null
export async function ambilDb() {
  if (db) return db
  const t = {}
  for (const [jalur, muat] of Object.entries(BERKAS)) {
    t[jalur.split('/').pop().replace('.csv', '')] = uraiCsv(await muat())
  }
  if (!t.lagu) throw new Error('Mode contoh butuh folder data/final (CSV) di sebelah folder frontend.')
  db = bangun(t)
  return db
}

// ---------------------------------------------------------------- bangun indeks
const angka = (v) => (v === '' || v == null ? null : Number(v))
const kosongNull = (v) => (v === '' ? null : v)
const peta = (arr, kunci, ubah = (x) => x) => new Map(arr.map((x) => [x[kunci], ubah({ ...x })]))
function tambah(map, k, v) {
  let a = map.get(k)
  if (!a) map.set(k, (a = []))
  a.push(v)
}

function bangun(t) {
  const d = {
    lagu: peta(t.lagu, 'lagu_id', (r) => ({ ...r, tahun: angka(r.tahun) })),
    musisi: peta(t.musisi, 'musisi_id'),
    rekaman: peta(t.rekaman, 'rekaman_id', (r) => ({ ...r, gaya: kosongNull(r.gaya), tahun: angka(r.tahun) })),
    label: peta(t.label, 'label_id'),
    penerbit: peta(t.penerbit, 'penerbit_id'),
    lmk: peta(t.lmk, 'lmk_id'),
    pengguna: peta(t.pengguna, 'pengguna_id', (r) => ({ ...r, kapasitas: angka(r.kapasitas) })),
    lisensi: peta(t.lisensi, 'lisensi_id', (r) => ({ ...r, nilai_rp: angka(r.nilai_rp) })),
    sengketa: peta(t.sengketa, 'sengketa_id', (r) => ({ ...r, nilai_klaim_rp: angka(r.nilai_klaim_rp) })),
    daerah: peta(t.daerah, 'daerah_id'),
    rekLagu: new Map(),
    laguRek: new Map(),
    cipta: new Map(),
    bawa: new Map(),
    rilis: new Map(),
    terbit: new Map(),
    coverDari: new Map(),
    samplingDari: new Map(),
    band: new Map(),
    anggotaLmk: new Map(),
    pegang: new Map(),
    izin: new Map(),
    izinLisensi: new Map(),
    atas: new Map(),
    terbitOleh: new Map(),
    putar: [],
    lapor: new Map(),
    terkait: new Map(),
    asalDaerah: new Map(),
    versi: 0,
  }
  for (const r of t.rel_merekam) {
    d.rekLagu.set(r.rekaman_id, r.lagu_id)
    tambah(d.laguRek, r.lagu_id, r.rekaman_id)
  }
  for (const r of t.rel_menciptakan) tambah(d.cipta, r.lagu_id, { musisi_id: r.musisi_id, peran: r.peran, porsi: angka(r.porsi) })
  for (const r of t.rel_membawakan) tambah(d.bawa, r.rekaman_id, r.musisi_id)
  for (const r of t.rel_merilis) tambah(d.rilis, r.rekaman_id, r.label_id)
  for (const r of t.rel_menerbitkan) tambah(d.terbit, r.lagu_id, r.penerbit_id)
  for (const r of t.rel_cover_dari) d.coverDari.set(r.rekaman_id, r.asal_id)
  for (const r of t.rel_sampling_dari) d.samplingDari.set(r.rekaman_id, { asal: r.asal_id, detik: angka(r.detik) })
  for (const r of t.rel_anggota_band) tambah(d.band, r.musisi_id, r.grup_id)
  for (const r of t.rel_anggota_lmk) tambah(d.anggotaLmk, r.pihak_id, r.lmk_id)
  for (const r of t.rel_memegang) d.pegang.set(r.lisensi_id, { id: r.pemegang_id, tipe: r.pemegang_tipe })
  for (const r of t.rel_mengizinkan) {
    tambah(d.izin, r.rekaman_id, r.lisensi_id)
    tambah(d.izinLisensi, r.lisensi_id, r.rekaman_id)
  }
  for (const r of t.rel_atas) d.atas.set(r.lisensi_id, r.lagu_id)
  for (const r of t.rel_diterbitkan_oleh) d.terbitOleh.set(r.lisensi_id, r.lmk_id)
  for (const r of t.rel_memutar) d.putar.push({ ...r, jumlah: angka(r.jumlah), sumber: 'sintetis' })
  for (const r of t.rel_melaporkan) d.lapor.set(r.sengketa_id, r.lmk_id)
  for (const r of t.rel_terkait) tambah(d.terkait, r.sengketa_id, { id: r.target_id, tipe: r.target_tipe })
  for (const r of t.rel_berasal_dari) d.asalDaerah.set(r.lagu_id, r.daerah_id)
  return d
}

// ---------------------------------------------------------------- bantuan umum
const banding = (a, b) => String(a).localeCompare(String(b), 'id')
const cocok = (teks, q) => !q || String(teks ?? '').toLowerCase().includes(q.toLowerCase())
export const namaPelaku = (d, rid) => (d.bawa.get(rid) ?? []).map((m) => d.musisi.get(m)?.nama).filter(Boolean)
export const namaLabel = (d, rid) => (d.rilis.get(rid) ?? []).map((l) => d.label.get(l)?.nama).filter(Boolean)
const asalDari = (d, rid) => d.coverDari.get(rid) ?? d.samplingDari.get(rid)?.asal ?? null
// LMK penyalur sesuai peran: pencipta/penerbit → hak_cipta, pelaku → hak_terkait_pelaku, label → hak_terkait_produser.
// Satu pihak bisa anggota 2 LMK (mis. pencipta sekaligus penyanyi), jadi jenis LMK wajib dicocokkan.
export function infoLmk(d, pihakId, jenis) {
  const id = (d.anggotaLmk.get(pihakId) ?? []).find((k) => d.lmk.get(k)?.jenis === jenis)
  return id ? { lmk_id: id, nama: d.lmk.get(id)?.nama } : null
}
export function namaPihak(d, id) {
  return d.pengguna.get(id)?.nama ?? d.label.get(id)?.nama ?? d.musisi.get(id)?.nama ?? d.penerbit.get(id)?.nama ?? id
}

function indeksPutar(d) {
  if (d._putar?.versi === d.versi) return d._putar.perRek
  const perRek = new Map()
  for (const p of d.putar) {
    let x = perRek.get(p.rekaman_id)
    if (!x) perRek.set(p.rekaman_id, (x = { total: 0, bulan: {} }))
    x.total += p.jumlah
    x.bulan[p.bulan] = (x.bulan[p.bulan] ?? 0) + p.jumlah
  }
  d._putar = { versi: d.versi, perRek }
  return perRek
}

// Status lisensi sebuah rekaman (aturan RANCANGAN §3: pelanggaran hanya untuk lagu berpencipta).
export function statusLisensi(d, rid) {
  const r = d.rekaman.get(rid)
  if (!r || r.jenis === 'asli') return { status: 'tidak_perlu', no: null }
  let laguId = d.rekLagu.get(rid)
  if (r.jenis === 'sampling') {
    const s = d.samplingDari.get(rid)
    if (s) laguId = d.rekLagu.get(s.asal)
  }
  if (d.lagu.get(laguId)?.status_hak === 'ekspresi_budaya_tradisional') return { status: 'tidak_perlu', no: null }
  const perlu = r.jenis === 'sampling' ? 'sampling' : 'cover'
  const daftar = (d.izin.get(rid) ?? []).map((id) => d.lisensi.get(id)).filter((l) => l && l.jenis === perlu)
  const aktif = daftar.find((l) => l.status === 'aktif')
  if (aktif) return { status: 'aktif', no: aktif.no_lisensi }
  if (daftar.length) {
    const l = daftar[daftar.length - 1]
    return { status: l.status, no: l.no_lisensi }
  }
  return { status: 'tanpa_lisensi', no: null }
}
const bermasalah = (s) => s === 'tanpa_lisensi' || s === 'kedaluwarsa' || s === 'dicabut'

// ---------------------------------------------------------------- daftar
export function daftarLagu(d, { cari, limit = 30 }) {
  return [...d.lagu.values()]
    .filter((l) => cocok(l.judul, cari))
    .sort((a, b) => banding(a.judul, b.judul))
    .slice(0, Number(limit))
    .map((l) => {
      const rek = d.laguRek.get(l.lagu_id) ?? []
      return {
        lagu_id: l.lagu_id,
        judul: l.judul,
        genre: l.genre,
        tahun: l.tahun,
        kategori: l.kategori,
        status_hak: l.status_hak,
        jumlah_rekaman: rek.length,
        jumlah_cover: rek.filter((r) => d.rekaman.get(r)?.jenis === 'cover').length,
      }
    })
}

export const daftarMusisi = (d, { cari, limit = 20 }) =>
  [...d.musisi.values()]
    .filter((m) => cocok(m.nama, cari))
    .sort((a, b) => banding(a.nama, b.nama))
    .slice(0, Number(limit))
    .map(({ musisi_id, nama, tipe }) => ({ musisi_id, nama, tipe }))

export const daftarLabel = (d) =>
  [...d.label.values()].sort((a, b) => banding(a.nama, b.nama)).map(({ label_id, nama }) => ({ label_id, nama }))

export const daftarLmk = (d) => [...d.lmk.values()].map(({ lmk_id, nama, jenis }) => ({ lmk_id, nama, jenis }))

export const daftarPengguna = (d, { cari, limit = 20 }) =>
  [...d.pengguna.values()]
    .filter((p) => cocok(p.nama, cari))
    .sort((a, b) => banding(a.nama, b.nama))
    .slice(0, Number(limit))
    .map(({ pengguna_id, nama, jenis, kecamatan, kota }) => ({ pengguna_id, nama, jenis, kecamatan, kota }))

export function daftarRekaman(d, { cari, jenis, limit = 20 }) {
  return [...d.rekaman.values()]
    .filter((r) => (!jenis || r.jenis === jenis) && (cocok(r.judul, cari) || namaPelaku(d, r.rekaman_id).some((n) => cocok(n, cari))))
    .sort((a, b) => banding(a.judul, b.judul))
    .slice(0, Number(limit))
    .map((r) => ({
      rekaman_id: r.rekaman_id,
      judul: r.judul,
      jenis: r.jenis,
      tahun: r.tahun,
      lagu_id: d.rekLagu.get(r.rekaman_id) ?? null,
      lagu_judul: d.lagu.get(d.rekLagu.get(r.rekaman_id))?.judul ?? null,
      pelaku: namaPelaku(d, r.rekaman_id),
    }))
}

function objekLisensi(d, l) {
  const rek = d.izinLisensi.get(l.lisensi_id)?.[0]
  if (rek) return d.rekaman.get(rek)?.judul ?? rek
  const lagu = d.atas.get(l.lisensi_id)
  if (lagu) return d.lagu.get(lagu)?.judul ?? lagu
  return l.jenis === 'pengumuman' ? 'Lisensi pengumuman (blanket)' : '—'
}

export function daftarLisensi(d, { cari, jenis, status, limit = 30 }) {
  return [...d.lisensi.values()]
    .map((l) => ({
      ...l,
      pemegang: d.pegang.get(l.lisensi_id) ? namaPihak(d, d.pegang.get(l.lisensi_id).id) : null,
      objek: objekLisensi(d, l),
    }))
    .filter(
      (l) =>
        (!jenis || l.jenis === jenis) &&
        (!status || l.status === status) &&
        (cocok(l.no_lisensi, cari) || cocok(l.pemegang, cari) || cocok(l.objek, cari)),
    )
    .slice(0, Number(limit))
}

// ---------------------------------------------------------------- lagu
export function detailLagu(d, id) {
  const l = d.lagu.get(id)
  if (!l) return null
  const daerahId = d.asalDaerah.get(id)
  return {
    ...l,
    daerah: daerahId ? { daerah_id: daerahId, nama: d.daerah.get(daerahId)?.nama } : null,
    pencipta: (d.cipta.get(id) ?? []).map((c) => ({ ...c, nama: d.musisi.get(c.musisi_id)?.nama })),
    penerbit: (d.terbit.get(id) ?? []).map((p) => ({ penerbit_id: p, nama: d.penerbit.get(p)?.nama })),
  }
}

export function turunanLagu(d, laguId) {
  const lagu = d.lagu.get(laguId)
  if (!lagu) return null
  const milik = d.laguRek.get(laguId) ?? []
  const set = new Set(milik)
  const sampling = [...d.samplingDari].filter(([, s]) => set.has(s.asal)).map(([rid]) => rid)
  const semua = [...milik, ...sampling]
  const semuaSet = new Set(semua)
  const gen = new Map()
  const hitungGen = (rid, dalam = 0) => {
    if (gen.has(rid)) return gen.get(rid)
    let g = 0
    if (d.rekaman.get(rid)?.jenis !== 'asli') {
      const a = asalDari(d, rid)
      g = a && semuaSet.has(a) && dalam < 10 ? hitungGen(a, dalam + 1) + 1 : 1
    }
    gen.set(rid, g)
    return g
  }
  const perRek = indeksPutar(d)
  const rekaman = semua
    .map((rid) => {
      const r = d.rekaman.get(rid)
      const a = asalDari(d, rid)
      const st = statusLisensi(d, rid)
      const p = perRek.get(rid)
      return {
        rekaman_id: rid,
        judul: r.judul,
        jenis: r.jenis,
        gaya: r.gaya,
        tahun: r.tahun,
        generasi: hitungGen(rid),
        asal_id: a && semuaSet.has(a) ? a : null,
        asal_judul: a && semuaSet.has(a) ? d.rekaman.get(a)?.judul ?? null : null,
        lagu_judul: d.lagu.get(d.rekLagu.get(rid))?.judul ?? null,
        pelaku: namaPelaku(d, rid),
        label: namaLabel(d, rid),
        status_lisensi: st.status,
        no_lisensi: st.no,
        putar_total: p?.total ?? 0,
        putar_bulan_ini: p?.bulan[BULAN_ACUAN] ?? 0,
      }
    })
    .sort((x, y) => x.generasi - y.generasi || banding(x.judul, y.judul))

  const hitung = (j) => rekaman.filter((r) => r.jenis === j).length
  const ringkasan = {
    jumlah_rekaman: rekaman.length,
    asli: hitung('asli'),
    cover: hitung('cover'),
    sampling: hitung('sampling'),
    generasi_terdalam: Math.max(0, ...rekaman.map((r) => r.generasi)),
    tanpa_lisensi_aktif: rekaman.filter((r) => bermasalah(r.status_lisensi)).length,
  }
  const nodes = [
    { id: laguId, label: 'Lagu', nama: lagu.judul, tanda: 'akar' },
    ...rekaman.map((r) => ({
      id: r.rekaman_id,
      label: 'Rekaman',
      nama: r.judul,
      sub: r.pelaku.join(', ') || null,
      jenis: r.jenis,
      tanda: bermasalah(r.status_lisensi) ? 'pelanggaran' : undefined,
      generasi: r.generasi,
      lisensi: r.status_lisensi,
    })),
  ]
  const edges = rekaman.map((r) =>
    r.asal_id
      ? { source: r.rekaman_id, target: r.asal_id, tipe: r.jenis === 'sampling' ? 'SAMPLING_DARI' : 'COVER_DARI' }
      : { source: r.rekaman_id, target: laguId, tipe: 'MEREKAM' },
  )
  return { ringkasan, rekaman, elements: { nodes, edges } }
}

export function pemegangHak(d, laguId) {
  const lagu = d.lagu.get(laguId)
  if (!lagu) return null
  const hasil = []
  if (lagu.status_hak === 'ekspresi_budaya_tradisional') {
    hasil.push({
      pihak_id: 'NEGARA',
      nama: 'Negara (ekspresi budaya tradisional)',
      tipe: 'Negara',
      peran: 'pencipta',
      jenis_hak: 'hak_cipta',
      keterangan: 'UU 28/2014 Pasal 38 · dikelola LMKN',
      jumlah_rekaman: 0,
      lmk: { lmk_id: 'LMK-01', nama: d.lmk.get('LMK-01')?.nama },
    })
  }
  for (const c of d.cipta.get(laguId) ?? []) {
    hasil.push({
      pihak_id: c.musisi_id,
      nama: d.musisi.get(c.musisi_id)?.nama,
      tipe: 'Musisi',
      peran: 'pencipta',
      jenis_hak: 'hak_cipta',
      keterangan: `${c.peran} · porsi ${Math.round((c.porsi ?? 0) * 100)}%`,
      jumlah_rekaman: 0,
      lmk: infoLmk(d, c.musisi_id, 'hak_cipta'),
    })
  }
  for (const p of d.terbit.get(laguId) ?? []) {
    hasil.push({
      pihak_id: p,
      nama: d.penerbit.get(p)?.nama,
      tipe: 'Penerbit',
      peran: 'penerbit',
      jenis_hak: 'hak_cipta',
      keterangan: 'pengelola hak cipta',
      jumlah_rekaman: 0,
      lmk: infoLmk(d, p, 'hak_cipta'),
    })
  }
  const pelaku = new Map()
  const produser = new Map()
  for (const rid of d.laguRek.get(laguId) ?? []) {
    for (const m of d.bawa.get(rid) ?? []) pelaku.set(m, (pelaku.get(m) ?? 0) + 1)
    for (const l of d.rilis.get(rid) ?? []) produser.set(l, (produser.get(l) ?? 0) + 1)
  }
  const urut = (m) => [...m].sort((a, b) => b[1] - a[1])
  for (const [m, n] of urut(pelaku)) {
    hasil.push({
      pihak_id: m,
      nama: d.musisi.get(m)?.nama,
      tipe: 'Musisi',
      peran: 'pelaku',
      jenis_hak: 'hak_terkait',
      keterangan: `membawakan ${n} rekaman`,
      jumlah_rekaman: n,
      lmk: infoLmk(d, m, 'hak_terkait_pelaku'),
    })
  }
  for (const [l, n] of urut(produser)) {
    hasil.push({
      pihak_id: l,
      nama: d.label.get(l)?.nama,
      tipe: 'Label',
      peran: 'produser',
      jenis_hak: 'hak_terkait',
      keterangan: `merilis ${n} rekaman`,
      jumlah_rekaman: n,
      lmk: infoLmk(d, l, 'hak_terkait_produser'),
    })
  }
  return hasil
}

// ---------------------------------------------------------------- jalur terpendek
function tetanggaJalur(d) {
  if (d._adj?.versi === d.versi) return d._adj.peta
  const p = new Map()
  const sambung = (a, b, tipe) => {
    tambah(p, a, { ke: b, tipe, arah: 'maju' })
    tambah(p, b, { ke: a, tipe, arah: 'mundur' })
  }
  for (const [rid, ls] of d.rilis) for (const l of ls) sambung(l, rid, 'MERILIS')
  for (const [rid, ms] of d.bawa) for (const m of ms) sambung(m, rid, 'MEMBAWAKAN')
  for (const [rid, lid] of d.rekLagu) sambung(rid, lid, 'MEREKAM')
  for (const [lid, cs] of d.cipta) for (const c of cs) sambung(c.musisi_id, lid, 'MENCIPTAKAN')
  for (const [m, gs] of d.band) for (const g of gs) sambung(m, g, 'ANGGOTA_DARI')
  d._adj = { versi: d.versi, peta: p }
  return p
}

export function infoNode(d, id) {
  if (d.label.has(id)) return { id, label: 'Label', nama: d.label.get(id).nama }
  if (d.musisi.has(id)) return { id, label: 'Musisi', nama: d.musisi.get(id).nama }
  if (d.rekaman.has(id)) return { id, label: 'Rekaman', nama: d.rekaman.get(id).judul }
  if (d.lagu.has(id)) return { id, label: 'Lagu', nama: d.lagu.get(id).judul }
  return { id, label: 'Lainnya', nama: id }
}

export function jalurTerpendek(d, dari, ke, maks = 10) {
  const adj = tetanggaJalur(d)
  const sebelum = new Map([[dari, null]])
  let lapis = [dari]
  for (let h = 0; h < maks && lapis.length && !sebelum.has(ke); h++) {
    const berikut = []
    for (const v of lapis) {
      for (const e of adj.get(v) ?? []) {
        if (sebelum.has(e.ke)) continue
        sebelum.set(e.ke, { dari: v, tipe: e.tipe, arah: e.arah })
        berikut.push(e.ke)
      }
    }
    lapis = berikut
  }
  if (!sebelum.has(ke) || dari === ke) return { ditemukan: false, panjang: 0, langkah: [], elements: { nodes: [], edges: [] } }
  const langkah = []
  for (let v = ke; sebelum.get(v); v = sebelum.get(v).dari) {
    const s = sebelum.get(v)
    langkah.unshift({ dari: infoNode(d, s.dari), tipe: s.tipe, arah: s.arah, ke: infoNode(d, v) })
  }
  const nodes = [langkah[0].dari, ...langkah.map((l) => l.ke)].map((n, i, a) => ({
    ...n,
    tanda: i === 0 ? 'asal' : i === a.length - 1 ? 'tujuan' : undefined,
  }))
  const edges = langkah.map((l) =>
    l.arah === 'maju'
      ? { source: l.dari.id, target: l.ke.id, tipe: l.tipe }
      : { source: l.ke.id, target: l.dari.id, tipe: l.tipe },
  )
  return { ditemukan: true, panjang: langkah.length, langkah, elements: { nodes, edges } }
}

// ---------------------------------------------------------------- GDS tiruan (RANCANGAN §10)
export function analitik(d) {
  if (d._gds?.versi === d.versi) return d._gds
  const bobot = new Map()
  const pasang = (a, b) => {
    if (!a || !b || a === b) return
    const k = a < b ? `${a}|${b}` : `${b}|${a}`
    bobot.set(k, (bobot.get(k) ?? 0) + 1)
  }
  const genreMusisi = new Map()
  for (const [lid, lagu] of d.lagu) {
    const peserta = new Set((d.cipta.get(lid) ?? []).map((c) => c.musisi_id))
    for (const rid of d.laguRek.get(lid) ?? []) for (const m of d.bawa.get(rid) ?? []) peserta.add(m)
    const arr = [...peserta]
    for (const m of arr) tambah(genreMusisi, m, lagu.genre)
    for (let i = 0; i < arr.length; i++) for (let j = i + 1; j < arr.length; j++) pasang(arr[i], arr[j])
  }
  for (const [m, gs] of d.band) for (const g of gs) pasang(m, g)

  const tg = new Map()
  for (const [k, w] of bobot) {
    const [a, b] = k.split('|')
    tambah(tg, a, [b, w])
    tambah(tg, b, [a, w])
  }
  const simpul = [...tg.keys()].sort()

  // PageRank berbobot (rumus GDS: (1-d) + d·Σ skor_j·w_ji/Σw_j), 20 iterasi
  const totalW = new Map(simpul.map((s) => [s, tg.get(s).reduce((a, [, w]) => a + w, 0)]))
  let pr = new Map(simpul.map((s) => [s, 0.15]))
  for (let it = 0; it < 20; it++) {
    const baru = new Map()
    for (const s of simpul) {
      let jumlah = 0
      for (const [t, w] of tg.get(s)) jumlah += (pr.get(t) * w) / totalW.get(t)
      baru.set(s, 0.15 + 0.85 * jumlah)
    }
    pr = baru
  }

  // Komunitas: propagasi label berbobot (pengganti Louvain di mode contoh)
  const lab = new Map(simpul.map((s) => [s, s]))
  for (let it = 0; it < 30; it++) {
    let ubah = false
    for (const s of simpul) {
      const skor = new Map()
      for (const [t, w] of tg.get(s)) skor.set(lab.get(t), (skor.get(lab.get(t)) ?? 0) + w)
      let terbaik = lab.get(s)
      let nilai = skor.get(terbaik) ?? -1
      for (const [l, v] of skor) if (v > nilai || (v === nilai && l < terbaik)) [terbaik, nilai] = [l, v]
      if (terbaik !== lab.get(s)) {
        lab.set(s, terbaik)
        ubah = true
      }
    }
    if (!ubah) break
  }
  const ukuran = new Map()
  for (const l of lab.values()) ukuran.set(l, (ukuran.get(l) ?? 0) + 1)
  const nomor = new Map([...ukuran].sort((a, b) => b[1] - a[1] || banding(a[0], b[0])).map(([l], i) => [l, i + 1]))
  const komunitas = new Map(simpul.map((s) => [s, nomor.get(lab.get(s))]))
  const genreKom = new Map()
  for (const k of new Set(komunitas.values())) {
    const hit = new Map()
    for (const s of simpul) if (komunitas.get(s) === k) for (const g of genreMusisi.get(s) ?? []) hit.set(g, (hit.get(g) ?? 0) + 1)
    genreKom.set(k, [...hit].sort((a, b) => b[1] - a[1])[0]?.[0] ?? '—')
  }

  // Betweenness (Brandes, tak berbobot, tak berarah → dibagi 2 seperti GDS)
  const bc = new Map(simpul.map((s) => [s, 0]))
  for (const s of simpul) {
    const S = []
    const P = new Map(simpul.map((v) => [v, []]))
    const sigma = new Map(simpul.map((v) => [v, 0]))
    const jarak = new Map(simpul.map((v) => [v, -1]))
    sigma.set(s, 1)
    jarak.set(s, 0)
    const Q = [s]
    for (let qi = 0; qi < Q.length; qi++) {
      const v = Q[qi]
      S.push(v)
      for (const [w] of tg.get(v)) {
        if (jarak.get(w) < 0) {
          jarak.set(w, jarak.get(v) + 1)
          Q.push(w)
        }
        if (jarak.get(w) === jarak.get(v) + 1) {
          sigma.set(w, sigma.get(w) + sigma.get(v))
          P.get(w).push(v)
        }
      }
    }
    const delta = new Map(simpul.map((v) => [v, 0]))
    while (S.length) {
      const w = S.pop()
      for (const v of P.get(w)) delta.set(v, delta.get(v) + (sigma.get(v) / sigma.get(w)) * (1 + delta.get(w)))
      if (w !== s) bc.set(w, bc.get(w) + delta.get(w))
    }
  }

  const baris = [...d.musisi.values()].map((m) => {
    const k = komunitas.get(m.musisi_id) ?? null
    return {
      musisi_id: m.musisi_id,
      nama: m.nama,
      tipe: m.tipe,
      pagerank: pr.get(m.musisi_id) ?? 0,
      betweenness: (bc.get(m.musisi_id) ?? 0) / 2,
      komunitas: k,
      komunitas_genre: k ? genreKom.get(k) : null,
    }
  })
  d._gds = { versi: d.versi, baris }
  return d._gds
}

// ---------------------------------------------------------------- statistik
export function statistikRingkasan(d) {
  const node = {
    Lagu: d.lagu.size,
    Musisi: d.musisi.size,
    Rekaman: d.rekaman.size,
    Label: d.label.size,
    Penerbit: d.penerbit.size,
    LMK: d.lmk.size,
    Pengguna: d.pengguna.size,
    Lisensi: d.lisensi.size,
    Sengketa: d.sengketa.size,
    Daerah: d.daerah.size,
  }
  const jml = (m) => [...m.values()].reduce((a, v) => a + (Array.isArray(v) ? v.length : 1), 0)
  const total_relasi =
    d.rekLagu.size + jml(d.cipta) + jml(d.bawa) + jml(d.rilis) + jml(d.terbit) + d.coverDari.size + d.samplingDari.size +
    jml(d.band) + jml(d.anggotaLmk) + d.pegang.size + jml(d.izin) + d.atas.size + d.terbitOleh.size + d.putar.length +
    d.lapor.size + jml(d.terkait) + d.asalDaerah.size
  const perBulan = new Map()
  for (const p of d.putar) perBulan.set(p.bulan, (perBulan.get(p.bulan) ?? 0) + p.jumlah)
  const lis = new Map()
  for (const l of d.lisensi.values()) {
    const k = `${l.jenis}|${l.status}`
    lis.set(k, (lis.get(k) ?? 0) + 1)
  }
  const sk = new Map()
  for (const s of d.sengketa.values()) sk.set(s.status, (sk.get(s.status) ?? 0) + 1)
  return {
    node,
    total_relasi,
    total_putar: d.putar.reduce((a, p) => a + p.jumlah, 0),
    putar_per_bulan: [...perBulan].sort().map(([bulan, jumlah]) => ({ bulan, jumlah })),
    lisensi_per_status: [...lis].map(([k, jumlah]) => {
      const [jenis, status] = k.split('|')
      return { jenis, status, jumlah }
    }),
    sengketa_per_status: [...sk].map(([status, jumlah]) => ({ status, jumlah })),
  }
}

export function coverTerbanyak(d, limit = 10) {
  return [...d.lagu.keys()]
    .map((id) => {
      const t = turunanLagu(d, id)
      return {
        lagu_id: id,
        judul: d.lagu.get(id).judul,
        status_hak: d.lagu.get(id).status_hak,
        jumlah_cover: t.ringkasan.cover,
        generasi_terdalam: t.ringkasan.generasi_terdalam,
      }
    })
    .sort((a, b) => b.jumlah_cover - a.jumlah_cover || banding(a.judul, b.judul))
    .slice(0, Number(limit))
}

export function pemutaranPerJenis(d) {
  const m = new Map()
  for (const p of d.putar) {
    const jenis = d.pengguna.get(p.pengguna_id)?.jenis ?? 'lainnya'
    const k = `${p.bulan}|${jenis}`
    m.set(k, (m.get(k) ?? 0) + p.jumlah)
  }
  return [...m].map(([k, jumlah]) => {
    const [bulan, jenis] = k.split('|')
    return { bulan, jenis, jumlah }
  })
}

export function lisensiBermasalah(d, limit = 50) {
  const perRek = indeksPutar(d)
  return [...d.rekaman.values()]
    .filter((r) => r.jenis !== 'asli')
    .map((r) => ({ r, st: statusLisensi(d, r.rekaman_id) }))
    .filter(({ st }) => bermasalah(st.status))
    .map(({ r, st }) => ({
      rekaman_id: r.rekaman_id,
      judul: r.judul,
      jenis: r.jenis,
      lagu_judul: d.lagu.get(d.rekLagu.get(r.rekaman_id))?.judul ?? null,
      pelaku: namaPelaku(d, r.rekaman_id),
      masalah: st.status,
      putar_total: perRek.get(r.rekaman_id)?.total ?? 0,
      putar_bulan_ini: perRek.get(r.rekaman_id)?.bulan[BULAN_ACUAN] ?? 0,
    }))
    .sort((a, b) => b.putar_bulan_ini - a.putar_bulan_ini || b.putar_total - a.putar_total)
    .slice(0, Number(limit))
}

export function detailPengguna(d, id) {
  const p = d.pengguna.get(id)
  if (!p) return null
  const lisensi = [...d.pegang]
    .filter(([, v]) => v.id === id)
    .map(([lid]) => d.lisensi.get(lid))
    .filter(Boolean)
  const perBulan = new Map()
  for (const x of d.putar) if (x.pengguna_id === id) perBulan.set(x.bulan, (perBulan.get(x.bulan) ?? 0) + x.jumlah)
  return { ...p, lisensi, putar_per_bulan: [...perBulan].sort().map(([bulan, jumlah]) => ({ bulan, jumlah })) }
}

// ---------------------------------------------------------------- tulis (data input UI)
const idBaru = (awalan) => `UI-${awalan}-${Date.now().toString(36).slice(-6).toUpperCase()}`
export const ubah = (d) => {
  d.versi++
}

export function tambahRekaman(d, b) {
  const id = idBaru('REK')
  d.rekaman.set(id, {
    rekaman_id: id,
    judul: b.judul,
    jenis: 'cover',
    gaya: b.gaya || null,
    tahun: b.tahun ? Number(b.tahun) : null,
    sumber: 'input_ui',
  })
  d.rekLagu.set(id, b.lagu_id)
  tambah(d.laguRek, b.lagu_id, id)
  d.coverDari.set(id, b.asal_rekaman_id)
  for (const m of b.pelaku_ids ?? []) tambah(d.bawa, id, m)
  if (b.label_id) tambah(d.rilis, id, b.label_id)
  ubah(d)
  return d.rekaman.get(id)
}

export function hapusRekaman(d, id) {
  d.laguRek.set(d.rekLagu.get(id), (d.laguRek.get(d.rekLagu.get(id)) ?? []).filter((r) => r !== id))
  d.rekLagu.delete(id)
  d.coverDari.delete(id)
  d.bawa.delete(id)
  d.rilis.delete(id)
  for (const l of d.izin.get(id) ?? []) d.izinLisensi.set(l, (d.izinLisensi.get(l) ?? []).filter((r) => r !== id))
  d.izin.delete(id)
  d.putar = d.putar.filter((p) => p.rekaman_id !== id)
  d.rekaman.delete(id)
  ubah(d)
}

export function tambahLisensi(d, b) {
  const id = idBaru('LIS')
  const l = {
    lisensi_id: id,
    no_lisensi: `UI/2026/${id.slice(-4)}`,
    jenis: b.jenis,
    berlaku_dari: b.berlaku_dari,
    berlaku_hingga: b.berlaku_hingga,
    status: 'aktif',
    nilai_rp: Number(b.nilai_rp) || 0,
    sumber: 'input_ui',
  }
  d.lisensi.set(id, l)
  d.pegang.set(id, { id: b.pemegang_id, tipe: b.pemegang_tipe })
  if (b.rekaman_id) {
    tambah(d.izin, b.rekaman_id, id)
    tambah(d.izinLisensi, id, b.rekaman_id)
  }
  const lagu = b.lagu_id ?? (b.rekaman_id ? d.rekLagu.get(b.rekaman_id) : null)
  if (lagu && b.jenis !== 'pengumuman') d.atas.set(id, lagu)
  d.terbitOleh.set(id, b.lmk_id)
  ubah(d)
  return l
}

export function hapusLisensi(d, id) {
  for (const r of d.izinLisensi.get(id) ?? []) d.izin.set(r, (d.izin.get(r) ?? []).filter((l) => l !== id))
  d.izinLisensi.delete(id)
  d.pegang.delete(id)
  d.atas.delete(id)
  d.terbitOleh.delete(id)
  d.lisensi.delete(id)
  ubah(d)
}

export function catatPemutaran(d, b) {
  let p = d.putar.find(
    (x) => x.sumber === 'input_ui' && x.pengguna_id === b.pengguna_id && x.rekaman_id === b.rekaman_id && x.bulan === b.bulan,
  )
  if (!p) {
    p = { pengguna_id: b.pengguna_id, rekaman_id: b.rekaman_id, bulan: b.bulan, jumlah: 0, sumber: 'input_ui' }
    d.putar.push(p)
  }
  p.jumlah += Number(b.jumlah)
  ubah(d)
  return p
}

export function hapusPemutaran(d, { pengguna_id, rekaman_id, bulan }) {
  const awal = d.putar.length
  d.putar = d.putar.filter(
    (x) => !(x.sumber === 'input_ui' && x.pengguna_id === pengguna_id && x.rekaman_id === rekaman_id && x.bulan === bulan),
  )
  ubah(d)
  return awal - d.putar.length
}

export function dataInputUi(d) {
  return {
    rekaman: [...d.rekaman.values()]
      .filter((r) => r.sumber === 'input_ui')
      .map((r) => ({ rekaman_id: r.rekaman_id, judul: r.judul, lagu_judul: d.lagu.get(d.rekLagu.get(r.rekaman_id))?.judul })),
    lisensi: [...d.lisensi.values()]
      .filter((l) => l.sumber === 'input_ui')
      .map(({ lisensi_id, no_lisensi, jenis, status }) => ({ lisensi_id, no_lisensi, jenis, status })),
    pemutaran: d.putar
      .filter((p) => p.sumber === 'input_ui')
      .map((p) => ({
        ...p,
        pengguna_nama: d.pengguna.get(p.pengguna_id)?.nama,
        rekaman_judul: d.rekaman.get(p.rekaman_id)?.judul,
      })),
  }
}
