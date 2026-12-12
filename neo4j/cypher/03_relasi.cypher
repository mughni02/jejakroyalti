// 03_relasi.cypher — memuat 17 jenis relationship dari CSV penghubung.
// Pola sama seperti Praktikum 02/03: MATCH node asal, MATCH node tujuan, lalu MERGE relationship-nya.
// - Node harus sudah dimuat (02_node.cypher) karena relationship hanya terbentuk kalau kedua node ditemukan.
// - MERGE membuat relationship satu kali saja, jadi aman dijalankan ulang.
// - Arah panah penting. Contoh: COVER_DARI mengarah DARI rekaman cover KE rekaman sumbernya.

// ---- (Musisi)-[:MENCIPTAKAN {peran, porsi}]->(Lagu)
LOAD CSV WITH HEADERS FROM 'file:///rel_menciptakan.csv' AS row
MATCH (m:Musisi {musisi_id: row.musisi_id})
MATCH (l:Lagu {lagu_id: row.lagu_id})
MERGE (m)-[c:MENCIPTAKAN]->(l)
SET c.peran = row.peran,
    c.porsi = toFloat(row.porsi);

// ---- (Musisi)-[:MEMBAWAKAN]->(Rekaman)
LOAD CSV WITH HEADERS FROM 'file:///rel_membawakan.csv' AS row
MATCH (m:Musisi {musisi_id: row.musisi_id})
MATCH (r:Rekaman {rekaman_id: row.rekaman_id})
MERGE (m)-[:MEMBAWAKAN]->(r);

// ---- (Rekaman)-[:MEREKAM]->(Lagu)
LOAD CSV WITH HEADERS FROM 'file:///rel_merekam.csv' AS row
MATCH (r:Rekaman {rekaman_id: row.rekaman_id})
MATCH (l:Lagu {lagu_id: row.lagu_id})
MERGE (r)-[:MEREKAM]->(l);

// ---- (Label)-[:MERILIS]->(Rekaman)
LOAD CSV WITH HEADERS FROM 'file:///rel_merilis.csv' AS row
MATCH (lb:Label {label_id: row.label_id})
MATCH (r:Rekaman {rekaman_id: row.rekaman_id})
MERGE (lb)-[:MERILIS]->(r);

// ---- (Penerbit)-[:MENERBITKAN]->(Lagu)
LOAD CSV WITH HEADERS FROM 'file:///rel_menerbitkan.csv' AS row
MATCH (p:Penerbit {penerbit_id: row.penerbit_id})
MATCH (l:Lagu {lagu_id: row.lagu_id})
MERGE (p)-[:MENERBITKAN]->(l);

// ---- (Rekaman cover)-[:COVER_DARI]->(Rekaman sumber)
LOAD CSV WITH HEADERS FROM 'file:///rel_cover_dari.csv' AS row
MATCH (cover:Rekaman {rekaman_id: row.rekaman_id})
MATCH (asal:Rekaman {rekaman_id: row.asal_id})
MERGE (cover)-[:COVER_DARI]->(asal);

// ---- (Rekaman sampling)-[:SAMPLING_DARI {detik}]->(Rekaman yang disampling)
LOAD CSV WITH HEADERS FROM 'file:///rel_sampling_dari.csv' AS row
MATCH (s:Rekaman {rekaman_id: row.rekaman_id})
MATCH (asal:Rekaman {rekaman_id: row.asal_id})
MERGE (s)-[sd:SAMPLING_DARI]->(asal)
SET sd.detik = toInteger(row.detik);

// ---- (Musisi anggota)-[:ANGGOTA_DARI]->(Musisi grup/band)
LOAD CSV WITH HEADERS FROM 'file:///rel_anggota_band.csv' AS row
MATCH (m:Musisi {musisi_id: row.musisi_id})
MATCH (g:Musisi {musisi_id: row.grup_id})
MERGE (m)-[:ANGGOTA_DARI]->(g);

// ---- (Musisi | Label | Penerbit)-[:ANGGOTA]->(LMK)
// File ini berisi tiga jenis pihak. Kolom pihak_tipe menentukan label node yang dicari,
// jadi dimuat tiga kali dengan WHERE yang berbeda.
LOAD CSV WITH HEADERS FROM 'file:///rel_anggota_lmk.csv' AS row
WITH row WHERE row.pihak_tipe = 'Musisi'
MATCH (x:Musisi {musisi_id: row.pihak_id})
MATCH (k:LMK {lmk_id: row.lmk_id})
MERGE (x)-[:ANGGOTA]->(k);

LOAD CSV WITH HEADERS FROM 'file:///rel_anggota_lmk.csv' AS row
WITH row WHERE row.pihak_tipe = 'Label'
MATCH (x:Label {label_id: row.pihak_id})
MATCH (k:LMK {lmk_id: row.lmk_id})
MERGE (x)-[:ANGGOTA]->(k);

LOAD CSV WITH HEADERS FROM 'file:///rel_anggota_lmk.csv' AS row
WITH row WHERE row.pihak_tipe = 'Penerbit'
MATCH (x:Penerbit {penerbit_id: row.pihak_id})
MATCH (k:LMK {lmk_id: row.lmk_id})
MERGE (x)-[:ANGGOTA]->(k);

// ---- (Pengguna | Label | Musisi)-[:MEMEGANG]->(Lisensi)   (tiga jenis pemegang, pola sama)
LOAD CSV WITH HEADERS FROM 'file:///rel_memegang.csv' AS row
WITH row WHERE row.pemegang_tipe = 'Pengguna'
MATCH (x:Pengguna {pengguna_id: row.pemegang_id})
MATCH (lis:Lisensi {lisensi_id: row.lisensi_id})
MERGE (x)-[:MEMEGANG]->(lis);

LOAD CSV WITH HEADERS FROM 'file:///rel_memegang.csv' AS row
WITH row WHERE row.pemegang_tipe = 'Label'
MATCH (x:Label {label_id: row.pemegang_id})
MATCH (lis:Lisensi {lisensi_id: row.lisensi_id})
MERGE (x)-[:MEMEGANG]->(lis);

LOAD CSV WITH HEADERS FROM 'file:///rel_memegang.csv' AS row
WITH row WHERE row.pemegang_tipe = 'Musisi'
MATCH (x:Musisi {musisi_id: row.pemegang_id})
MATCH (lis:Lisensi {lisensi_id: row.lisensi_id})
MERGE (x)-[:MEMEGANG]->(lis);

// ---- (Lisensi)-[:MENGIZINKAN]->(Rekaman)
LOAD CSV WITH HEADERS FROM 'file:///rel_mengizinkan.csv' AS row
MATCH (lis:Lisensi {lisensi_id: row.lisensi_id})
MATCH (r:Rekaman {rekaman_id: row.rekaman_id})
MERGE (lis)-[:MENGIZINKAN]->(r);

// ---- (Lisensi)-[:ATAS]->(Lagu)
LOAD CSV WITH HEADERS FROM 'file:///rel_atas.csv' AS row
MATCH (lis:Lisensi {lisensi_id: row.lisensi_id})
MATCH (l:Lagu {lagu_id: row.lagu_id})
MERGE (lis)-[:ATAS]->(l);

// ---- (Lisensi)-[:DITERBITKAN_OLEH]->(LMK)
LOAD CSV WITH HEADERS FROM 'file:///rel_diterbitkan_oleh.csv' AS row
MATCH (lis:Lisensi {lisensi_id: row.lisensi_id})
MATCH (k:LMK {lmk_id: row.lmk_id})
MERGE (lis)-[:DITERBITKAN_OLEH]->(k);

// ---- (Pengguna)-[:MEMUTAR {bulan, jumlah}]->(Rekaman)
// Satu baris CSV = satu bulan pemutaran. Bulan ikut ditulis di dalam MERGE supaya pemutaran
// bulan September, Oktober, dan November tetap menjadi tiga relationship terpisah.
LOAD CSV WITH HEADERS FROM 'file:///rel_memutar.csv' AS row
MATCH (p:Pengguna {pengguna_id: row.pengguna_id})
MATCH (r:Rekaman {rekaman_id: row.rekaman_id})
MERGE (p)-[m:MEMUTAR {bulan: row.bulan, sumber: 'sintetis'}]->(r)
SET m.jumlah = toInteger(row.jumlah);

// ---- (LMK)-[:MELAPORKAN]->(Sengketa)
LOAD CSV WITH HEADERS FROM 'file:///rel_melaporkan.csv' AS row
MATCH (k:LMK {lmk_id: row.lmk_id})
MATCH (s:Sengketa {sengketa_id: row.sengketa_id})
MERGE (k)-[:MELAPORKAN]->(s);

// ---- (Sengketa)-[:TERKAIT]->(Rekaman | Pengguna)
LOAD CSV WITH HEADERS FROM 'file:///rel_terkait.csv' AS row
WITH row WHERE row.target_tipe = 'Rekaman'
MATCH (s:Sengketa {sengketa_id: row.sengketa_id})
MATCH (x:Rekaman {rekaman_id: row.target_id})
MERGE (s)-[:TERKAIT]->(x);

LOAD CSV WITH HEADERS FROM 'file:///rel_terkait.csv' AS row
WITH row WHERE row.target_tipe = 'Pengguna'
MATCH (s:Sengketa {sengketa_id: row.sengketa_id})
MATCH (x:Pengguna {pengguna_id: row.target_id})
MERGE (s)-[:TERKAIT]->(x);

// ---- (Lagu)-[:BERASAL_DARI]->(Daerah)
LOAD CSV WITH HEADERS FROM 'file:///rel_berasal_dari.csv' AS row
MATCH (l:Lagu {lagu_id: row.lagu_id})
MATCH (d:Daerah {daerah_id: row.daerah_id})
MERGE (l)-[:BERASAL_DARI]->(d);
