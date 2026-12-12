// 05_contoh_operasi.cypher — contoh query untuk laporan & demo di Neo4j Browser (http://localhost:7474).
// Urutannya mengikuti materi praktikum:
//   1 validasi → 2 1-hop → 3 2-hop → 4 branching → 5 variable-length → 6 path → 7 shortest path
//   → 8 agregasi → 9 multi-hop → 10 tulis (CREATE/MERGE/SET/DELETE) → 11 hasil GDS → 12 acuan 3 pertanyaan uji.
// Cara pakai: jalankan baris :param dulu, lalu salin SATU query (sampai tanda ;) dan tekan Ctrl+Enter.
// File ini tidak dijalankan seeder. Tes backend menjalankan semuanya untuk memastikan tidak ada error.

// ============================================================ 0. PARAMETER
:param judul => 'Bengawan Solo';
:param pengguna => 'Kopi Kampus Tuah Madani';
:param label => 'Rekam Teduh Records';
:param bulan => '2026-11';

// ============================================================ 1. VALIDASI DATA
// 1a. Jumlah node per label. Harus sama dengan jumlah baris CSV (Lagu 94, Musisi 209, Rekaman 267, …).
MATCH (n)
RETURN labels(n)[0] AS label, count(n) AS total
ORDER BY label;

// 1b. Jumlah relationship per jenis (MEMUTAR 3884, MEMBAWAKAN 297, …).
MATCH ()-[r]->()
RETURN type(r) AS relationship, count(r) AS total
ORDER BY relationship;

// Untuk melihat constraint & index, jalankan manual: SHOW CONSTRAINTS;  lalu  SHOW INDEXES;

// ============================================================ 2. 1-HOP (satu relationship)
// 2a. Siapa pencipta lagu Bengawan Solo?
//     (Musisi)-[:MENCIPTAKAN]->(Lagu)
MATCH (m:Musisi)-[c:MENCIPTAKAN]->(l:Lagu {judul: $judul})
RETURN l.judul AS lagu, m.nama AS pencipta, c.peran AS peran, c.porsi AS porsi;

// 2b. Lagu daerah berasal dari daerah mana?
//     (Lagu)-[:BERASAL_DARI]->(Daerah)
MATCH (l:Lagu)-[:BERASAL_DARI]->(d:Daerah)
RETURN l.judul AS lagu, d.nama AS daerah, l.status_hak AS status_hak
ORDER BY daerah, lagu;

// ============================================================ 3. 2-HOP (lewat node perantara)
// Siapa saja penyanyi lagu Bengawan Solo?
// Tidak ada relationship Musisi → Lagu untuk penyanyi, jadi harus lewat Rekaman:
//     (Musisi)-[:MEMBAWAKAN]->(Rekaman)-[:MEREKAM]->(Lagu)
MATCH (m:Musisi)-[:MEMBAWAKAN]->(r:Rekaman)-[:MEREKAM]->(l:Lagu {judul: $judul})
RETURN r.judul AS rekaman, r.jenis AS jenis, m.nama AS penyanyi
ORDER BY jenis, rekaman;

// ============================================================ 4. BRANCHING (satu node, dua cabang)
// Cover Bengawan Solo: siapa penyanyinya DAN label apa yang merilisnya?
// Variabel r dipakai ulang supaya kedua cabang merujuk ke rekaman yang sama.
MATCH (r:Rekaman {jenis: 'cover'})-[:MEREKAM]->(l:Lagu {judul: $judul})
MATCH (m:Musisi)-[:MEMBAWAKAN]->(r)
MATCH (lb:Label)-[:MERILIS]->(r)
RETURN r.judul AS rekaman, m.nama AS penyanyi, lb.nama AS label
ORDER BY rekaman;

// ============================================================ 5. VARIABLE-LENGTH (jumlah hop tidak tetap)
// Semua cover Bengawan Solo, termasuk cover dari cover.
// COVER_DARI mengarah DARI cover KE sumbernya, jadi polanya (cover)-[*]->(asli).
// *1..5 = boleh 1 sampai 5 hop. Banyaknya hop = generasi cover.
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {judul: $judul})
MATCH path = (c:Rekaman)-[:COVER_DARI*1..5]->(asli)
RETURN c.judul AS cover, length(path) AS generasi
ORDER BY generasi, cover;

// ============================================================ 6. PATH (simpan jalur untuk dilihat di tab Graph)
// Rantai cover paling panjang: cover dari cover dari cover → rekaman asli.
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {judul: $judul})
MATCH path = (c:Rekaman)-[:COVER_DARI*1..5]->(asli)
RETURN path, length(path) AS hops
ORDER BY hops DESC
LIMIT 1;

// ============================================================ 7. SHORTEST PATH
// Lewat jalur siapa label Rekam Teduh Records bisa menghubungi Gesang Martohartono paling cepat?
// Jenis relationship dibatasi ke 5 hubungan kerja (rilis, membawakan, merekam, mencipta, satu band).
// Tanpa batas ini jalur bisa lewat LMK atau tempat usaha, yang bukan hubungan kenal.
MATCH (a:Label {nama: $label}), (b:Musisi {nama: 'Gesang Martohartono'})
MATCH path = shortestPath((a)-[:MERILIS|MEMBAWAKAN|MEREKAM|MENCIPTAKAN|ANGGOTA_DARI*..10]-(b))
RETURN path, length(path) AS hops;

// ============================================================ 8. AGREGASI (count, sum, ORDER BY)
// 8a. Lagu dengan cover terbanyak.
MATCH (r:Rekaman {jenis: 'cover'})-[:MEREKAM]->(l:Lagu)
RETURN l.judul AS lagu, count(r) AS jumlah_cover
ORDER BY jumlah_cover DESC, lagu
LIMIT 10;

// 8b. Total putar per jenis tempat usaha per bulan.
MATCH (p:Pengguna)-[m:MEMUTAR]->(:Rekaman)
RETURN m.bulan AS bulan, p.jenis AS jenis_tempat, sum(m.jumlah) AS total_putar
ORDER BY bulan, total_putar DESC;

// 8c. Jumlah lisensi per jenis dan status.
MATCH (lis:Lisensi)
RETURN lis.jenis AS jenis, lis.status AS status, count(lis) AS jumlah
ORDER BY jenis, status;

// ============================================================ 9. MULTI-HOP (jumlah hop tetap: 4 hop)
// Siapa pencipta yang berhak atas royalti hak cipta dari pemutaran di Kopi Kampus Tuah Madani?
//     Tempat usaha → Rekaman → Lagu ← Pencipta → LMK hak cipta
// OPTIONAL MATCH: pencipta yang belum anggota LMK tetap muncul (kolom lmk kosong = royalti ditahan di LMKN).
MATCH (p:Pengguna {nama: $pengguna})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(c:Musisi)
OPTIONAL MATCH (c)-[:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN c.nama AS pencipta, k.nama AS lmk, sum(m.jumlah) AS total_putar
ORDER BY total_putar DESC
LIMIT 10;

// ============================================================ 10. TULIS DASAR (data contoh, dihapus lagi di 10e)
// 10a. CREATE: tambah rekaman cover baru beserta relationship-nya.
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {judul: $judul})
MATCH (m:Musisi {nama: 'Fikri Harahap'})
CREATE (r:Rekaman {rekaman_id: 'UI-CONTOH-1', judul: 'Bengawan Solo (Versi Demo)', jenis: 'cover', tahun: 2026, sumber: 'input_ui'})
CREATE (r)-[:MEREKAM]->(l)
CREATE (r)-[:COVER_DARI]->(asli)
CREATE (m)-[:MEMBAWAKAN]->(r)
RETURN r.rekaman_id, r.judul;

// 10b. MERGE: catat pemutaran. Kalau relationship bulan itu sudah ada, dipakai ulang (tidak dobel).
MATCH (p:Pengguna {nama: $pengguna})
MATCH (r:Rekaman {rekaman_id: 'UI-CONTOH-1'})
MERGE (p)-[m:MEMUTAR {bulan: $bulan, sumber: 'input_ui'}]->(r)
SET m.jumlah = 5
RETURN p.nama, r.judul, m.bulan, m.jumlah;

// 10c. CREATE: lisensi cover untuk rekaman tadi.
MATCH (r:Rekaman {rekaman_id: 'UI-CONTOH-1'})
MATCH (m:Musisi {nama: 'Fikri Harahap'})
MATCH (k:LMK {lmk_id: 'LMK-01'})
CREATE (lis:Lisensi {lisensi_id: 'UI-CONTOH-L1', no_lisensi: 'UI/2026/DEMO', jenis: 'cover', status: 'aktif',
                     berlaku_dari: date('2026-12-01'), berlaku_hingga: date('2027-11-30'), nilai_rp: 1500000,
                     sumber: 'input_ui'})
CREATE (m)-[:MEMEGANG]->(lis)
CREATE (lis)-[:MENGIZINKAN]->(r)
CREATE (lis)-[:DITERBITKAN_OLEH]->(k)
RETURN lis.no_lisensi, lis.status;

// 10d. SET: ubah status lisensi.
MATCH (lis:Lisensi {lisensi_id: 'UI-CONTOH-L1'})
SET lis.status = 'dicabut'
RETURN lis.no_lisensi, lis.status;

// 10e. DETACH DELETE: hapus node contoh beserta semua relationship-nya.
//      Hanya data input_ui yang boleh dihapus, jadi sumber ikut dicek di pola.
MATCH (r:Rekaman {rekaman_id: 'UI-CONTOH-1', sumber: 'input_ui'})
DETACH DELETE r;

MATCH (lis:Lisensi {lisensi_id: 'UI-CONTOH-L1', sumber: 'input_ui'})
DETACH DELETE lis;

// ============================================================ 11. HASIL GDS (ditulis oleh 04_gds.cypher)
// 11a. Musisi paling berpengaruh (PageRank).
MATCH (m:Musisi)
RETURN m.nama AS musisi, round(m.pagerank, 3) AS pagerank, m.komunitas AS komunitas, m.komunitas_genre AS genre
ORDER BY pagerank DESC
LIMIT 10;

// 11b. Komunitas (Louvain): ukuran dan genre dominan. Komunitas -1 = tidak berkolaborasi.
MATCH (m:Musisi)
WHERE m.komunitas > 0
RETURN m.komunitas AS komunitas, m.komunitas_genre AS genre, count(m) AS anggota
ORDER BY anggota DESC;

// 11c. Penghubung antar-komunitas (Betweenness).
MATCH (m:Musisi)
RETURN m.nama AS musisi, round(m.betweenness, 1) AS betweenness, m.komunitas_genre AS genre
ORDER BY betweenness DESC
LIMIT 5;

// ============================================================ 12. CYPHER ACUAN 3 PERTANYAAN UJI
// ---- Q1. Bengawan Solo: berapa cover (termasuk cover dari cover), mana yang belum berlisensi aktif,
//          dan berapa kali cover itu diputar di tempat usaha Pekanbaru pada November 2026?
// Q1a. Jumlah cover dan generasi terdalam (variable-length + agregasi).
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {judul: $judul})
MATCH path = (c:Rekaman {jenis: 'cover'})-[:COVER_DARI*1..5]->(asli)
RETURN count(c) AS jumlah_cover, max(length(path)) AS generasi_terdalam;

// Q1b. Cover tanpa lisensi cover aktif + jumlah putarnya di Pekanbaru pada bulan acuan.
//      WHERE NOT (pola) = cover yang TIDAK punya lisensi aktif.
//      WITH = hitung putar dulu per cover, baru lanjut mencari penyanyinya.
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {judul: $judul})
MATCH path = (c:Rekaman {jenis: 'cover'})-[:COVER_DARI*1..5]->(asli)
WHERE NOT (:Lisensi {jenis: 'cover', status: 'aktif'})-[:MENGIZINKAN]->(c)
OPTIONAL MATCH (:Pengguna {kota: 'Pekanbaru'})-[m:MEMUTAR {bulan: $bulan}]->(c)
WITH c, length(path) AS generasi, sum(m.jumlah) AS putar_bulan
MATCH (penyanyi:Musisi)-[:MEMBAWAKAN]->(c)
RETURN c.judul AS cover, generasi, collect(penyanyi.nama) AS penyanyi, putar_bulan
ORDER BY putar_bulan DESC;

// ---- Q2. Kopi Kampus Tuah Madani, November 2026: siapa pemegang haknya, berapa bagiannya, lewat LMK mana?
//          Angka rupiah per penerima dihitung backend/app/royalti.py; Cypher di bawah menunjukkan datanya.
// Q2a. Rekaman yang diputar, dikelompokkan per jenis rekaman dan status hak lagunya.
MATCH (p:Pengguna {nama: $pengguna})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)
RETURN r.jenis AS jenis_rekaman, l.status_hak AS status_hak, count(r) AS jumlah_rekaman, sum(m.jumlah) AS total_putar
ORDER BY jumlah_rekaman DESC;

// Q2b. Lisensi pengumuman tempat itu → dana royalti per bulan = nilai per tahun ÷ 12.
MATCH (p:Pengguna {nama: $pengguna})-[:MEMEGANG]->(lis:Lisensi {jenis: 'pengumuman'})
RETURN lis.no_lisensi AS no_lisensi, lis.status AS status, lis.berlaku_dari AS dari, lis.berlaku_hingga AS hingga,
       lis.nilai_rp AS nilai_per_tahun, lis.nilai_rp / 12 AS dana_per_bulan;

// Q2c. Hak cipta: pencipta lagu yang diputar + LMK hak ciptanya (multi-hop, sama seperti 9).
MATCH (p:Pengguna {nama: $pengguna})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(c:Musisi)
OPTIONAL MATCH (c)-[:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN c.nama AS pencipta, k.nama AS lmk, sum(m.jumlah) AS putar
ORDER BY putar DESC;

// Q2d. Hak terkait pelaku: penyanyi rekaman yang diputar + LMK pelaku.
MATCH (p:Pengguna {nama: $pengguna})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)<-[:MEMBAWAKAN]-(x:Musisi)
OPTIONAL MATCH (x)-[:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_pelaku'})
RETURN x.nama AS pelaku, k.nama AS lmk, sum(m.jumlah) AS putar
ORDER BY putar DESC;

// Q2e. Hak terkait produser: label rekaman yang diputar + LMK produser.
MATCH (p:Pengguna {nama: $pengguna})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)<-[:MERILIS]-(lb:Label)
OPTIONAL MATCH (lb)-[:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_produser'})
RETURN lb.nama AS label, k.nama AS lmk, sum(m.jumlah) AS putar
ORDER BY putar DESC;

// ---- Q3. Pencipta bersengketa: siapa paling berpengaruh (PageRank) dan di komunitas mana (Louvain)?
//          Apa isi keluhannya, dan lewat jalur siapa label Rekam Teduh Records bisa menghubunginya?
// Q3a. Pencipta yang karyanya pernah dilaporkan, diurutkan dari PageRank tertinggi.
//      Sengketa → Rekaman → Lagu ← Pencipta (3 hop)
MATCH (s:Sengketa)-[:TERKAIT]->(:Rekaman)-[:MEREKAM]->(:Lagu)<-[:MENCIPTAKAN]-(c:Musisi)
RETURN c.nama AS pencipta, count(DISTINCT s) AS jumlah_sengketa, round(c.pagerank, 3) AS pagerank,
       c.komunitas AS komunitas, c.komunitas_genre AS genre_komunitas
ORDER BY pagerank DESC
LIMIT 10;

// Q3b. Isi laporan sengketa untuk pencipta nomor 1 dari Q3a (dirangkum oleh LLM).
//      WITH c ORDER BY … LIMIT 1 = ambil satu pencipta dengan PageRank tertinggi, lalu lanjut.
MATCH (:Sengketa)-[:TERKAIT]->(:Rekaman)-[:MEREKAM]->(:Lagu)<-[:MENCIPTAKAN]-(c:Musisi)
WITH c ORDER BY c.pagerank DESC LIMIT 1
MATCH (k:LMK)-[:MELAPORKAN]->(s:Sengketa)-[:TERKAIT]->(:Rekaman)-[:MEREKAM]->(:Lagu)<-[:MENCIPTAKAN]-(c)
RETURN c.nama AS pencipta, s.tanggal AS tanggal, s.kategori AS kategori, s.status AS status,
       s.nilai_klaim_rp AS nilai_klaim_rp, k.nama AS pelapor, s.deskripsi AS deskripsi
ORDER BY tanggal;

// Q3c. Jalur terpendek dari label ke pencipta tersebut (pola yang sama dengan bagian 7).
MATCH (:Sengketa)-[:TERKAIT]->(:Rekaman)-[:MEREKAM]->(:Lagu)<-[:MENCIPTAKAN]-(c:Musisi)
WITH c ORDER BY c.pagerank DESC LIMIT 1
MATCH (a:Label {nama: $label})
MATCH path = shortestPath((a)-[:MERILIS|MEMBAWAKAN|MEREKAM|MENCIPTAKAN|ANGGOTA_DARI*..10]-(c))
RETURN c.nama AS pencipta, path, length(path) AS hops;
