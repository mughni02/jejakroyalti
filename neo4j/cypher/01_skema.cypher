// 01_skema.cypher — constraint unik, index biasa, dan fulltext index (RANCANGAN §6).
// Aman dijalankan berulang (IF NOT EXISTS). Dijalankan oleh backend/app/seed.py.

// ---- Constraint unik: satu kunci per label (sekaligus membuat index untuk MATCH/MERGE cepat)
CREATE CONSTRAINT lagu_id IF NOT EXISTS FOR (n:Lagu) REQUIRE n.lagu_id IS UNIQUE;
CREATE CONSTRAINT musisi_id IF NOT EXISTS FOR (n:Musisi) REQUIRE n.musisi_id IS UNIQUE;
CREATE CONSTRAINT rekaman_id IF NOT EXISTS FOR (n:Rekaman) REQUIRE n.rekaman_id IS UNIQUE;
CREATE CONSTRAINT label_id IF NOT EXISTS FOR (n:Label) REQUIRE n.label_id IS UNIQUE;
CREATE CONSTRAINT penerbit_id IF NOT EXISTS FOR (n:Penerbit) REQUIRE n.penerbit_id IS UNIQUE;
CREATE CONSTRAINT lmk_id IF NOT EXISTS FOR (n:LMK) REQUIRE n.lmk_id IS UNIQUE;
CREATE CONSTRAINT pengguna_id IF NOT EXISTS FOR (n:Pengguna) REQUIRE n.pengguna_id IS UNIQUE;
CREATE CONSTRAINT lisensi_id IF NOT EXISTS FOR (n:Lisensi) REQUIRE n.lisensi_id IS UNIQUE;
CREATE CONSTRAINT sengketa_id IF NOT EXISTS FOR (n:Sengketa) REQUIRE n.sengketa_id IS UNIQUE;
CREATE CONSTRAINT daerah_id IF NOT EXISTS FOR (n:Daerah) REQUIRE n.daerah_id IS UNIQUE;

// ---- Index biasa untuk filter yang sering dipakai
CREATE INDEX rekaman_jenis IF NOT EXISTS FOR (n:Rekaman) ON (n.jenis);
CREATE INDEX lisensi_status IF NOT EXISTS FOR (n:Lisensi) ON (n.status);
CREATE INDEX lisensi_jenis IF NOT EXISTS FOR (n:Lisensi) ON (n.jenis);
CREATE INDEX lagu_status_hak IF NOT EXISTS FOR (n:Lagu) ON (n.status_hak);
CREATE INDEX lagu_kategori IF NOT EXISTS FOR (n:Lagu) ON (n.kategori);
CREATE INDEX pengguna_jenis IF NOT EXISTS FOR (n:Pengguna) ON (n.jenis);
CREATE INDEX sengketa_kategori IF NOT EXISTS FOR (n:Sengketa) ON (n.kategori);
CREATE INDEX memutar_bulan IF NOT EXISTS FOR ()-[r:MEMUTAR]-() ON (r.bulan);

// ---- Fulltext: pencarian nama/judul yang toleran ("lagu kangen" → "Kangen (Ku Akan Datang)")
CREATE FULLTEXT INDEX cari_nama IF NOT EXISTS
FOR (n:Lagu|Rekaman|Musisi|Pengguna|Label|Penerbit|LMK|Daerah) ON EACH [n.judul, n.nama];

// ---- Fulltext: isi laporan sengketa
CREATE FULLTEXT INDEX cari_sengketa IF NOT EXISTS FOR (n:Sengketa) ON EACH [n.deskripsi];
