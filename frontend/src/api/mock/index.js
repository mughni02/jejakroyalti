// Router mode contoh: meniru endpoint backend sesuai docs/KONTRAK_API.md.
import { GalatApi } from '../klien.js'
import * as Q from './db.js'

const tunda = (ms) => new Promise((r) => setTimeout(r, ms))
const tidakAda = (apa) => {
  throw new GalatApi(`${apa} tidak ditemukan.`, 404)
}
const wajib = (b, kolom) => {
  const kurang = kolom.filter((k) => b?.[k] == null || b[k] === '' || (Array.isArray(b[k]) && !b[k].length))
  if (kurang.length) throw new GalatApi(`Isian wajib belum diisi: ${kurang.join(', ')}.`, 422)
}

// Teks Cypher yang ditampilkan di UI (backend memakai query setara).
// Teks Cypher yang ditampilkan di UI mode contoh — sama dengan yang dijalankan backend (versi sederhana).
export const CYPHER = {
  turunan: [
    `// Semua turunan rekaman akar lagu ini: cover, cover dari cover, sampling (variable-length, maks 5 hop).
// Akar = rekaman lagu ini yang tidak meng-cover rekaman lain (rekaman asli, atau versi lagu daerah).
// *0..5: 0 hop = rekaman akar itu sendiri.
MATCH (akar:Rekaman)-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
WHERE NOT (akar)-[:COVER_DARI]->()
MATCH path = (r:Rekaman)-[:COVER_DARI|SAMPLING_DARI*0..5]->(akar)
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, r.jenis AS jenis, akar.jenis AS jenis_akar, length(path) AS hop`,
    `// Penyanyi (pelaku) tiap rekaman
MATCH (m:Musisi)-[:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, m.nama AS nama`,
    `// Lisensi cover/sampling tiap rekaman (jenis lisensi harus sama dengan jenis rekaman)
MATCH (lis:Lisensi)-[:MENGIZINKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids AND lis.jenis = r.jenis
RETURN r.rekaman_id AS rekaman_id, lis.status AS status, lis.no_lisensi AS no_lisensi`,
    `// Jumlah putar pada bulan acuan saja
MATCH (:Pengguna)-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, sum(m.jumlah) AS jumlah`,
  ],
  pemegangHak: [
    `// Hak cipta: pencipta lagu + LMK hak ciptanya
MATCH (m:Musisi)-[c:MENCIPTAKAN]->(l:Lagu {lagu_id: $lagu_id})
OPTIONAL MATCH (m)-[:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN m.nama AS nama, c.peran AS peran, c.porsi AS porsi, k.nama AS lmk`,
    `// Hak terkait pelaku: penyanyi semua rekaman lagu ini (2 hop) + LMK pelaku
MATCH (m:Musisi)-[:MEMBAWAKAN]->(r:Rekaman)-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
OPTIONAL MATCH (m)-[:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_pelaku'})
RETURN m.nama AS nama, count(r) AS jumlah_rekaman, k.nama AS lmk
ORDER BY jumlah_rekaman DESC`,
    `// Hak terkait produser: label semua rekaman lagu ini (2 hop) + LMK produser
MATCH (lb:Label)-[:MERILIS]->(r:Rekaman)-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
OPTIONAL MATCH (lb)-[:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_produser'})
RETURN lb.nama AS nama, count(r) AS jumlah_rekaman, k.nama AS lmk
ORDER BY jumlah_rekaman DESC`,
  ],
  jalur: `// Jalur kenalan terpendek (shortest path), maksimal 10 hop, tanpa memedulikan arah.
// Hanya lewat 5 hubungan kerja: rilis, membawakan, merekam, mencipta, satu band.
MATCH (a) WHERE a.label_id = $dari OR a.musisi_id = $dari
MATCH (b:Musisi {musisi_id: $ke})
MATCH path = shortestPath((a)-[:MERILIS|MEMBAWAKAN|MEREKAM|MENCIPTAKAN|ANGGOTA_DARI*..10]-(b))
RETURN path`,
  hitungUlang: `// Ringkasan neo4j/cypher/04_gds.cypher
// 1) relationship bantu: dua musisi terlibat di lagu yang sama
MATCH (a:Musisi)-[:MENCIPTAKAN|MEMBAWAKAN|MEREKAM*1..2]->(l:Lagu)
MATCH (b:Musisi)-[:MENCIPTAKAN|MEMBAWAKAN|MEREKAM*1..2]->(l)
WHERE elementId(a) < elementId(b)
WITH a, b, count(DISTINCT l) AS lagu_bersama
MERGE (a)-[k:KOLABORASI]->(b)
SET k.bobot = lagu_bersama;
// 2) proyeksi + algoritma
CALL gds.graph.project('kolaborasi', 'Musisi', {KOLABORASI: {orientation: 'UNDIRECTED', properties: 'bobot'}});
CALL gds.pageRank.write('kolaborasi', {relationshipWeightProperty: 'bobot', writeProperty: 'pagerank'});
CALL gds.louvain.write('kolaborasi', {relationshipWeightProperty: 'bobot', writeProperty: 'komunitas_louvain', concurrency: 1});
CALL gds.betweenness.write('kolaborasi', {writeProperty: 'betweenness'});`,
  ringkasan: [
    `// Jumlah node per label
MATCH (n)
RETURN labels(n)[0] AS label, count(n) AS jumlah`,
    `// Total putar per bulan
MATCH ()-[m:MEMUTAR]->()
RETURN m.bulan AS bulan, sum(m.jumlah) AS jumlah
ORDER BY bulan`,
  ],
  lisensiBermasalah: `// Cover lagu berpencipta yang TIDAK punya lisensi cover aktif
MATCH (r:Rekaman {jenis: 'cover'})-[:MEREKAM]->(l:Lagu {status_hak: 'berpencipta'})
WHERE NOT (:Lisensi {jenis: 'cover', status: 'aktif'})-[:MENGIZINKAN]->(r)
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, l.judul AS lagu_judul`,
  tambahRekaman: [
    `// 1) Buat rekaman cover, sambungkan ke lagunya dan ke rekaman sumbernya
MATCH (l:Lagu {lagu_id: $lagu_id})
MATCH (asal:Rekaman {rekaman_id: $asal_rekaman_id})
CREATE (r:Rekaman {rekaman_id: $rekaman_id, judul: $judul, jenis: 'cover',
                   gaya: $gaya, tahun: $tahun, sumber: 'input_ui'})
CREATE (r)-[:MEREKAM]->(l)
CREATE (r)-[:COVER_DARI]->(asal)
RETURN r AS rekaman`,
    `// 2) Sambungkan penyanyi (dijalankan sekali untuk tiap penyanyi)
MATCH (m:Musisi {musisi_id: $musisi_id})
MATCH (r:Rekaman {rekaman_id: $rekaman_id})
CREATE (m)-[:MEMBAWAKAN]->(r)`,
  ],
  hapusRekaman: `// DETACH DELETE: hapus node beserta semua relationship-nya. Hanya data input_ui.
MATCH (r:Rekaman {rekaman_id: $rekaman_id, sumber: 'input_ui'})
DETACH DELETE r`,
  tambahLisensi: [
    `// 1) Buat node lisensi
CREATE (lis:Lisensi {lisensi_id: $lisensi_id, no_lisensi: $no_lisensi, jenis: $jenis,
                     berlaku_dari: date($berlaku_dari), berlaku_hingga: date($berlaku_hingga),
                     status: $status, nilai_rp: $nilai_rp, sumber: 'input_ui'})
RETURN lis AS lisensi`,
    `// 2) Pemegang lisensi
MATCH (x:Musisi {musisi_id: $pemegang_id})
MATCH (lis:Lisensi {lisensi_id: $lisensi_id})
CREATE (x)-[:MEMEGANG]->(lis)`,
    `// 3) LMK yang menerbitkan lisensi
MATCH (lis:Lisensi {lisensi_id: $lisensi_id})
MATCH (k:LMK {lmk_id: $lmk_id})
CREATE (lis)-[:DITERBITKAN_OLEH]->(k)`,
  ],
  ubahLisensi: `// SET: ubah satu properti
MATCH (lis:Lisensi {lisensi_id: $lisensi_id})
SET lis.status = $status
RETURN lis AS lisensi`,
  hapusLisensi: `// DETACH DELETE: hapus lisensi beserta relationship-nya. Hanya data input_ui.
MATCH (lis:Lisensi {lisensi_id: $lisensi_id, sumber: 'input_ui'})
DETACH DELETE lis`,
  pemutaran_tulis: `// MERGE: pakai relationship bulan itu kalau sudah ada, buat kalau belum (tidak dobel).
// coalesce(m.jumlah, 0): relationship yang baru dibuat belum punya jumlah (null), jadi mulai dari 0.
MATCH (p:Pengguna {pengguna_id: $pengguna_id})
MATCH (r:Rekaman {rekaman_id: $rekaman_id})
MERGE (p)-[m:MEMUTAR {bulan: $bulan, sumber: 'input_ui'}]->(r)
SET m.jumlah = coalesce(m.jumlah, 0) + $jumlah
RETURN p.pengguna_id AS pengguna_id, r.rekaman_id AS rekaman_id, m.bulan AS bulan, m.jumlah AS jumlah`,
  hapusPemutaran: `// DELETE relationship pemutaran hasil input UI saja
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan, sumber: 'input_ui'}]->(:Rekaman {rekaman_id: $rekaman_id})
DELETE m`,
}

function peringkat(d, kunci, limit) {
  return Q.analitik(d)
    .baris.map((b) => ({ ...b, nilai: b[kunci] }))
    .sort((a, b) => b.nilai - a.nilai)
    .slice(0, Number(limit ?? 20))
    .map(({ musisi_id, nama, tipe, nilai, komunitas, komunitas_genre }) => ({
      musisi_id,
      nama,
      tipe,
      nilai,
      komunitas,
      komunitas_genre,
    }))
}

function daftarKomunitas(d) {
  const per = new Map()
  for (const b of Q.analitik(d).baris) {
    if (b.komunitas == null) continue
    let k = per.get(b.komunitas)
    if (!k) per.set(b.komunitas, (k = { komunitas: b.komunitas, genre: b.komunitas_genre, jumlah_anggota: 0, anggota: [] }))
    k.jumlah_anggota++
    k.anggota.push({ musisi_id: b.musisi_id, nama: b.nama, pagerank: b.pagerank })
  }
  return [...per.values()]
    .map((k) => ({ ...k, anggota: k.anggota.sort((a, b) => b.pagerank - a.pagerank).slice(0, 8) }))
    .sort((a, b) => b.jumlah_anggota - a.jumlah_anggota)
}

// Jawaban LLM contoh (tanpa memanggil OpenRouter).
function tanyaContoh(d, pertanyaan) {
  const bengawan = [...d.lagu.values()].find((l) => l.judul === 'Bengawan Solo')
  if (/bengawan/i.test(pertanyaan) && bengawan) {
    const t = Q.turunanLagu(d, bengawan.lagu_id)
    const masalah = t.rekaman.filter((r) => ['tanpa_lisensi', 'kedaluwarsa', 'dicabut'].includes(r.status_lisensi))
    const putarNov = masalah.reduce((a, r) => a + r.putar_bulan_ini, 0)
    return {
      jawaban:
        `**Bengawan Solo** punya **${t.ringkasan.cover} cover**, dengan rantai terdalam **${t.ringkasan.generasi_terdalam} generasi** (cover dari cover).\n\n` +
        `Cover yang **belum punya lisensi aktif**: ${masalah.length}.\n\n` +
        masalah.map((r) => `- *${r.judul}* oleh ${r.pelaku.join(', ') || '—'}: diputar **${r.putar_bulan_ini} kali** pada November 2026`).join('\n') +
        `\n\nTotal pemutaran cover bermasalah pada November 2026: **${putarNov} kali**.\n\n` +
        `_Ini jawaban contoh dari mode contoh (tanpa LLM). Data lisensi dan pemutaran adalah simulasi; bukan nasihat hukum._`,
      langkah: [
        { no: 1, alat: 'cari_entitas', argumen: { teks: 'Bengawan Solo', label: 'Lagu' }, ringkasan: '1 lagu cocok (skor 9,8)', error: null },
        { no: 2, alat: 'jalankan_cypher', argumen: { query: CYPHER.turunan[0].split('\n')[3] + ' …' }, ringkasan: `${t.rekaman.length} baris`, error: null },
        { no: 3, alat: 'jalankan_cypher', argumen: { query: 'MATCH … MEMUTAR {bulan: "2026-11"} …' }, ringkasan: `${masalah.length} baris`, error: null },
      ],
      cypher: [CYPHER.turunan[0], CYPHER.lisensiBermasalah],
      tabel: {
        kolom: ['judul', 'pelaku', 'generasi', 'status_lisensi', 'putar_nov_2026'],
        baris: t.rekaman
          .filter((r) => r.jenis === 'cover')
          .map((r) => [r.judul, r.pelaku.join(', '), r.generasi, r.status_lisensi, r.putar_bulan_ini]),
        terpotong: false,
      },
      elements: t.elements,
      bukti: { sumber: 'query' },
      biaya: { token_masuk: 0, token_keluar: 0, usd: 0 },
    }
  }
  return {
    jawaban:
      'Ini **mode contoh**: agen LLM belum terhubung, jadi pertanyaan ini belum bisa dijawab dari data.\n\n' +
      'Coba pertanyaan tentang **Bengawan Solo** untuk melihat contoh tampilan jawaban lengkap (langkah agen, Cypher, tabel, dan graf). ' +
      'Jawaban sungguhan tersedia setelah backend dan agen LLM (Fase 4–5) selesai.',
    langkah: [],
    cypher: [],
    tabel: null,
    elements: null,
    biaya: { token_masuk: 0, token_keluar: 0, usd: 0 },
  }
}

const RUTE = [
  ['GET', /^\/kesehatan$/, (d) => ({
    status: 'ok',
    neo4j: { terhubung: false, versi: null, gds_versi: null, apoc_versi: null },
    jumlah_node: Q.statistikRingkasan(d).node,
    llm: { siap: false, model_utama: 'anthropic/claude-haiku-5.5', model_pembanding: 'openai/gpt-6-luna' },
    mock: true,
  })],
  ['GET', /^\/lagu$/, (d, p) => Q.daftarLagu(d, p)],
  ['GET', /^\/lagu\/([^/]+)$/, (d, p, b, [id]) => Q.detailLagu(d, id) ?? tidakAda('Lagu')],
  ['GET', /^\/lagu\/([^/]+)\/turunan$/, (d, p, b, [id]) => {
    const t = Q.turunanLagu(d, id) ?? tidakAda('Lagu')
    return { ...t, cypher: CYPHER.turunan }
  }],
  ['GET', /^\/lagu\/([^/]+)\/pemegang-hak$/, (d, p, b, [id]) => ({
    pemegang: Q.pemegangHak(d, id) ?? tidakAda('Lagu'),
    cypher: CYPHER.pemegangHak,
  })],
  ['GET', /^\/musisi$/, (d, p) => Q.daftarMusisi(d, p)],
  ['GET', /^\/label$/, (d) => Q.daftarLabel(d)],
  ['GET', /^\/lmk$/, (d) => Q.daftarLmk(d)],
  ['GET', /^\/rekaman$/, (d, p) => Q.daftarRekaman(d, p)],
  ['GET', /^\/pengguna$/, (d, p) => Q.daftarPengguna(d, p)],
  ['GET', /^\/pengguna\/([^/]+)$/, (d, p, b, [id]) => Q.detailPengguna(d, id) ?? tidakAda('Pengguna')],
  ['GET', /^\/pengguna\/([^/]+)\/royalti$/, () => {
    throw new GalatApi('Estimasi royalti baru tersedia setelah backend (Fase 4) selesai.', 501)
  }],
  ['GET', /^\/lisensi$/, (d, p) => Q.daftarLisensi(d, p)],
  ['GET', /^\/jalur$/, (d, p) => {
    if (!p.dari || !p.ke) throw new GalatApi('Parameter dari dan ke wajib diisi.', 422)
    return { ...Q.jalurTerpendek(d, p.dari, p.ke), cypher: CYPHER.jalur }
  }],
  ['GET', /^\/statistik\/ringkasan$/, (d) => ({ ...Q.statistikRingkasan(d), cypher: CYPHER.ringkasan })],
  ['GET', /^\/statistik\/cover-terbanyak$/, (d, p) => Q.coverTerbanyak(d, p.limit ?? 10)],
  ['GET', /^\/statistik\/pemutaran$/, (d) => Q.pemutaranPerJenis(d)],
  ['GET', /^\/statistik\/lisensi-bermasalah$/, (d, p) => Q.lisensiBermasalah(d, p.limit ?? 50)],
  ['GET', /^\/analitik\/pagerank$/, (d, p) => peringkat(d, 'pagerank', p.limit)],
  ['GET', /^\/analitik\/betweenness$/, (d, p) => peringkat(d, 'betweenness', p.limit)],
  ['GET', /^\/analitik\/komunitas$/, (d) => daftarKomunitas(d)],
  ['POST', /^\/analitik\/hitung-ulang$/, (d) => {
    const mulai = performance.now()
    d._gds = null
    Q.analitik(d)
    return {
      pesan: 'PageRank, komunitas, dan betweenness dihitung ulang (mode contoh: dihitung di browser).',
      durasi_detik: Number(((performance.now() - mulai) / 1000).toFixed(2)),
      cypher: CYPHER.hitungUlang,
    }
  }],
  ['POST', /^\/tanya$/, async (d, p, b) => {
    wajib(b, ['pertanyaan'])
    await tunda(900)
    const mulai = performance.now()
    const h = tanyaContoh(d, b.pertanyaan)
    return { ...h, model: b.model || 'anthropic/claude-haiku-5.5', durasi_detik: Number(((performance.now() - mulai) / 1000 + 0.9).toFixed(1)) }
  }],
  ['POST', /^\/rekaman$/, (d, p, b) => {
    wajib(b, ['judul', 'lagu_id', 'asal_rekaman_id', 'pelaku_ids'])
    if (!d.lagu.has(b.lagu_id)) tidakAda('Lagu')
    if (!d.rekaman.has(b.asal_rekaman_id)) tidakAda('Rekaman asal')
    const r = Q.tambahRekaman(d, b)
    return { pesan: `Rekaman cover "${r.judul}" ditambahkan (${r.rekaman_id}).`, data: r, cypher: CYPHER.tambahRekaman }
  }],
  ['DELETE', /^\/rekaman\/([^/]+)$/, (d, p, b, [id]) => {
    const r = d.rekaman.get(id) ?? tidakAda('Rekaman')
    if (r.sumber !== 'input_ui') throw new GalatApi('Hanya data hasil input UI yang boleh dihapus.', 403)
    Q.hapusRekaman(d, id)
    return { pesan: `Rekaman "${r.judul}" dihapus.`, data: { rekaman_id: id }, cypher: CYPHER.hapusRekaman }
  }],
  ['POST', /^\/lisensi$/, (d, p, b) => {
    wajib(b, ['jenis', 'pemegang_tipe', 'pemegang_id', 'lmk_id', 'berlaku_dari', 'berlaku_hingga', 'nilai_rp'])
    if (b.jenis !== 'pengumuman' && !b.rekaman_id) throw new GalatApi('Lisensi cover/sampling wajib memilih rekaman.', 422)
    if (b.berlaku_hingga < b.berlaku_dari) throw new GalatApi('Tanggal berakhir harus setelah tanggal mulai.', 422)
    const l = Q.tambahLisensi(d, b)
    return { pesan: `Lisensi ${l.no_lisensi} dibuat.`, data: l, cypher: CYPHER.tambahLisensi }
  }],
  ['PATCH', /^\/lisensi\/([^/]+)$/, (d, p, b, [id]) => {
    const l = d.lisensi.get(id) ?? tidakAda('Lisensi')
    if (!['aktif', 'kedaluwarsa', 'dicabut'].includes(b?.status)) throw new GalatApi('Status harus aktif, kedaluwarsa, atau dicabut.', 422)
    l.status = b.status
    Q.ubah(d)
    return { pesan: `Status ${l.no_lisensi} diubah menjadi "${b.status}".`, data: l, cypher: CYPHER.ubahLisensi }
  }],
  ['DELETE', /^\/lisensi\/([^/]+)$/, (d, p, b, [id]) => {
    const l = d.lisensi.get(id) ?? tidakAda('Lisensi')
    if (l.sumber !== 'input_ui') throw new GalatApi('Hanya data hasil input UI yang boleh dihapus.', 403)
    Q.hapusLisensi(d, id)
    return { pesan: `Lisensi ${l.no_lisensi} dihapus.`, data: { lisensi_id: id }, cypher: CYPHER.hapusLisensi }
  }],
  ['POST', /^\/pemutaran$/, (d, p, b) => {
    wajib(b, ['pengguna_id', 'rekaman_id', 'bulan', 'jumlah'])
    if (!(Number(b.jumlah) > 0)) throw new GalatApi('Jumlah putar harus lebih dari 0.', 422)
    if (!d.pengguna.has(b.pengguna_id)) tidakAda('Pengguna')
    if (!d.rekaman.has(b.rekaman_id)) tidakAda('Rekaman')
    const x = Q.catatPemutaran(d, b)
    return { pesan: `Pemutaran dicatat: total input UI bulan ${b.bulan} = ${x.jumlah} kali.`, data: x, cypher: CYPHER.pemutaran_tulis }
  }],
  ['DELETE', /^\/pemutaran$/, (d, p) => {
    const n = Q.hapusPemutaran(d, p)
    if (!n) tidakAda('Pemutaran input UI')
    return { pesan: 'Pemutaran input UI dihapus.', data: p, cypher: CYPHER.hapusPemutaran }
  }],
  ['GET', /^\/kelola\/input-ui$/, (d) => Q.dataInputUi(d)],
]

export async function tangani(metode, path, params, body) {
  const d = await Q.ambilDb()
  await tunda(120 + Math.random() * 180)
  for (const [m, pola, fungsi] of RUTE) {
    if (m !== metode) continue
    const cocok = path.match(pola)
    if (cocok) return structuredClone(await fungsi(d, params, body, cocok.slice(1).map(decodeURIComponent)))
  }
  throw new GalatApi(`Endpoint ${metode} /api${path} belum ada di mode contoh.`, 404)
}
