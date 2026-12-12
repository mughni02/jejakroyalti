// 04_gds.cypher — analitik jaringan kolaborasi musisi dengan Graph Data Science (RANCANGAN §10).
// Dijalankan oleh seeder setelah 03_relasi.cypher, oleh `python -m app.seed --hanya-gds`,
// dan oleh tombol "Hitung ulang GDS" di halaman Analitik.
//
// Alur:
//   1. Bersihkan sisa hitungan lama.
//   2. Buat relationship bantu (Musisi)-[:KOLABORASI {bobot}]->(Musisi).
//   3. Salin graf kolaborasi ke memori GDS (proyeksi).
//   4. Jalankan PageRank, Louvain, dan Betweenness → hasilnya ditulis ke node Musisi.
//   5. Rapikan hasil, lalu hapus relationship bantu dan proyeksi.

// ============================================================ 1. BERSIHKAN
CALL gds.graph.drop('kolaborasi', false) YIELD graphName
RETURN graphName;

MATCH ()-[k:KOLABORASI]->()
DELETE k;

// ============================================================ 2. RELATIONSHIP BANTU KOLABORASI
// 2a. Dua musisi berkolaborasi kalau "terlibat" di lagu yang sama.
//     Terlibat = menciptakan lagu itu (1 hop: MENCIPTAKAN)
//             atau membawakan rekaman lagu itu (2 hop: MEMBAWAKAN → MEREKAM).
//     Pola *1..2 menangkap keduanya. bobot = jumlah lagu bersama.
//     Dua MATCH terpisah (bukan satu pola panjang) supaya duet yang membawakan rekaman yang SAMA tetap terhitung:
//     di dalam satu MATCH, Neo4j tidak boleh memakai relationship yang sama dua kali.
//     elementId(a) < elementId(b) supaya pasangan A–B tidak tercatat dua kali sebagai B–A.
MATCH (a:Musisi)-[:MENCIPTAKAN|MEMBAWAKAN|MEREKAM*1..2]->(l:Lagu)
MATCH (b:Musisi)-[:MENCIPTAKAN|MEMBAWAKAN|MEREKAM*1..2]->(l)
WHERE elementId(a) < elementId(b)
WITH a, b, count(DISTINCT l) AS lagu_bersama
MERGE (a)-[k:KOLABORASI]->(b)
SET k.bobot = lagu_bersama;

// 2b. Anggota band dan band-nya juga berkolaborasi (+1 bobot).
//     Pola tanpa arah -[k:KOLABORASI]- cocok dengan relationship ke arah mana pun, jadi tidak membuat dobel.
MATCH (a:Musisi)-[:ANGGOTA_DARI]->(b:Musisi)
MERGE (a)-[k:KOLABORASI]-(b)
ON CREATE SET k.bobot = 1
ON MATCH SET k.bobot = k.bobot + 1;

// ============================================================ 3. PROYEKSI KE MEMORI GDS
// Ambil semua node Musisi dan relationship KOLABORASI. UNDIRECTED = arah diabaikan (kolaborasi berlaku dua arah).
CALL gds.graph.project('kolaborasi', 'Musisi',
  {KOLABORASI: {orientation: 'UNDIRECTED', properties: 'bobot'}})
YIELD graphName, nodeCount, relationshipCount
RETURN graphName, nodeCount, relationshipCount;

// ============================================================ 4. ALGORITMA
// 4a. PageRank berbobot → m.pagerank (seberapa berpengaruh di jaringan)
CALL gds.pageRank.write('kolaborasi', {relationshipWeightProperty: 'bobot', writeProperty: 'pagerank'})
YIELD nodePropertiesWritten
RETURN nodePropertiesWritten;

// 4b. Louvain berbobot → m.komunitas_louvain (kelompok musisi yang rapat berkolaborasi)
//     concurrency: 1 = dihitung satu thread, supaya hasil komunitas SELALU sama setiap kali dijalankan.
CALL gds.louvain.write('kolaborasi', {relationshipWeightProperty: 'bobot', writeProperty: 'komunitas_louvain', concurrency: 1})
YIELD communityCount
RETURN communityCount;

// 4c. Betweenness → m.betweenness (seberapa sering menjadi penghubung antar-musisi lain)
CALL gds.betweenness.write('kolaborasi', {writeProperty: 'betweenness'})
YIELD nodePropertiesWritten
RETURN nodePropertiesWritten;

// ============================================================ 5. RAPIKAN HASIL
// 5a. Musisi tanpa kolaborasi sama sekali: nilai 0 dan tidak masuk komunitas mana pun.
MATCH (m:Musisi)
WHERE NOT (m)-[:KOLABORASI]-()
SET m.pagerank = 0.0,
    m.betweenness = 0.0,
    m.komunitas_louvain = null;

// 5b. Nomori komunitas 1, 2, 3, … dari yang anggotanya paling banyak (ID asli Louvain berupa angka acak).
//     Musisi tanpa komunitas diberi -1.
MATCH (m:Musisi)
SET m.komunitas = -1;

MATCH (m:Musisi)
WHERE m.komunitas_louvain IS NOT NULL
WITH m.komunitas_louvain AS id_louvain, count(m) AS anggota
ORDER BY anggota DESC, id_louvain
WITH collect(id_louvain) AS urutan
UNWIND range(1, size(urutan)) AS nomor
MATCH (m:Musisi {komunitas_louvain: urutan[nomor - 1]})
SET m.komunitas = nomor;

// 5c. Genre komunitas = genre lagu yang paling sering melibatkan anggota komunitas itu (pola *1..2 yang sama).
MATCH (m:Musisi)-[:MENCIPTAKAN|MEMBAWAKAN|MEREKAM*1..2]->(l:Lagu)
WHERE m.komunitas > 0
WITH DISTINCT m, l
WITH m.komunitas AS komunitas, l.genre AS genre, count(*) AS jumlah
ORDER BY komunitas, jumlah DESC, genre
WITH komunitas, collect(genre)[0] AS genre_terbanyak
MATCH (m:Musisi {komunitas: komunitas})
SET m.komunitas_genre = genre_terbanyak;

MATCH (m:Musisi)
WHERE m.komunitas = -1
SET m.komunitas_genre = null;

// ============================================================ 6. HAPUS BANTUAN
// Hasil sudah tersimpan di node Musisi; relationship bantu dan proyeksi tidak diperlukan lagi.
MATCH (m:Musisi)
SET m.komunitas_louvain = null;

MATCH ()-[k:KOLABORASI]->()
DELETE k;

CALL gds.graph.drop('kolaborasi', false) YIELD graphName
RETURN graphName;
