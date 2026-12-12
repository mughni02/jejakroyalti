// 02_node.cypher — memuat 10 jenis node dari CSV di folder import (data/final → /import).
// Pola sama seperti Praktikum 02: LOAD CSV → MERGE pada ID unik → SET properti lain.
// - MERGE: cari node dengan ID itu; kalau belum ada, buat. Jadi aman dijalankan berulang (tidak dobel).
// - Sel CSV yang kosong terbaca null, dan SET properti = null artinya properti itu tidak disimpan.
// - toInteger() untuk angka, date() untuk tanggal (CSV selalu dibaca sebagai teks).

// ---- Lagu (94) · lagu.csv
LOAD CSV WITH HEADERS FROM 'file:///lagu.csv' AS row
MERGE (l:Lagu {lagu_id: row.lagu_id})
SET l.judul = row.judul,
    l.genre = row.genre,
    l.bahasa = row.bahasa,
    l.tahun = toInteger(row.tahun),
    l.kategori = row.kategori,
    l.status_hak = row.status_hak,
    l.sumber = row.sumber;

// ---- Musisi (209) · musisi.csv
LOAD CSV WITH HEADERS FROM 'file:///musisi.csv' AS row
MERGE (m:Musisi {musisi_id: row.musisi_id})
SET m.nama = row.nama,
    m.tipe = row.tipe,
    m.negara = row.negara,
    m.sumber = row.sumber;

// ---- Rekaman (267) · rekaman.csv
LOAD CSV WITH HEADERS FROM 'file:///rekaman.csv' AS row
MERGE (r:Rekaman {rekaman_id: row.rekaman_id})
SET r.judul = row.judul,
    r.jenis = row.jenis,
    r.gaya = row.gaya,
    r.tahun = toInteger(row.tahun),
    r.sumber = row.sumber;

// ---- Label (39) · label.csv
LOAD CSV WITH HEADERS FROM 'file:///label.csv' AS row
MERGE (lb:Label {label_id: row.label_id})
SET lb.nama = row.nama,
    lb.sumber = row.sumber;

// ---- Penerbit (3) · penerbit.csv
LOAD CSV WITH HEADERS FROM 'file:///penerbit.csv' AS row
MERGE (p:Penerbit {penerbit_id: row.penerbit_id})
SET p.nama = row.nama,
    p.sumber = row.sumber;

// ---- LMK (5) · lmk.csv
LOAD CSV WITH HEADERS FROM 'file:///lmk.csv' AS row
MERGE (k:LMK {lmk_id: row.lmk_id})
SET k.nama = row.nama,
    k.jenis = row.jenis;

// ---- Pengguna = tempat usaha (40) · pengguna.csv
LOAD CSV WITH HEADERS FROM 'file:///pengguna.csv' AS row
MERGE (p:Pengguna {pengguna_id: row.pengguna_id})
SET p.nama = row.nama,
    p.jenis = row.jenis,
    p.kecamatan = row.kecamatan,
    p.kota = row.kota,
    p.kapasitas = toInteger(row.kapasitas),
    p.satuan_kapasitas = row.satuan_kapasitas,
    p.sumber = row.sumber;

// ---- Lisensi (176) · lisensi.csv
LOAD CSV WITH HEADERS FROM 'file:///lisensi.csv' AS row
MERGE (lis:Lisensi {lisensi_id: row.lisensi_id})
SET lis.no_lisensi = row.no_lisensi,
    lis.jenis = row.jenis,
    lis.berlaku_dari = date(row.berlaku_dari),
    lis.berlaku_hingga = date(row.berlaku_hingga),
    lis.status = row.status,
    lis.nilai_rp = toInteger(row.nilai_rp),
    lis.sumber = row.sumber;

// ---- Sengketa (33) · sengketa.csv
LOAD CSV WITH HEADERS FROM 'file:///sengketa.csv' AS row
MERGE (s:Sengketa {sengketa_id: row.sengketa_id})
SET s.tanggal = date(row.tanggal),
    s.kategori = row.kategori,
    s.status = row.status,
    s.nilai_klaim_rp = toInteger(row.nilai_klaim_rp),
    s.deskripsi = row.deskripsi,
    s.sumber = row.sumber;

// ---- Daerah (10) · daerah.csv
LOAD CSV WITH HEADERS FROM 'file:///daerah.csv' AS row
MERGE (d:Daerah {daerah_id: row.daerah_id})
SET d.nama = row.nama;
