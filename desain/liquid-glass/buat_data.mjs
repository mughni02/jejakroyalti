// Menyiapkan isi preview dari jawaban ASLI hasil evaluasi (tanpa memanggil LLM).
// Jalankan: node desain/liquid-glass/buat_data.mjs
import fs from 'node:fs'
import { createRequire } from 'node:module'
const minta = createRequire(new URL('../../frontend/package.json', import.meta.url))
const { marked } = await import('file:///' + minta.resolve('marked').replaceAll('\\', '/'))
const cytoscape = minta('cytoscape')

const akar = new URL('../../', import.meta.url)
const baca = (p) => fs.readFileSync(new URL(p, akar), 'utf8')
const csv = (nama) => {
  const [kepala, ...isi] = baca(`data/final/${nama}.csv`).trim().split(/\r?\n/)
  const kolom = kepala.split(',')
  return isi.map((b) => {
    const sel = b.match(/("([^"]|"")*"|[^,]*)(,|$)/g).map((x) => x.replace(/,$/, '').replace(/^"|"$/g, '').replaceAll('""', '"'))
    return Object.fromEntries(kolom.map((k, i) => [k, sel[i]]))
  })
}

const run = baca('eval/hasil/run_claude-haiku-5.5_20261227-2322.jsonl').trim().split('\n').map(JSON.parse)
const ambil = (id, n) => run.find((r) => r.id === id && r.run === n).respons

// Jawaban dipotong per bagian: Maksud, Langkah, Hasil, Catatan
function bagian(md) {
  const hasil = {}
  for (const b of md.split(/^### /m).slice(1)) {
    const i = b.indexOf('\n')
    const kunci = b.slice(0, i).trim().toLowerCase().split(' ')[0]
    hasil[kunci] = marked.parse(b.slice(i + 1).trim()).replaceAll('<table>', '<div class="gulir-tabel"><table>').replaceAll('</table>', '</table></div>')
  }
  return hasil
}

// Q1: pohon cover Bengawan Solo dari data/final (rantai COVER_DARI), plus status lisensi
function pohonBengawan() {
  const lagu = csv('lagu').find((l) => l.judul === 'Bengawan Solo')
  const rekaman = new Map(csv('rekaman').map((r) => [r.rekaman_id, r]))
  const milik = new Set(csv('rel_merekam').filter((r) => r.lagu_id === lagu.lagu_id).map((r) => r.rekaman_id))
  const induk = new Map(csv('rel_cover_dari').filter((r) => milik.has(r.rekaman_id)).map((r) => [r.rekaman_id, r.asal_id]))
  const lisensi = new Map(csv('lisensi').map((l) => [l.lisensi_id, l]))
  const berizin = new Set(csv('rel_mengizinkan').filter((r) => { const l = lisensi.get(r.lisensi_id); return l.jenis === 'cover' && l.status === 'aktif' }).map((r) => r.rekaman_id))
  const nodes = [...milik].filter((id) => induk.has(id) || rekaman.get(id).jenis === 'asli').map((id) => {
    const r = rekaman.get(id)
    return { id, label: 'Rekaman', nama: r.judul, jenis: r.jenis, tahun: r.tahun, masalah: r.jenis === 'cover' && !berizin.has(id) }
  })
  return { nodes, edges: [...induk].map(([a, b]) => ({ source: a, target: b, tipe: 'COVER_DARI' })) }
}

// Posisi 0..1, dihitung sekali di sini supaya preview ringan
function posisi(el) {
  const cy = cytoscape({ headless: true, styleEnabled: true, elements: [
    ...el.nodes.map((n) => ({ data: { id: n.id } })), ...el.edges.map((e, i) => ({ data: { id: 'e' + i, source: e.source, target: e.target } }))] })
  let acak = 7
  const asli = Math.random
  Math.random = () => ((acak = (acak * 16807) % 2147483647) / 2147483647)
  cy.layout({ name: 'cose', animate: false, boundingBox: { x1: 0, y1: 0, w: 1000, h: 700 }, nodeRepulsion: () => 90000, idealEdgeLength: () => 60, numIter: 3000, randomize: true }).run()
  Math.random = asli
  const p = cy.nodes().map((n) => n.position())
  const [x0, x1] = [Math.min(...p.map((q) => q.x)), Math.max(...p.map((q) => q.x))]
  const [y0, y1] = [Math.min(...p.map((q) => q.y)), Math.max(...p.map((q) => q.y))]
  cy.nodes().forEach((n, i) => {
    el.nodes[i].x = +((n.position('x') - x0) / (x1 - x0 || 1)).toFixed(3)
    el.nodes[i].y = +((n.position('y') - y0) / (y1 - y0 || 1)).toFixed(3)
  })
  cy.destroy()
  return el
}

// Q1: pohon ditata sendiri supaya turunan selalu tepat di bawah induknya, cabang terpanjang di tengah
function pohon(el) {
  const anak = (id) => el.edges.filter((e) => e.target === id).map((e) => e.source)
  const dalam = (id) => 1 + Math.max(0, ...anak(id).map(dalam))
  const akarPohon = el.nodes.find((n) => n.jenis === 'asli').id, tinggi = dalam(akarPohon) - 1
  const node = (id) => el.nodes.find((n) => n.id === id)
  const taruh = (id, x, y, lebar) => {
    Object.assign(node(id), { x: +x.toFixed(3), y: +(y / tinggi).toFixed(3) })
    const a = anak(id).sort((p, q) => (node(p).tahun ?? '').localeCompare(node(q).tahun ?? ''))
    const terpanjang = a.reduce((m, q) => (dalam(q) > dalam(m) ? q : m), a[0])
    if (a.length > 1) { a.splice(a.indexOf(terpanjang), 1); a.splice(Math.floor(a.length / 2), 0, terpanjang) }
    a.forEach((q, i) => taruh(q, a.length === 1 ? x : x - lebar / 2 + (lebar * i) / (a.length - 1), y + 1, lebar / a.length))
  }
  taruh(akarPohon, 0.5, 0, 1)
  return el
}

// Q3: jalur 5 lompatan, ditata tangan berkelok supaya urutannya terbaca dari kiri ke kanan
function jalur(el) {
  const y = [0.86, 0.34, 0.8, 0.18, 0.66, 0.1]
  const urut = ['Rekam Teduh Records', 'Sempurna (Cover Akustik)', 'Sempurna', 'Andra Ramadhan', 'Separuh Nafas', 'Ahmad Dhani']
  el.nodes.sort((a, b) => urut.indexOf(a.nama) - urut.indexOf(b.nama)).forEach((n, i) => Object.assign(n, { x: i / 5, y: y[i] }))
  return el
}

const uji = [
  { kode: 'Q1', judul: 'Cover Bengawan Solo', ringkas: 'Berapa cover-nya, dan mana yang belum berlisensi aktif?', r: ambil('Q1', 1), graf: pohon(pohonBengawan()), gambar: 'pohon',
    teks: 'Lagu Bengawan Solo sudah dicover berapa kali, termasuk cover dari cover? Cover mana yang belum punya lisensi aktif, dan berapa kali cover itu diputar di tempat usaha Pekanbaru pada November 2026?',
    singkat: 'Ada 9 cover. Satu belum berlisensi aktif dan diputar 19 kali.' },
  { kode: 'Q2', judul: 'Royalti Kopi Kampus', ringkas: 'Siapa pemegang haknya, dan berapa bagian masing-masing?', r: ambil('Q2', 1), gambar: 'cose',
    teks: 'Kopi Kampus Tuah Madani banyak memutar lagu pada November 2026. Siapa saja pemegang hak (pencipta, penyanyi, label) yang berhak atas royaltinya, berapa estimasi bagian masing-masing, dan lewat LMK mana disalurkan?',
    singkat: 'Dana Rp275.000 terbagi ke 81 penerima lewat LMK.' },
  { kode: 'Q3', judul: 'Karya bersengketa', ringkas: 'Siapa penciptanya yang paling berpengaruh di jaringan?', r: ambil('Q3', 4), gambar: 'jalur',
    teks: 'Di antara pencipta yang karyanya pernah dilaporkan dalam sengketa, siapa yang paling berpengaruh di jaringan kolaborasi dan di komunitas mana ia berada? Apa keluhan utama dalam laporan-laporan sengketa itu, dan lewat jalur siapa label Rekam Teduh Records bisa menghubunginya paling cepat?',
    singkat: 'Ahmad Dhani, komunitas rock. Jalurnya 5 lompatan lewat Andra Ramadhan.' },
]
const data = uji.map(({ r, graf, ...u }) => ({
  ...u, bagian: bagian(r.jawaban),
  graf: graf ?? (u.gambar === 'jalur' ? jalur(r.elements) : posisi(r.elements)),
  langkah: r.langkah.map((l) => ({ no: l.no, alat: l.alat, ringkasan: l.ringkasan })),
  cypher: r.cypher.filter((c) => !c.includes('db.index.fulltext')).slice(0, 4),
  tabel: { kolom: r.tabel.kolom, baris: r.tabel.baris.slice(0, 40) },
  detik: r.durasi_detik, usd: r.biaya.usd, masuk: r.biaya.token_masuk, keluar: r.biaya.token_keluar, model: r.model.split('/').pop(),
}))
fs.writeFileSync(new URL('bersama/data.js', import.meta.url), '// Dibuat otomatis oleh buat_data.mjs dari hasil evaluasi. Jangan diedit manual.\nwindow.DATA = ' + JSON.stringify(data) + '\n')
for (const d of data) console.log(d.kode, Object.keys(d.bagian), 'node', d.graf.nodes.length, 'relasi', d.graf.edges.length, 'masalah', d.graf.nodes.filter((n) => n.masalah).map((n) => n.id), 'tabel', d.tabel.kolom.length, d.tabel.baris.length, 'cypher', d.cypher.length)
process.exit(0)
