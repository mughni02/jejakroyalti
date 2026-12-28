# Laporan evaluasi 3 pertanyaan uji — `anthropic/claude-haiku-5.5`

Dibuat 2026-12-27 23:25. Kunci jawaban: `eval/hasil/acuan.json` (Cypher langsung ke Neo4j).
Penilaian otomatis mengecek fakta kunci di teks jawaban. Kolom Cypher hanya berarti kueri bisa dijalankan, belum tentu logikanya benar. Kolom **Narasi setia pada data?** diisi manual oleh kelompok. Data lisensi, pemutaran, sengketa, dan nilai rupiah adalah simulasi.

| Pertanyaan | Cypher jalan tanpa error? | Data cocok dengan acuan? | Narasi setia pada data? | Konsistensi | Biaya rata-rata | Waktu rata-rata |
|---|---|---|---|---|---|---|
| Q1 | ✅ 5, ⚠️ 0, ❌ 0 | sama 1, sebagian 4, salah/gagal 0 (fakta 16/20) | _(isi manual)_ | 1/5 | $0.0039 | 9.9 dtk |
| Q2 | ✅ 5, ⚠️ 0, ❌ 0 | sama 5, sebagian 0, salah/gagal 0 (fakta 40/40) | _(isi manual)_ | 5/5 | $0.0038 | 10.8 dtk |
| Q3 | ✅ 5, ⚠️ 0, ❌ 0 | sama 5, sebagian 0, salah/gagal 0 (fakta 30/30) | _(isi manual)_ | 5/5 | $0.0059 | 16.1 dtk |

Total biaya evaluasi ini: **$0.0682** (15 run).

## Q1

> Lagu Bengawan Solo sudah dicover berapa kali, termasuk cover dari cover? Cover mana yang belum punya lisensi aktif, dan berapa kali cover itu diputar di tempat usaha Pekanbaru pada November 2026?

| Fakta kunci | Acuan | Muncul di jawaban |
|---|---|---|
| Jumlah cover | 9 | 5/5 |
| Generasi terdalam | 3 | 5/5 |
| Cover tanpa lisensi: Bengawan Solo (Versi Folk) | Lentera Sore, Fikri Harahap | 5/5 |
| Jumlah putar November cover itu | 19 | 1/5 |

### Q1 run 1
Fakta 4/4; alat: cari_entitas, jalankan_cypher, jalankan_cypher, jalankan_cypher; $0.0041; 9.7 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Menghitung seluruh cover lagu **Bengawan Solo** (termasuk cover dari cover), mencari cover yang belum punya lisensi cover aktif, dan menghitung pemutarannya di tempat usaha pada **November 2026**.

### Langkah penelusuran
1. **Pencarian entitas**: mencocokkan "Bengawan Solo" di label Lagu. Hasilnya satu lagu, status hak berpencipta.
2. **Variable-length path**: menelusuri rantai `COVER_DARI` dari rekaman asli hingga 5 generasi. Hasilnya 9 cover dengan generasi terdalam 3.
3. **Pola negatif**: mencari rekaman cover dari lagu berpencipta yang tidak memiliki `Lisensi` cover berstatus aktif yang mengizinkannya.
4. **Agregasi pemutaran**: menjumlahkan relasi `MEMUTAR` bulan 2026-11 untuk rekaman cover tersebut.

### Hasil
- **Jumlah cover Bengawan Solo: 9** (generasi terdalam: 3, termasuk cover dari cover).
- **Cover tanpa lisensi cover aktif: 1 rekaman**
  - **Bengawan Solo (Versi Folk)** (SR-0035), dibawakan oleh Lentera Sore dan Fikri Harahap.
- **Pemutaran November 2026**: cover tersebut diputar di **4 tempat usaha** dengan total **19 kali**.

### Catatan
Data lisensi, pemutaran, dan jumlah cover ini adalah simulasi dari basis data prototipe, bukan nasihat hukum. Pencarian cover mengikuti relasi `COVER_DARI` yang tercatat, sehingga cover yang tidak tercatat di graf tidak ikut terhitung. Jika ingin nilai rupiah dari pemutaran tersebut, saya perlu memeriksa estimasi royalti per tempat usaha.

```cypher
// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', 'Bengawan^2 Bengawan~1 Solo^2 Solo~1') YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5
```
```cypher
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
MATCH path = (c:Rekaman)-[:COVER_DARI*1..5]->(asli)
RETURN count(c) AS jumlah_cover, max(length(path)) AS generasi_terdalam
```
```cypher
MATCH (c:Rekaman {jenis: 'cover'})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id, status_hak: 'berpencipta'})
WHERE NOT (:Lisensi {jenis: 'cover', status: 'aktif'})-[:MENGIZINKAN]->(c)
OPTIONAL MATCH (x:Musisi)-[:MEMBAWAKAN]->(c)
RETURN c.rekaman_id AS rekaman_id, c.judul AS cover, collect(x.nama) AS penyanyi, c
LIMIT 50
```
```cypher
MATCH (p:Pengguna)-[m:MEMUTAR {bulan: '2026-11'}]->(c:Rekaman {rekaman_id: $rekaman_id})
RETURN c.judul AS cover, count(p) AS jumlah_tempat, sum(m.jumlah) AS total_putar
```

</details>

### Q1 run 2
Fakta 3/4; alat: cari_entitas, jalankan_cypher, jalankan_cypher; $0.0032; 8.8 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Pertanyaan ini menanyakan jumlah cover lagu **Bengawan Solo** (`lagu_id` 66bd7b66-…, status hak berpencipta), termasuk cover dari cover. Juga ditanyakan cover mana yang belum punya lisensi cover aktif, dan berapa kali cover itu diputar di tempat usaha Pekanbaru pada 2026-11.

### Langkah penelusuran
1. **Pencarian entitas**: `cari_entitas` menemukan satu kandidat lagu, Bengawan Solo.
2. **Variable-length path**: mencari rekaman yang `COVER_DARI` rekaman asli, sampai 5 tingkat, lalu menghitung jumlahnya dan kedalaman generasinya.
3. **Filter lisensi dan agregasi**: mencari cover tanpa relasi `MENGIZINKAN` dari lisensi cover yang aktif, lalu menjumlahkan `MEMUTAR` untuk bulan 2026-11 dan mengambil penyanyinya lewat `MEMBAWAKAN`.

### Hasil
- **Total cover: 9** rekaman, dengan generasi terdalam **3** (cover dari cover dari cover).
- **Cover tanpa lisensi cover aktif: 1**
  | Cover | Generasi | Penyanyi | Diputar Nov 2026 |
  |---|---|---|---|
  | Bengawan Solo (Versi Folk) | 2 | Lentera Sore, Fikri Harahap | 38 kali |

### Catatan
Data lisensi, pemutaran, dan rupiah dalam jawaban ini adalah simulasi, bukan nasihat hukum. Jumlah 38 putar dihitung dari relasi MEMUTAR bulan 2026-11 yang tercatat; saya tidak menghitung nilai rupiahnya karena tidak diminta. Cover ini hanya terdaftar sebagai turunan dari Bengawan Solo, sehingga kalau ada cover generasi lain yang tidak tercatat di graf, jumlahnya bisa berbeda.

```cypher
// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', 'Bengawan^2 Bengawan~1 Solo^2 Solo~1') YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5
```
```cypher
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
MATCH path = (c:Rekaman)-[:COVER_DARI*1..5]->(asli)
RETURN count(c) AS jumlah_cover, max(length(path)) AS generasi_terdalam
```
```cypher
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
MATCH path = (c:Rekaman {jenis: 'cover'})-[:COVER_DARI*1..5]->(asli)
WHERE NOT (:Lisensi {status: 'aktif', jenis: 'cover'})-[:MENGIZINKAN]->(c)
OPTIONAL MATCH (x:Musisi)-[:MEMBAWAKAN]->(c)
OPTIONAL MATCH (p:Pengguna)-[m:MEMUTAR {bulan: '2026-11'}]->(c)
RETURN c.judul AS cover, length(path) AS generasi, collect(DISTINCT x.nama) AS penyanyi, sum(m.jumlah) AS putar_nov_2026, c
LIMIT 50
```

</details>

### Q1 run 3
Fakta 3/4; alat: cari_entitas, jalankan_cypher, jalankan_cypher, jalankan_cypher, jalankan_cypher, jalankan_cypher; $0.0046; 11.5 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Menghitung cover lagu *Bengawan Solo* termasuk cover dari cover, mencari cover yang belum punya lisensi cover aktif, dan melihat berapa kali cover tersebut diputar di tempat usaha Pekanbaru pada November 2026 (2026-11).

### Langkah penelusuran
1. **cari_entitas** ("Bengawan Solo", label Lagu): ditemukan satu lagu berpencipta, ID `66bd7b66-…`.
2. **Cypher variable-length** (`COVER_DARI*1..5`) menelusuri rantai cover dari rekaman asli: 9 cover, kedalaman generasi terdalam 3.
3. **Cypher pola negatif** (`WHERE NOT (…MENGIZINKAN…)`): mencari cover tanpa lisensi cover aktif.
4. **Cypher daftar cover** untuk melihat seluruh rantai cover beserta ID-nya.
5. **Cypher multi-hop + agregasi** pada relasi `MEMUTAR` bulan 2026-11 untuk rekaman cover yang tidak berlisensi.

### Hasil
- **Jumlah cover *Bengawan Solo*: 9** (termasuk cover dari cover), dengan generasi terdalam 3.
- **Cover yang belum punya lisensi cover aktif: 1**
  | Cover | Penyanyi | Diputar di Pekanbaru (Nov 2026) |
  |---|---|---|
  | Bengawan Solo (Versi Folk) | Lentera Sore, Fikri Harahap | 4 kali |
- Pemutaran 4 kali itu seluruhnya di **Hotel Kota Bertuah** (Sukajadi).

### Catatan
Data lisensi, pemutaran, dan nilai rupiah dalam aplikasi ini adalah simulasi, bukan nasihat hukum. Hasil hanya mencakup data yang tersedia di graf; pemutaran di tempat usaha lain pada November 2026 tidak tercatat untuk cover ini. Jika perlu estimasi rupiah royalti Hotel Kota Bertuah, saya dapat menjalankan simulasi estimasi royalti.

```cypher
// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', 'Bengawan^2 Bengawan~1 Solo^2 Solo~1') YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5
```
```cypher
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
MATCH path = (c:Rekaman)-[:COVER_DARI*1..5]->(asli)
RETURN count(c) AS jumlah_cover, max(length(path)) AS generasi_terdalam
```
```cypher
MATCH (c:Rekaman {jenis: 'cover'})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id, status_hak: 'berpencipta'})
WHERE NOT (:Lisensi {jenis: 'cover', status: 'aktif'})-[:MENGIZINKAN]->(c)
OPTIONAL MATCH (x:Musisi)-[:MEMBAWAKAN]->(c)
RETURN c.judul AS cover, collect(x.nama) AS penyanyi
LIMIT 50
```
```cypher
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
MATCH (c:Rekaman)-[:COVER_DARI*1..5]->(asli)
RETURN c.rekaman_id AS id, c.judul AS cover, c.jenis AS jenis
LIMIT 50
```
```cypher
MATCH (c:Rekaman {rekaman_id: 'SR-0037'})
MATCH (p:Pengguna)-[m:MEMUTAR {bulan: '2026-11'}]->(c)
RETURN c.judul AS cover, p.nama AS tempat, p.kecamatan AS kecamatan, m.jumlah AS jumlah_putar
ORDER BY jumlah_putar DESC
LIMIT 50
```
```cypher
MATCH (c:Rekaman {rekaman_id: 'SR-0037'})
MATCH (p:Pengguna)-[m:MEMUTAR {bulan: '2026-11'}]->(c)
RETURN sum(m.jumlah) AS total_putar_nov_2026, count(p) AS jumlah_tempat
```

</details>

### Q1 run 4
Fakta 3/4; alat: cari_entitas, jalankan_cypher, jalankan_cypher, jalankan_cypher; $0.0045; 11.0 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Pertanyaan ini menanyakan jumlah cover lagu **Bengawan Solo** (termasuk cover dari cover), cover yang belum punya lisensi cover aktif, dan jumlah putarnya di tempat usaha pada November 2026 (2026-11).

### Langkah penelusuran
1. **Pencarian entitas**: mencari "Bengawan Solo" bertipe Lagu. Hasilnya tunggal (status hak: berpencipta).
2. **Variable-length path**: menelusuri rantai `COVER_DARI` dari rekaman turunan ke rekaman asli, hingga 5 tingkat, untuk menghitung semua cover dan kedalaman generasinya.
3. **Filter lisensi dan agregasi**: memilih cover yang tidak dimasukkan dalam `MENGIZINKAN` oleh lisensi `cover` yang aktif. Lalu menghitung penyanyi (`MEMBAWAKAN`) dan total putar November 2026 (`MEMUTAR`) dari semua tempat usaha.

### Hasil
- **Jumlah cover: 9**, dengan generasi terdalam **3** (cover dari cover dari cover).
- **Cover tanpa lisensi cover aktif: 1 rekaman**

| Rekaman | Penyanyi | Generasi | Diputar Nov 2026 |
|---|---|---|---|
| Bengawan Solo (Versi Folk) (SR-0035) | Lentera Sore, Fikri Harahap | 2 | 38 kali |

Cover ini berada pada generasi kedua. Total 38 putar adalah jumlah dari seluruh tempat usaha dalam data, bukan satu tempat tertentu. Saya belum memeriksa per tempat usaha.

### Catatan
Data lisensi, pemutaran, dan rupiah dalam jawaban ini adalah simulasi dan bukan nasihat hukum. Kueri hanya menelusuri cover dengan rantai `COVER_DARI` yang tercatat, dan tidak menghitung nilai rupiah.

```cypher
// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', 'Bengawan^2 Bengawan~1 Solo^2 Solo~1') YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5
```
```cypher
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
MATCH path = (c:Rekaman)-[:COVER_DARI*1..5]->(asli)
RETURN count(c) AS jumlah_cover, max(length(path)) AS generasi_terdalam
```
```cypher
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
MATCH path = (c:Rekaman)-[:COVER_DARI*1..5]->(asli)
WHERE NOT (:Lisensi {status: 'aktif'})-[:MENGIZINKAN]->(c)
OPTIONAL MATCH (x:Musisi)-[:MEMBAWAKAN]->(c)
OPTIONAL MATCH (c)-[:MEREKAM]->(lagu:Lagu)
OPTIONAL MATCH (p:Pengguna)-[m:MEMUTAR {bulan: '2026-11'}]->(c)
RETURN c.rekaman_id AS rekaman_id, c.judul AS cover, collect(DISTINCT x.nama) AS penyanyi, length(path) AS generasi, sum(m.jumlah) AS putar_nov_2026
LIMIT 50
```
```cypher
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
MATCH path = (c:Rekaman)-[:COVER_DARI*1..5]->(asli)
WHERE NOT (:Lisensi {jenis: 'cover', status: 'aktif'})-[:MENGIZINKAN]->(c)
OPTIONAL MATCH (x:Musisi)-[:MEMBAWAKAN]->(c)
OPTIONAL MATCH (p:Pengguna)-[m:MEMUTAR {bulan: '2026-11'}]->(c)
RETURN c.rekaman_id AS rekaman_id, c.judul AS cover, collect(DISTINCT x.nama) AS penyanyi, min(length(path)) AS generasi, sum(m.jumlah) AS putar_nov_2026
LIMIT 50
```

</details>

### Q1 run 5
Fakta 3/4; alat: cari_entitas, jalankan_cypher, jalankan_cypher; $0.0032; 8.6 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Pertanyaan ini menanyakan jumlah cover lagu **Bengawan Solo** (lagu berpencipta, ID `66bd7b66-...`), termasuk cover dari cover. Lalu ditanyakan cover mana yang belum punya lisensi cover aktif, dan berapa kali cover itu diputar di tempat usaha pada November 2026.

### Langkah penelusuran
1. **Pencarian entitas (`cari_entitas`)**: mencari "Bengawan Solo" dengan label Lagu. Hasilnya satu kandidat yang cocok persis.
2. **Traversal variabel-panjang (`jalankan_cypher`)**: menelusuri rantai `COVER_DARI*1..5` dari rekaman asli menuju cover dan cover dari cover. Hasilnya 9 cover, dengan generasi terdalam 3.
3. **Filter lisensi dan agregasi (`jalankan_cypher`)**: memfilter cover yang tidak dimengizinkan oleh lisensi cover aktif, lalu mengambil penyanyinya dan total pemutaran `MEMUTAR` bulan 2026-11.

### Hasil
- **Jumlah cover Bengawan Solo: 9**, termasuk cover dari cover, dengan generasi terdalam 3.
- **Cover tanpa lisensi cover aktif: 1**

| Cover | ID Rekaman | Generasi | Penyanyi | Diputar Nov 2026 |
|---|---|---|---|---|
| Bengawan Solo (Versi Folk) | SR-0035 | 2 | Lentera Sore, Fikri Harahap | 38 kali |

Cover ini diputar **38 kali** pada November 2026 di seluruh tempat usaha.

### Catatan
Data lisensi, pemutaran, dan rupiah di sini adalah simulasi dan bukan nasihat hukum. Angka 38 adalah total seluruh tempat usaha dalam data, belum dipisahkan per tempat. Jika perlu nilai rupiah atau rincian per tempat usaha, saya bisa menjalankan estimasi royalti per tempat.

```cypher
// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', 'Bengawan^2 Bengawan~1 Solo^2 Solo~1') YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5
```
```cypher
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
MATCH path = (c:Rekaman)-[:COVER_DARI*1..5]->(asli)
RETURN count(c) AS jumlah_cover, max(length(path)) AS generasi_terdalam
```
```cypher
MATCH (asli:Rekaman {jenis: 'asli'})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
MATCH path = (c:Rekaman)-[:COVER_DARI*1..5]->(asli)
WHERE NOT (:Lisensi {status: 'aktif', jenis: 'cover'})-[:MENGIZINKAN]->(c)
OPTIONAL MATCH (x:Musisi)-[:MEMBAWAKAN]->(c)
OPTIONAL MATCH (p:Pengguna)-[m:MEMUTAR {bulan: '2026-11'}]->(c)
RETURN c.judul AS cover, c.rekaman_id AS rekaman_id, length(path) AS generasi, collect(DISTINCT x.nama) AS penyanyi, sum(m.jumlah) AS putar_nov_2026
```

</details>

## Q2

> Kopi Kampus Tuah Madani banyak memutar lagu pada November 2026. Siapa saja pemegang hak (pencipta, penyanyi, label) yang berhak atas royaltinya, berapa estimasi bagian masing-masing, dan lewat LMK mana disalurkan?

| Fakta kunci | Acuan | Muncul di jawaban |
|---|---|---|
| Dana royalti bulan itu (Rp) | 275000 | 5/5 |
| Pencipta bagian terbesar | Eross Candra (Rp11810) | 5/5 |
| Nominal pencipta terbesar | 11810 | 5/5 |
| Penyanyi bagian terbesar | Kopi Pagi Project (Rp7662) | 5/5 |
| Nominal penyanyi terbesar | 7662 | 5/5 |
| Label bagian terbesar | Gelombang Suara Rekaman (Rp9082) | 5/5 |
| Nominal label terbesar | 9082 | 5/5 |
| LMK penyalur | LMK Nada Pertiwi, LMK Insan Panggung, LMK Rekam Nusantara | 5/5 |

### Q2 run 1
Fakta 8/8; alat: cari_entitas, estimasi_royalti; $0.0038; 10.3 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Kopi Kampus Tuah Madani (PG-005, kafe di Kecamatan Tuah Madani) ingin tahu siapa saja yang berhak atas royalti dari pemutaran lagu pada November 2026, berapa bagian masing-masing, dan melalui LMK mana dana disalurkan.

### Langkah penelusuran
1. **Pencarian entitas**: mencocokkan nama "Kopi Kampus Tuah Madani" dan menemukan PG-005 sebagai kecocokan paling tepat.
2. **Estimasi royalti** (PG-005, 2026-11): menghitung dana bulanan dari lisensi pengumuman, membaginya ke rekaman sesuai jumlah putar, lalu menelusuri pencipta, pelaku, dan label melalui relasi graf (MEREKAM, MEMBAWAKAN, MERILIS, COVER_DARI, SAMPLING_DARI, ANGGOTA).

### Hasil
**Ringkasan:**
- Dana bulanan: **Rp275.000** (lisensi LP/2026/0005, Rp3.300.000/tahun ÷ 12), status tersalurkan.
- Total pemutaran: 489 kali dari 41 rekaman (33 cover, 5 asli, 3 sampling; 4 rekaman lagu EBT).
- Hak cipta Rp137.500 dan hak terkait Rp137.500.
- Ada 81 penerima dan 10 rekaman bermasalah (lihat Catatan).

**Penerima terbesar (dari 81 penerima):**

| Penerima | Peran | Jenis hak | Estimasi (Rp) | LMK penyalur |
|---|---|---|---|---|
| Negara (ekspresi budaya tradisional) | Pencipta | Hak cipta | 17.152 | LMKN (simulasi) |
| Eross Candra | Pencipta | Hak cipta | 11.810 | LMK Nada Pertiwi |
| Guruh Sukarno Putra | Pencipta | Hak cipta | 9.841 | LMK Swara Cipta |
| Melly Goeslaw | Pencipta | Hak cipta | 9.841 | LMK Nada Pertiwi |
| Gelombang Suara Rekaman | Label (produser) | Hak terkait | 9.082 | LMK Rekam Nusantara |
| Ariel | Pencipta | Hak cipta | 8.436 | LMK Nada Pertiwi |
| Budi Doremi | Pencipta | Hak cipta | 8.154 | LMK Nada Pertiwi |
| Rekam Teduh Records | Label (produser) | Hak terkait | 7.873 | Ditahan di LMKN |
| Kopi Pagi Project | Penyanyi/pelaku | Hak terkait | 7.662 | LMK Insan Panggung |
| Piyu | Pencipta | Hak cipta | 7.311 | LMK Nada Pertiwi |

**Penerima per kelompok (contoh):**
- **Pencipta (hak cipta)**: Eross Candra, Guruh Sukarno Putra, Melly Goeslaw, Ariel, Budi Doremi, Piyu, Dee Lestari, James F. Sundah, Obbie Messakh, Gesang Martohartono, Ahmad Dhani, Bebi Romeo, dan lainnya.
- **Penyanyi/pelaku (hak terkait)**: Kopi Pagi Project, Wulan Nugroho, Intan Nugroho, Nabila Ramadhan, Chrisye, Rumah Nada Rumbai, dan lainnya.
- **Label/produser (hak terkait)**: Gelombang Suara Rekaman, Rekam Teduh Records, Selasih Musik Mandiri, Senandung Digital, Musica Studios, Ruang Nada Indie, dan lainnya.

**Penyaluran per LMK:**

| LMK | Estimasi (Rp) |
|---|---|
| LMK Nada Pertiwi | 90.543 |
| LMK Insan Panggung | 63.745 |
| LMK Rekam Nusantara | 44.568 |
| Ditahan di LMKN (belum anggota LMK) | 29.875 |
| LMK Swara Cipta | 29.117 |
| LMKN (simulasi) | 17.152 |

### Catatan
Semua data lisensi, pemutaran, dan rupiah di atas adalah simulasi dan bukan nasihat hukum. Dari 41 rekaman, 10 tercatat bermasalah: 9 cover tanpa lisensi cover aktif, dan 1 sampling tanpa izin (Hujan di Bandar Serai). Sebagian besar cover bermasalah itu menjadi sumber bagian pencipta maupun pelaku/label di atas. Daftar 81 penerima hanya ditampilkan sebagian (10 teratas dan contoh per kelompok), dan penerima yang belum terdaftar sebagai anggota LMK ditahan di LMKN.

```cypher
// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', 'Kopi^2 Kopi~1 Kampus^2 Kampus~1 Tuah^2 Tuah~1 Madani^2 Madani~1') YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5
```
```cypher
// Lisensi pengumuman milik tempat itu (dasar dana royalti)
MATCH (p:Pengguna {pengguna_id: $pengguna_id})-[:MEMEGANG]->(lis:Lisensi {jenis: 'pengumuman'})
RETURN lis.no_lisensi AS no_lisensi, lis.status AS status, lis.nilai_rp AS nilai_rp,
       lis.berlaku_dari AS berlaku_dari, lis.berlaku_hingga AS berlaku_hingga
```
```cypher
// 1) Rekaman yang diputar tempat itu pada bulan tersebut
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, r.jenis AS jenis, sum(m.jumlah) AS jumlah
ORDER BY jumlah DESC, judul
```
```cypher
// 2) Rekaman yang disampling (untuk rekaman jenis sampling)
MATCH (r:Rekaman)-[:SAMPLING_DARI]->(asal:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, asal.rekaman_id AS asal_id
```
```cypher
// 3) Lagu yang direkam tiap rekaman
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, l.lagu_id AS lagu_id, l.judul AS judul, l.status_hak AS status_hak
```
```cypher
// 4) Pencipta tiap lagu + LMK hak ciptanya
MATCH (c:Musisi)-[k:MENCIPTAKAN]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids
OPTIONAL MATCH (c)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_cipta'})
RETURN l.lagu_id AS lagu_id, c.musisi_id AS pihak_id, c.nama AS nama, k.porsi AS porsi, lmk.nama AS lmk
```
```cypher
// 5) Penerbit tiap lagu (hanya dicatat sebagai pengelola)
MATCH (p:Penerbit)-[:MENERBITKAN]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids
RETURN l.lagu_id AS lagu_id, p.nama AS nama
```
```cypher
// 6) Pelaku tiap rekaman + LMK pelaku
MATCH (x:Musisi)-[:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (x)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_terkait_pelaku'})
RETURN r.rekaman_id AS rekaman_id, x.musisi_id AS pihak_id, x.nama AS nama, x.tipe AS tipe, lmk.nama AS lmk
```
```cypher
// 7) Label tiap rekaman + LMK produser
MATCH (lb:Label)-[:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (lb)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_terkait_produser'})
RETURN r.rekaman_id AS rekaman_id, lb.label_id AS pihak_id, lb.nama AS nama, lmk.nama AS lmk
```
```cypher
// 8) Rekaman cover/sampling yang punya lisensi aktif dengan jenis yang sama
MATCH (lis:Lisensi {status: 'aktif'})-[:MENGIZINKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids AND lis.jenis = r.jenis
RETURN DISTINCT r.rekaman_id AS rekaman_id
```
```cypher
// Rekaman yang paling sering diputar tempat itu pada bulan tersebut
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
RETURN r.rekaman_id AS id, sum(m.jumlah) AS jumlah
ORDER BY jumlah DESC
LIMIT $maks
```
```cypher
// Tempat usaha → rekaman yang diputar → lagu
MATCH (p:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)-[mr:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN p, m, r, mr, l
```
```cypher
// Pencipta lagu (hak cipta) → LMK hak cipta
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[mc:MENCIPTAKAN]-(c:Musisi)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (c)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN l, mc, c, a, k
```
```cypher
// Pelaku/penyanyi rekaman (hak terkait) → LMK pelaku
MATCH (x:Musisi)-[b:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (x)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_pelaku'})
RETURN x, b, r, a, k
```
```cypher
// Label perilis rekaman (hak terkait) → LMK produser
MATCH (lb:Label)-[mr:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (lb)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_produser'})
RETURN lb, mr, r, a, k
```

</details>

### Q2 run 2
Fakta 8/8; alat: cari_entitas, estimasi_royalti; $0.0037; 10.6 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Kamu ingin tahu siapa saja pemegang hak yang berhak atas royalti pemutaran Kopi Kampus Tuah Madani (PG-005) pada November 2026, berapa estimasi bagian tiap pihak, dan LMK mana yang menyalurkannya.

### Langkah penelusuran
1. **Pencarian entitas**: mencocokkan "Kopi Kampus Tuah Madani" dengan tempat usaha. Kandidat teratas dan paling cocok adalah PG-005.
2. **Estimasi royalti**: memanggil alat estimasi untuk PG-005 pada 2026-11. Alat ini menelusuri pemutaran rekaman, lisensi, relasi pencipta, pelaku, dan produser, lalu membagi dananya per LMK. Jalur yang dilewati mencakup MEMUTAR → REKAMAN → MEREKAM → LAGU → MENCIPTAKAN/MEMBAWAKAN/MERILIS, serta ANGGOTA ke LMK.

### Hasil
**Ringkasan dana (simulasi)**
- Dana bulanan: **Rp275.000** (lisensi LP/2026/0005, Rp3.300.000/tahun ÷ 12), status tersalurkan.
- Total pemutaran: 489 kali dari 41 rekaman (33 cover, 5 asli, 3 sampling; 4 rekaman lagu EBT).
- Pembagian: hak cipta Rp137.500 dan hak terkait Rp137.500 (masing-masing 50%).
- Jumlah penerima: 81 pihak.

**Penerima terbesar (contoh, bukan daftar lengkap)**

| Penerima | Peran | Estimasi (Rp) | LMK penyalur |
|---|---|---|---|
| Negara (ekspresi budaya tradisional) | Pencipta | 17.152 | LMKN (simulasi) |
| Eross Candra | Pencipta | 11.810 | LMK Nada Pertiwi |
| Guruh Sukarno Putra | Pencipta | 9.841 | LMK Swara Cipta |
| Melly Goeslaw | Pencipta | 9.841 | LMK Nada Pertiwi |
| Gelombang Suara Rekaman | Label (produser) | 9.082 | LMK Rekam Nusantara |
| Ariel | Pencipta | 8.436 | LMK Nada Pertiwi |
| Budi Doremi | Pencipta | 8.154 | LMK Nada Pertiwi |
| Rekam Teduh Records | Label (produser) | 7.873 | Ditahan di LMKN (belum anggota LMK) |
| Kopi Pagi Project | Penyanyi (pelaku) | 7.662 | LMK Insan Panggung |
| Wulan Nugroho | Penyanyi (pelaku) | 7.170 | Ditahan di LMKN |
| Intan Nugroho | Penyanyi (pelaku) | 5.483 | LMK Insan Panggung |
| Nabila Ramadhan | Penyanyi (pelaku) | 5.483 | LMK Insan Panggung |
| Chrisye | Penyanyi (pelaku) | 4.640 | LMK Insan Panggung |

**Penyaluran per LMK (nominal)**
- LMK Nada Pertiwi: Rp90.543
- LMK Insan Panggung: Rp63.745
- LMK Rekam Nusantara: Rp44.568
- Ditahan di LMKN (belum anggota LMK): Rp29.875
- LMK Swara Cipta: Rp29.117
- LMKN (simulasi): Rp17.152

**Pemutaran bermasalah**: 10 rekaman tercatat tanpa lisensi yang sesuai, sebagian besar cover tanpa lisensi cover aktif (misalnya "Menghapus Jejakmu (Cover Piano)" 23 kali putar) dan satu sampling tanpa izin ("Hujan di Bandar Serai", 7 kali). Dana royalti hak terkait dari rekaman ini tetap dihitung dalam simulasi, dan sebagian pencipta lagu asli ikut menerima bagian.

### Catatan
Semua angka rupiah, lisensi, pemutaran, dan status pelanggaran adalah hasil simulasi dari data prototipe, bukan nasihat hukum. Daftar penerima yang ditampilkan hanya sebagian dari 81 penerima; daftar lengkapnya tersedia di hasil alat estimasi.

```cypher
// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', 'Kopi^2 Kopi~1 Kampus^2 Kampus~1 Tuah^2 Tuah~1 Madani^2 Madani~1') YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5
```
```cypher
// Lisensi pengumuman milik tempat itu (dasar dana royalti)
MATCH (p:Pengguna {pengguna_id: $pengguna_id})-[:MEMEGANG]->(lis:Lisensi {jenis: 'pengumuman'})
RETURN lis.no_lisensi AS no_lisensi, lis.status AS status, lis.nilai_rp AS nilai_rp,
       lis.berlaku_dari AS berlaku_dari, lis.berlaku_hingga AS berlaku_hingga
```
```cypher
// 1) Rekaman yang diputar tempat itu pada bulan tersebut
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, r.jenis AS jenis, sum(m.jumlah) AS jumlah
ORDER BY jumlah DESC, judul
```
```cypher
// 2) Rekaman yang disampling (untuk rekaman jenis sampling)
MATCH (r:Rekaman)-[:SAMPLING_DARI]->(asal:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, asal.rekaman_id AS asal_id
```
```cypher
// 3) Lagu yang direkam tiap rekaman
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, l.lagu_id AS lagu_id, l.judul AS judul, l.status_hak AS status_hak
```
```cypher
// 4) Pencipta tiap lagu + LMK hak ciptanya
MATCH (c:Musisi)-[k:MENCIPTAKAN]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids
OPTIONAL MATCH (c)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_cipta'})
RETURN l.lagu_id AS lagu_id, c.musisi_id AS pihak_id, c.nama AS nama, k.porsi AS porsi, lmk.nama AS lmk
```
```cypher
// 5) Penerbit tiap lagu (hanya dicatat sebagai pengelola)
MATCH (p:Penerbit)-[:MENERBITKAN]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids
RETURN l.lagu_id AS lagu_id, p.nama AS nama
```
```cypher
// 6) Pelaku tiap rekaman + LMK pelaku
MATCH (x:Musisi)-[:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (x)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_terkait_pelaku'})
RETURN r.rekaman_id AS rekaman_id, x.musisi_id AS pihak_id, x.nama AS nama, x.tipe AS tipe, lmk.nama AS lmk
```
```cypher
// 7) Label tiap rekaman + LMK produser
MATCH (lb:Label)-[:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (lb)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_terkait_produser'})
RETURN r.rekaman_id AS rekaman_id, lb.label_id AS pihak_id, lb.nama AS nama, lmk.nama AS lmk
```
```cypher
// 8) Rekaman cover/sampling yang punya lisensi aktif dengan jenis yang sama
MATCH (lis:Lisensi {status: 'aktif'})-[:MENGIZINKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids AND lis.jenis = r.jenis
RETURN DISTINCT r.rekaman_id AS rekaman_id
```
```cypher
// Rekaman yang paling sering diputar tempat itu pada bulan tersebut
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
RETURN r.rekaman_id AS id, sum(m.jumlah) AS jumlah
ORDER BY jumlah DESC
LIMIT $maks
```
```cypher
// Tempat usaha → rekaman yang diputar → lagu
MATCH (p:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)-[mr:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN p, m, r, mr, l
```
```cypher
// Pencipta lagu (hak cipta) → LMK hak cipta
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[mc:MENCIPTAKAN]-(c:Musisi)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (c)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN l, mc, c, a, k
```
```cypher
// Pelaku/penyanyi rekaman (hak terkait) → LMK pelaku
MATCH (x:Musisi)-[b:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (x)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_pelaku'})
RETURN x, b, r, a, k
```
```cypher
// Label perilis rekaman (hak terkait) → LMK produser
MATCH (lb:Label)-[mr:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (lb)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_produser'})
RETURN lb, mr, r, a, k
```

</details>

### Q2 run 3
Fakta 8/8; alat: cari_entitas, estimasi_royalti; $0.0038; 11.5 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Kamu ingin tahu siapa saja pemegang hak (pencipta, pelaku/penyanyi, dan label/produser) yang berhak atas royalti dari pemutaran lagu di **Kopi Kampus Tuah Madani** (PG-005) pada **November 2026**, berapa estimasi bagiannya, dan melalui LMK mana dana disalurkan.

### Langkah penelusuran
1. **Pencarian entitas**: mencocokkan "Kopi Kampus Tuah Madani" dengan tempat usaha. Hasil teratas tepat sama, yaitu PG-005 (kafe, Kecamatan Tuah Madani).
2. **Estimasi royalti**: menjalankan simulasi untuk PG-005 periode 2026-11. Alat ini menelusuri lisensi, rekaman yang diputar, relasi pencipta/pelaku/produser, dan keanggotaan LMK.

### Hasil
**Ringkasan bulan November 2026**
- Dana royalti: **Rp275.000** (lisensi pengumuman LP/2026/0005, Rp3.300.000/tahun ÷ 12), status tersalurkan.
- Pemutaran: 489 kali atas 41 rekaman (33 cover, 5 asli, 3 sampling; 4 rekaman lagu ekspresi budaya tradisional).
- Pembagian: hak cipta Rp137.500 dan hak terkait Rp137.500.
- Ada 81 penerima dan 10 rekaman yang tercatat bermasalah lisensinya.

**Penerima terbesar**

| Penerima | Peran | Jenis hak | Estimasi (Rp) | LMK penyalur |
|---|---|---|---|---|
| Negara (ekspresi budaya tradisional) | Pencipta | Hak cipta | 17.152 | LMKN (simulasi) |
| Eross Candra | Pencipta | Hak cipta | 11.810 | LMK Nada Pertiwi |
| Guruh Sukarno Putra | Pencipta | Hak cipta | 9.841 | LMK Swara Cipta |
| Melly Goeslaw | Pencipta | Hak cipta | 9.841 | LMK Nada Pertiwi |
| Gelombang Suara Rekaman | Label (produser) | Hak terkait | 9.082 | LMK Rekam Nusantara |
| Ariel | Pencipta | Hak cipta | 8.436 | LMK Nada Pertiwi |
| Budi Doremi | Pencipta | Hak cipta | 8.154 | LMK Nada Pertiwi |
| Rekam Teduh Records | Label (produser) | Hak terkait | 7.873 | Ditahan di LMKN (belum anggota LMK) |
| Kopi Pagi Project | Pelaku | Hak terkait | 7.662 | LMK Insan Panggung |
| Piyu | Pencipta | Hak cipta | 7.311 | LMK Nada Pertiwi |

**Penyaluran per LMK (nominal total)**
- LMK Nada Pertiwi: Rp90.543
- LMK Insan Panggung: Rp63.745
- LMK Rekam Nusantara: Rp44.568
- Ditahan di LMKN (belum anggota LMK): Rp29.875
- LMK Swara Cipta: Rp29.117
- LMKN (simulasi): Rp17.152

Pengelompokan per peran secara umum: pencipta menerima bagian hak cipta, sedangkan pelaku (penyanyi) dan label menerima bagian hak terkait. Penyanyi dari rekaman cover hanya menerima hak terkait, bukan hak cipta. Daftar lengkap ada 81 penerima di hasil alat.

### Catatan
Data lisensi, pemutaran, dan nilai rupiah di atas adalah **simulasi** dan bukan nasihat hukum. Estimasi ini belum memperhitungkan penerbit sebagai bagian terpisah. Sejumlah rekaman cover (dan satu sampling) dicatat tidak memiliki lisensi aktif, tetapi itu hanya temuan dari data simulasi, bukan tuduhan terhadap pihak mana pun.

```cypher
// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', 'Kopi^2 Kopi~1 Kampus^2 Kampus~1 Tuah^2 Tuah~1 Madani^2 Madani~1') YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5
```
```cypher
// Lisensi pengumuman milik tempat itu (dasar dana royalti)
MATCH (p:Pengguna {pengguna_id: $pengguna_id})-[:MEMEGANG]->(lis:Lisensi {jenis: 'pengumuman'})
RETURN lis.no_lisensi AS no_lisensi, lis.status AS status, lis.nilai_rp AS nilai_rp,
       lis.berlaku_dari AS berlaku_dari, lis.berlaku_hingga AS berlaku_hingga
```
```cypher
// 1) Rekaman yang diputar tempat itu pada bulan tersebut
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, r.jenis AS jenis, sum(m.jumlah) AS jumlah
ORDER BY jumlah DESC, judul
```
```cypher
// 2) Rekaman yang disampling (untuk rekaman jenis sampling)
MATCH (r:Rekaman)-[:SAMPLING_DARI]->(asal:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, asal.rekaman_id AS asal_id
```
```cypher
// 3) Lagu yang direkam tiap rekaman
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, l.lagu_id AS lagu_id, l.judul AS judul, l.status_hak AS status_hak
```
```cypher
// 4) Pencipta tiap lagu + LMK hak ciptanya
MATCH (c:Musisi)-[k:MENCIPTAKAN]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids
OPTIONAL MATCH (c)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_cipta'})
RETURN l.lagu_id AS lagu_id, c.musisi_id AS pihak_id, c.nama AS nama, k.porsi AS porsi, lmk.nama AS lmk
```
```cypher
// 5) Penerbit tiap lagu (hanya dicatat sebagai pengelola)
MATCH (p:Penerbit)-[:MENERBITKAN]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids
RETURN l.lagu_id AS lagu_id, p.nama AS nama
```
```cypher
// 6) Pelaku tiap rekaman + LMK pelaku
MATCH (x:Musisi)-[:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (x)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_terkait_pelaku'})
RETURN r.rekaman_id AS rekaman_id, x.musisi_id AS pihak_id, x.nama AS nama, x.tipe AS tipe, lmk.nama AS lmk
```
```cypher
// 7) Label tiap rekaman + LMK produser
MATCH (lb:Label)-[:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (lb)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_terkait_produser'})
RETURN r.rekaman_id AS rekaman_id, lb.label_id AS pihak_id, lb.nama AS nama, lmk.nama AS lmk
```
```cypher
// 8) Rekaman cover/sampling yang punya lisensi aktif dengan jenis yang sama
MATCH (lis:Lisensi {status: 'aktif'})-[:MENGIZINKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids AND lis.jenis = r.jenis
RETURN DISTINCT r.rekaman_id AS rekaman_id
```
```cypher
// Rekaman yang paling sering diputar tempat itu pada bulan tersebut
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
RETURN r.rekaman_id AS id, sum(m.jumlah) AS jumlah
ORDER BY jumlah DESC
LIMIT $maks
```
```cypher
// Tempat usaha → rekaman yang diputar → lagu
MATCH (p:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)-[mr:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN p, m, r, mr, l
```
```cypher
// Pencipta lagu (hak cipta) → LMK hak cipta
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[mc:MENCIPTAKAN]-(c:Musisi)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (c)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN l, mc, c, a, k
```
```cypher
// Pelaku/penyanyi rekaman (hak terkait) → LMK pelaku
MATCH (x:Musisi)-[b:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (x)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_pelaku'})
RETURN x, b, r, a, k
```
```cypher
// Label perilis rekaman (hak terkait) → LMK produser
MATCH (lb:Label)-[mr:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (lb)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_produser'})
RETURN lb, mr, r, a, k
```

</details>

### Q2 run 4
Fakta 8/8; alat: cari_entitas, estimasi_royalti; $0.0041; 12.4 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Kopi Kampus Tuah Madani (PG-005, kafe di Kecamatan Tuah Madani) memutar 489 kali pada 2026-11 dari 41 rekaman. Pertanyaannya: siapa pencipta, penyanyi, dan label yang berhak atas royalti bulan itu, berapa bagiannya, dan melalui LMK mana dana disalurkan.

### Langkah penelusuran
1. **Pencarian entitas** (`cari_entitas`): menemukan Kopi Kampus Tuah Madani sebagai kandidat teratas (PG-005). Ada kandidat serupa, yaitu Kopi Lentera Tuah Madani (PG-012), tetapi namanya kurang cocok.
2. **Estimasi royalti** (`estimasi_royalti` untuk PG-005, 2026-11): alat ini menghitung dana dari lisensi pengumuman, membagi ke rekaman menurut jumlah putar, lalu memisahkan hak cipta dan hak terkait. Alat ini juga menelusuri rantai cover dan sampling untuk menentukan penerima dan LMK-nya.

### Hasil
**Dana bulanan:** Rp275.000 (lisensi LP/2026/0005 Rp3.300.000/tahun ÷ 12), status tersalurkan.
Hak cipta Rp137.500 dan hak terkait Rp137.500.

**Penyaluran per LMK**

| LMK | Nominal (Rp) |
|---|---|
| LMK Nada Pertiwi | 90.543 |
| LMK Insan Panggung | 63.745 |
| LMK Rekam Nusantara | 44.568 |
| Ditahan di LMKN (belum anggota LMK) | 29.875 |
| LMK Swara Cipta | 29.117 |
| LMKN (simulasi, untuk Negara) | 17.152 |

**Pencipta (hak cipta)**, contoh penerima teratas:

| Penerima | Nominal (Rp) | LMK | Catatan |
|---|---|---|---|
| Negara (ekspresi budaya tradisional) | 17.152 | LMKN | UU 28/2014 Ps. 38 |
| Eross Candra | 11.810 | LMK Nada Pertiwi | dari cover tanpa lisensi aktif |
| Guruh Sukarno Putra | 9.841 | LMK Swara Cipta | via penerbit Musica Studios |
| Melly Goeslaw | 9.841 | LMK Nada Pertiwi | dari cover tanpa lisensi aktif |
| Ariel | 8.436 | LMK Nada Pertiwi | dari cover tanpa lisensi aktif |
| Budi Doremi | 8.154 | LMK Nada Pertiwi | dari cover tanpa lisensi aktif |
| Piyu | 7.311 | LMK Nada Pertiwi | – |
| Dee Lestari | 7.030 | LMK Nada Pertiwi | dari cover tanpa lisensi aktif |
| James F. Sundah | 7.030 | LMK Nada Pertiwi | – |
| Obbie Messakh | 7.030 | LMK Swara Cipta | – |

**Penyanyi/pelaku (hak terkait)**, contoh penerima teratas:

| Penerima | Nominal (Rp) | LMK |
|---|---|---|
| Kopi Pagi Project | 7.662 | LMK Insan Panggung |
| Wulan Nugroho | 7.170 | Ditahan di LMKN |
| Intan Nugroho | 5.483 | LMK Insan Panggung |
| Nabila Ramadhan | 5.483 | LMK Insan Panggung |
| Chrisye | 4.640 | LMK Insan Panggung |
| Rumah Nada Rumbai | 4.499 | LMK Insan Panggung |

**Label/produser (hak terkait)**, contoh penerima teratas:

| Penerima | Nominal (Rp) | LMK |
|---|---|---|
| Gelombang Suara Rekaman | 9.082 | LMK Rekam Nusantara |
| Rekam Teduh Records | 7.873 | Ditahan di LMKN |
| Selasih Musik Mandiri | 7.255 | LMK Rekam Nusantara |
| Senandung Digital | 7.086 | LMK Rekam Nusantara |
| Musica Studios | 6.748 | LMK Rekam Nusantara |
| Ruang Nada Indie | 4.640 | Ditahan di LMKN |

Ada 81 penerima dalam total. Tabel di atas hanya menampilkan 30 teratas, sehingga total per peran belum bisa saya jumlahkan dari data ini.

**Pelanggaran lisensi:** 10 rekaman tercatat bermasalah. Sembilan rekaman cover berpencipta tidak punya lisensi cover aktif, dan satu rekaman sampling ("Hujan di Bandar Serai") tanpa izin. Yang paling banyak diputar adalah "Menghapus Jejakmu (Cover Piano)" (23 putaran).

### Catatan
Semua angka rupiah, lisensi, pemutaran, dan status pelanggaran adalah simulasi berdasarkan data prototipe, bukan nasihat hukum. Penerima yang ditahan di LMKN belum menjadi anggota LMK, sehingga dananya belum sampai kepada mereka.

```cypher
// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', 'Kopi^2 Kopi~1 Kampus^2 Kampus~1 Tuah^2 Tuah~1 Madani^2 Madani~1') YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5
```
```cypher
// Lisensi pengumuman milik tempat itu (dasar dana royalti)
MATCH (p:Pengguna {pengguna_id: $pengguna_id})-[:MEMEGANG]->(lis:Lisensi {jenis: 'pengumuman'})
RETURN lis.no_lisensi AS no_lisensi, lis.status AS status, lis.nilai_rp AS nilai_rp,
       lis.berlaku_dari AS berlaku_dari, lis.berlaku_hingga AS berlaku_hingga
```
```cypher
// 1) Rekaman yang diputar tempat itu pada bulan tersebut
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, r.jenis AS jenis, sum(m.jumlah) AS jumlah
ORDER BY jumlah DESC, judul
```
```cypher
// 2) Rekaman yang disampling (untuk rekaman jenis sampling)
MATCH (r:Rekaman)-[:SAMPLING_DARI]->(asal:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, asal.rekaman_id AS asal_id
```
```cypher
// 3) Lagu yang direkam tiap rekaman
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, l.lagu_id AS lagu_id, l.judul AS judul, l.status_hak AS status_hak
```
```cypher
// 4) Pencipta tiap lagu + LMK hak ciptanya
MATCH (c:Musisi)-[k:MENCIPTAKAN]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids
OPTIONAL MATCH (c)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_cipta'})
RETURN l.lagu_id AS lagu_id, c.musisi_id AS pihak_id, c.nama AS nama, k.porsi AS porsi, lmk.nama AS lmk
```
```cypher
// 5) Penerbit tiap lagu (hanya dicatat sebagai pengelola)
MATCH (p:Penerbit)-[:MENERBITKAN]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids
RETURN l.lagu_id AS lagu_id, p.nama AS nama
```
```cypher
// 6) Pelaku tiap rekaman + LMK pelaku
MATCH (x:Musisi)-[:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (x)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_terkait_pelaku'})
RETURN r.rekaman_id AS rekaman_id, x.musisi_id AS pihak_id, x.nama AS nama, x.tipe AS tipe, lmk.nama AS lmk
```
```cypher
// 7) Label tiap rekaman + LMK produser
MATCH (lb:Label)-[:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (lb)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_terkait_produser'})
RETURN r.rekaman_id AS rekaman_id, lb.label_id AS pihak_id, lb.nama AS nama, lmk.nama AS lmk
```
```cypher
// 8) Rekaman cover/sampling yang punya lisensi aktif dengan jenis yang sama
MATCH (lis:Lisensi {status: 'aktif'})-[:MENGIZINKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids AND lis.jenis = r.jenis
RETURN DISTINCT r.rekaman_id AS rekaman_id
```
```cypher
// Rekaman yang paling sering diputar tempat itu pada bulan tersebut
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
RETURN r.rekaman_id AS id, sum(m.jumlah) AS jumlah
ORDER BY jumlah DESC
LIMIT $maks
```
```cypher
// Tempat usaha → rekaman yang diputar → lagu
MATCH (p:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)-[mr:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN p, m, r, mr, l
```
```cypher
// Pencipta lagu (hak cipta) → LMK hak cipta
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[mc:MENCIPTAKAN]-(c:Musisi)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (c)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN l, mc, c, a, k
```
```cypher
// Pelaku/penyanyi rekaman (hak terkait) → LMK pelaku
MATCH (x:Musisi)-[b:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (x)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_pelaku'})
RETURN x, b, r, a, k
```
```cypher
// Label perilis rekaman (hak terkait) → LMK produser
MATCH (lb:Label)-[mr:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (lb)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_produser'})
RETURN lb, mr, r, a, k
```

</details>

### Q2 run 5
Fakta 8/8; alat: cari_entitas, estimasi_royalti; $0.0037; 9.4 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Kopi Kampus Tuah Madani (PG-005, kafe di Kecamatan Tuah Madani) ingin tahu siapa yang berhak atas royalti dari pemutaran lagu pada November 2026 (2026-11), berapa bagian masing-masing, dan melalui LMK mana penyalurannya.

### Langkah penelusuran
1. **Pencarian entitas**: mencocokkan nama "Kopi Kampus Tuah Madani" dan menemukan ID PG-005 (kandidat teratas dengan skor tertinggi).
2. **Estimasi royalti** untuk PG-005 pada 2026-11. Alat ini menghitung dana dari lisensi pengumuman, membagi dana ke rekaman sesuai jumlah putar, lalu memisahkan hak cipta dan hak terkait. Alat juga menelusuri rantai cover dan sampling sampai ke pencipta dan pelaku asli, serta menentukan LMK penyalurnya.

### Hasil
**Ringkasan bulan 2026-11**
- Dana bulanan: **Rp275.000** (lisensi LP/2026/0005, Rp3.300.000/tahun ÷ 12), status *tersalurkan*
- Total pemutaran: 489 kali, dari 41 rekaman (33 cover, 5 asli, 3 sampling)
- Hak cipta Rp137.500 dan hak terkait Rp137.500 (masing-masing 50%)
- Ada 10 rekaman dengan pelanggaran lisensi, terutama cover tanpa lisensi cover aktif

**Penerima terbesar (10 teratas dari 81 penerima)**

| Penerima | Peran | Jenis hak | Estimasi (Rp) | LMK penyalur |
|---|---|---|---|---|
| Negara (ekspresi budaya tradisional) | Pencipta | Hak cipta | 17.152 | LMKN (simulasi) |
| Eross Candra | Pencipta | Hak cipta | 11.810 | LMK Nada Pertiwi |
| Guruh Sukarno Putra | Pencipta | Hak cipta | 9.841 | LMK Swara Cipta |
| Melly Goeslaw | Pencipta | Hak cipta | 9.841 | LMK Nada Pertiwi |
| Gelombang Suara Rekaman | Label (produser) | Hak terkait | 9.082 | LMK Rekam Nusantara |
| Ariel | Pencipta | Hak cipta | 8.436 | LMK Nada Pertiwi |
| Budi Doremi | Pencipta | Hak cipta | 8.154 | LMK Nada Pertiwi |
| Rekam Teduh Records | Label (produser) | Hak terkait | 7.873 | Ditahan di LMKN (belum anggota LMK) |
| Kopi Pagi Project | Penyanyi/pelaku | Hak terkait | 7.662 | LMK Insan Panggung |
| Piyu | Pencipta | Hak cipta | 7.311 | LMK Nada Pertiwi |

**Penyaluran per LMK**

| LMK | Estimasi (Rp) |
|---|---|
| LMK Nada Pertiwi | 90.543 |
| LMK Insan Panggung | 63.745 |
| LMK Rekam Nusantara | 44.568 |
| Ditahan di LMKN (belum anggota LMK) | 29.875 |
| LMK Swara Cipta | 29.117 |
| LMKN (simulasi) | 17.152 |

Sebagian dana berasal dari cover tanpa lisensi cover aktif. Dalam simulasi ini, pencipta lagu asli dan penyanyi asli tetap masuk penerima, dan label cover mendapat hak terkait. Dana dari sampling tanpa izin juga dibagi ke pencipta lagu yang disampling dan produser master yang disampling.

### Catatan
Semua angka rupiah, lisensi, pemutaran, dan pelanggaran adalah simulasi dan bukan nasihat hukum. Penerima selain 10 teratas tidak ditampilkan dan dapat dilihat lewat alat estimasi. Status "pelanggaran" di sini hanya berarti data lisensi tidak lengkap.

```cypher
// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', 'Kopi^2 Kopi~1 Kampus^2 Kampus~1 Tuah^2 Tuah~1 Madani^2 Madani~1') YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5
```
```cypher
// Lisensi pengumuman milik tempat itu (dasar dana royalti)
MATCH (p:Pengguna {pengguna_id: $pengguna_id})-[:MEMEGANG]->(lis:Lisensi {jenis: 'pengumuman'})
RETURN lis.no_lisensi AS no_lisensi, lis.status AS status, lis.nilai_rp AS nilai_rp,
       lis.berlaku_dari AS berlaku_dari, lis.berlaku_hingga AS berlaku_hingga
```
```cypher
// 1) Rekaman yang diputar tempat itu pada bulan tersebut
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, r.jenis AS jenis, sum(m.jumlah) AS jumlah
ORDER BY jumlah DESC, judul
```
```cypher
// 2) Rekaman yang disampling (untuk rekaman jenis sampling)
MATCH (r:Rekaman)-[:SAMPLING_DARI]->(asal:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, asal.rekaman_id AS asal_id
```
```cypher
// 3) Lagu yang direkam tiap rekaman
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, l.lagu_id AS lagu_id, l.judul AS judul, l.status_hak AS status_hak
```
```cypher
// 4) Pencipta tiap lagu + LMK hak ciptanya
MATCH (c:Musisi)-[k:MENCIPTAKAN]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids
OPTIONAL MATCH (c)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_cipta'})
RETURN l.lagu_id AS lagu_id, c.musisi_id AS pihak_id, c.nama AS nama, k.porsi AS porsi, lmk.nama AS lmk
```
```cypher
// 5) Penerbit tiap lagu (hanya dicatat sebagai pengelola)
MATCH (p:Penerbit)-[:MENERBITKAN]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids
RETURN l.lagu_id AS lagu_id, p.nama AS nama
```
```cypher
// 6) Pelaku tiap rekaman + LMK pelaku
MATCH (x:Musisi)-[:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (x)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_terkait_pelaku'})
RETURN r.rekaman_id AS rekaman_id, x.musisi_id AS pihak_id, x.nama AS nama, x.tipe AS tipe, lmk.nama AS lmk
```
```cypher
// 7) Label tiap rekaman + LMK produser
MATCH (lb:Label)-[:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (lb)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_terkait_produser'})
RETURN r.rekaman_id AS rekaman_id, lb.label_id AS pihak_id, lb.nama AS nama, lmk.nama AS lmk
```
```cypher
// 8) Rekaman cover/sampling yang punya lisensi aktif dengan jenis yang sama
MATCH (lis:Lisensi {status: 'aktif'})-[:MENGIZINKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids AND lis.jenis = r.jenis
RETURN DISTINCT r.rekaman_id AS rekaman_id
```
```cypher
// Rekaman yang paling sering diputar tempat itu pada bulan tersebut
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
RETURN r.rekaman_id AS id, sum(m.jumlah) AS jumlah
ORDER BY jumlah DESC
LIMIT $maks
```
```cypher
// Tempat usaha → rekaman yang diputar → lagu
MATCH (p:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)-[mr:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN p, m, r, mr, l
```
```cypher
// Pencipta lagu (hak cipta) → LMK hak cipta
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[mc:MENCIPTAKAN]-(c:Musisi)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (c)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN l, mc, c, a, k
```
```cypher
// Pelaku/penyanyi rekaman (hak terkait) → LMK pelaku
MATCH (x:Musisi)-[b:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (x)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_pelaku'})
RETURN x, b, r, a, k
```
```cypher
// Label perilis rekaman (hak terkait) → LMK produser
MATCH (lb:Label)-[mr:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (lb)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_produser'})
RETURN lb, mr, r, a, k
```

</details>

## Q3

> Di antara pencipta yang karyanya pernah dilaporkan dalam sengketa, siapa yang paling berpengaruh di jaringan kolaborasi dan di komunitas mana ia berada? Apa keluhan utama dalam laporan-laporan sengketa itu, dan lewat jalur siapa label Rekam Teduh Records bisa menghubunginya paling cepat?

| Fakta kunci | Acuan | Muncul di jawaban |
|---|---|---|
| Pencipta paling berpengaruh | Ahmad Dhani | 5/5 |
| Komunitas | 3 (rock) | 5/5 |
| Keluhan: kredit tidak dicantumkan | kredit_tidak_dicantumkan | 5/5 |
| Keluhan: sampling tanpa izin | sampling_tanpa_izin | 5/5 |
| Perantara di jalur terpendek | Andra Ramadhan / Bebi Romeo / Dewa 19 / Mega Saputra / Wulan Pratama | 5/5 |
| Panjang jalur | 5 | 5/5 |

### Q3 run 1
Fakta 6/6; alat: jalankan_cypher, jalankan_cypher, cari_entitas, jalankan_cypher; $0.0064; 17.2 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Ada tiga bagian: (1) pencipta yang karyanya pernah masuk laporan sengketa dan paling berpengaruh di jaringan kolaborasi, (2) keluhan utama dalam laporan sengketa tersebut, dan (3) jalur terpendek dari label Rekam Teduh Records (SLB-01) ke pencipta itu. Data sengketa mencakup September sampai November 2026.

### Langkah penelusuran
1. **Pencarian entitas (cari_entitas):** Label "Rekam Teduh Records" ditemukan dengan ID SLB-01 dan skor kecocokan tertinggi.
2. **Multi-hop (Sengketa → Rekaman → Lagu ← Musisi):** Dari sengketa yang terkait rekaman, ditelusuri lagu yang direkam lalu pencipta lagunya. Didapat 29 pencipta unik.
3. **Pembacaan properti GDS:** Pagerank, komunitas, dan betweenness diambil langsung dari node Musisi. Tidak ada pemanggilan GDS baru.
4. **Daftar sengketa:** Sengketa dan lagunya ditelusuri, lalu dikelompokkan menurut kategori dan isi deskripsi.
5. **Shortest path:** Dari Label SLB-01 ke node Musisi Ahmad Dhani, dengan relasi MERILIS, MEREKAM, MENCIPTAKAN, dan ANGGOTA_DARI sampai maksimal 10 hop.

### Hasil

**Pencipta paling berpengaruh: Ahmad Dhani**
- Pagerank 3,367, tertinggi di antara seluruh pencipta yang karyanya pernah disengketakan.
- Komunitas 3 (genre rock), betweenness 434,8.
- Karya yang disengketakan: lagu *Pupus* (SK-021 sampling tanpa izin, SK-024 kredit pencipta keliru).

Catatan: Lentera Sore memiliki betweenness tertinggi (1.051,6) dan pagerank 2,98, tetapi pagerank Ahmad Dhani lebih tinggi.

**Keluhan utama dalam laporan sengketa**
- **Cover tanpa lisensi cover** (kategori terbanyak). Contoh: *Sephia* (SK-003), *Jembatan Merah* (SK-006), *Ada Apa Dengan Cinta* (SK-005), *Bento* (SK-008), dan *Satu Bulan* (SK-001).
- **Sampling tanpa izin.** Contoh: *Cindai* untuk *Lampu Jalan Sudirman* (SK-020), *Pupus* untuk *Hujan di Bandar Serai* (SK-021), dan *Ibu* untuk *Surat untuk Tenayan* (SK-022).
- **Lirik diubah tanpa persetujuan pencipta.** Contoh: *Begadang* (SK-029), *Sewu Kutho* (SK-030), dan *Banyu Langit* (SK-028).
- **Kredit pencipta tidak dicantumkan** atau metadata keliru. Contoh: *Lilin-Lilin Kecil* (SK-025), *Pupus* (SK-024), dan *Kemesraan* (SK-027).
- **Asal daerah lagu tradisional tidak dicantumkan.** Contoh: *Injit Injit Semut* (SK-032), *Kambanglah Bungo* (SK-031), dan *Ayam Den Lapeh* (SK-033).

Hasil kueri sengketa terpotong di bagian akhir, sehingga daftar ini belum tentu lengkap.

**Jalur terpendek Rekam Teduh Records → Ahmad Dhani (5 hop)**
1. Rekam Teduh Records **MERILIS** rekaman *Sempurna (Cover Akustik)*.
2. Rekaman tersebut **MEREKAM** lagu *Sempurna*.
3. Lagu *Sempurna* **DICIPTAKAN** oleh Andra Ramadhan.
4. Andra Ramadhan **MENCIPTAKAN** lagu *Separuh Nafas*.
5. Lagu *Separuh Nafas* **DICIPTAKAN** oleh Ahmad Dhani.

Artinya, label dapat menjangkau Ahmad Dhani lewat rekan penciptanya, bukan lewat hubungan langsung.

### Catatan
Data lisensi, pemutaran, sengketa, dan nilai rupiah dalam sistem ini bersifat simulasi dan bukan nasihat hukum. Pengaruh jaringan dihitung dari struktur kolaborasi di data, sehingga tidak mencerminkan reputasi di luar data.

```cypher
MATCH (s:Sengketa)-[:TERKAIT]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(m:Musisi)
RETURN DISTINCT m.musisi_id AS musisi_id, m.nama AS pencipta, round(m.pagerank, 4) AS pagerank, m.komunitas AS komunitas, m.komunitas_genre AS genre_komunitas, round(m.betweenness, 1) AS betweenness
ORDER BY pagerank DESC LIMIT 50
```
```cypher
MATCH (s:Sengketa)-[:TERKAIT]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)
OPTIONAL MATCH (m:Musisi)-[:MENCIPTAKAN]->(l)
RETURN s.sengketa_id AS id, s.tanggal AS tanggal, s.kategori AS kategori, s.status AS status, s.deskripsi AS deskripsi, l.judul AS lagu, collect(DISTINCT m.nama) AS pencipta
ORDER BY tanggal LIMIT 50
```
```cypher
MATCH (a:Label {label_id: $label_id}), (b:Musisi {musisi_id: $musisi_id})
MATCH path = shortestPath((a)-[:MERILIS|MEMBAWAKAN|MEREKAM|MENCIPTAKAN|ANGGOTA_DARI*..10]-(b))
RETURN path, length(path) AS hops
```

</details>

### Q3 run 2
Fakta 6/6; alat: jalankan_cypher, cari_entitas, jalankan_cypher, jalankan_cypher, jalankan_cypher; $0.0064; 14.4 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Tiga hal: (1) pencipta yang karyanya muncul dalam sengketa dan paling berpengaruh di jaringan kolaborasi, beserta komunitasnya; (2) keluhan utama dalam laporan sengketa; (3) jalur terpendek dari label Rekam Teduh Records (SLB-01) ke pencipta tersebut. Data mencakup seluruh sengketa yang ada di basis data.

### Langkah penelusuran
1. **cari_entitas("Rekam Teduh Records", Label)**: memastikan ID label, yaitu SLB-01 (kandidat teratas dengan kecocokan tertinggi).
2. **Multi-hop agregasi (Sengketa → Rekaman → Lagu ← Musisi)**: mengumpulkan pencipta yang lagunya direkam dalam rekaman yang terkait sengketa, lalu mengurutkannya dengan properti GDS `pagerank` dan `komunitas`. Ada 29 pencipta dalam hasil ini.
3. **Agregasi per kategori**: menghitung jumlah sengketa dan total klaim untuk tiap kategori keluhan.
4. **Shortest path**: mencari jalur terpendek dari Rekam Teduh Records ke Ahmad Dhani dengan relasi MERILIS, MEREKAM, MENCIPTAKAN, dan ANGGOTA_DARI, dengan batas 10 hop.

### Hasil

**Pencipta paling berpengaruh yang karyanya pernah disengketakan: Ahmad Dhani**
- PageRank 3,367 (tertinggi di antara pencipta yang bersengketa).
- Komunitas Louvain 3, genre komunitas **rock**.
- Terkait 2 sengketa: `sampling_tanpa_izin` dan `kredit_tidak_dicantumkan` (lagu "Pupus").

Pencipta lain yang menonjol: Lentera Sore (PageRank 2,98; komunitas 2, keroncong) dan Intan Nugroho (2,18; komunitas 1, pop).

**Keluhan utama dalam sengketa** (jumlah sengketa unik per kategori)

| Kategori | Jumlah sengketa | Total klaim (Rp) |
|---|---|---|
| cover_tanpa_lisensi | 12 | 19.200.000 |
| pengguna_tanpa_lisensi | 7 | 52.620.000 |
| sampling_tanpa_izin | 4 | 119.200.000 |
| kredit_tidak_dicantumkan | 4 | 10.800.000 |
| lirik_diubah | 3 | 17.500.000 |
| asal_daerah_tidak_dicantumkan | 3 | 5.700.000 |

Keluhan paling sering adalah cover tanpa lisensi. Nilai klaim terbesar ada pada sampling tanpa izin, misalnya sampling "Cindai" dalam "Lampu Jalan Sudirman" dengan klaim Rp39.000.000.

**Jalur terpendek dari Rekam Teduh Records ke Ahmad Dhani: 5 hop**
Rekam Teduh Records → (MERILIS) "Sempurna (Cover Akustik)" → (MEREKAM) "Sempurna" → (MENCIPTAKAN) Andra Ramadhan → (MENCIPTAKAN) "Separuh Nafas" → (MENCIPTAKAN) Ahmad Dhani.

Jalur ini melewati satu rekaman cover, lalu kolaborasi penulisan lagu lewat Andra Ramadhan.

### Catatan
Data sengketa, lisensi, dan klaim rupiah adalah simulasi, bukan nasihat hukum. Pada tabel kategori, jumlah dihitung per sengketa unik, karena satu sengketa bisa memuat beberapa pencipta. Pada daftar pencipta, satu sengketa bisa muncul berulang untuk pencipta yang berbeda. Analisis pengaruh memakai properti GDS yang sudah tersimpan di node Musisi.

```cypher
MATCH (s:Sengketa)-[:TERKAIT]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(m:Musisi)
RETURN m.musisi_id AS musisi_id, m.nama AS pencipta, m.pagerank AS pagerank, m.komunitas AS komunitas, m.komunitas_genre AS genre_komunitas, collect(DISTINCT s.kategori) AS kategori_sengketa, count(DISTINCT s) AS jumlah_sengketa
ORDER BY pagerank DESC LIMIT 50
```
```cypher
MATCH (s:Sengketa)-[:TERKAIT]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(m:Musisi)
RETURN s.sengketa_id AS id, s.kategori AS kategori, s.status AS status, s.nilai_klaim_rp AS nilai_klaim_rp, s.deskripsi AS deskripsi, m.nama AS pencipta, l.judul AS lagu
LIMIT 50
```
```cypher
MATCH (a:Label {label_id: $label_id}), (b:Musisi {musisi_id: $musisi_id})
MATCH path = shortestPath((a)-[:MERILIS|MEMBAWAKAN|MEREKAM|MENCIPTAKAN|ANGGOTA_DARI*..10]-(b))
RETURN path, length(path) AS hops
```
```cypher
MATCH (s:Sengketa)
RETURN s.kategori AS kategori, count(s) AS jumlah_sengketa, sum(s.nilai_klaim_rp) AS total_klaim_rp
ORDER BY jumlah_sengketa DESC
```

</details>

### Q3 run 3
Fakta 6/6; alat: cari_entitas, jalankan_cypher, jalankan_cypher, jalankan_cypher, jalankan_cypher; $0.0064; 17.3 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Tiga hal yang ditanyakan: (1) pencipta yang karyanya pernah masuk sengketa dan paling berpengaruh di jaringan kolaborasi, beserta komunitasnya; (2) keluhan utama dalam sengketa-sengketa tersebut; (3) jalur terpendek dari label **Rekam Teduh Records** (SLB-01) ke pencipta tersebut. Periode data pemutaran 2026-09 sampai 2026-11, dan tanggal acuan 2026-12-05.

### Langkah penelusuran
1. **cari_entitas** "Rekam Teduh Records" (Label): kandidat teratas adalah SLB-01, dengan skor tertinggi.
2. **jalankan_cypher** (pola multi-hop): menelusuri Sengketa → Rekaman → Lagu ← Musisi (pencipta) untuk mendapatkan 29 pencipta yang karyanya tercatat di sengketa, lalu mengurutkannya dengan properti GDS `pagerank` yang sudah ada di node Musisi.
3. **jalankan_cypher** (sengketa per pencipta): mengambil rincian sengketa milik **Ahmad Dhani**, pencipta dengan PageRank tertinggi.
4. **jalankan_cypher** (shortest path): mencari jalur terpendek dari SLB-01 ke Ahmad Dhani.
5. **jalankan_cypher** (agregasi): menghitung jumlah dan total klaim per kategori sengketa untuk seluruh pencipta yang terkait.

### Hasil
**Pencipta paling berpengaruh**: **Ahmad Dhani**
- PageRank 3,367 (tertinggi di antara 29 pencipta yang karyanya pernah disengketakan; peringkat kedua Lentera Sore, 2,985).
- Komunitas Louvain **3**, genre komunitas **rock**.
- Terlibat dalam 2 sengketa.

**Rincian sengketa Ahmad Dhani**

| ID | Tanggal | Kategori | Status | Klaim (Rp) | Rekaman | Ringkas |
|---|---|---|---|---|---|---|
| SK-021 | 2026-10-06 | sampling_tanpa_izin | mediasi | 16.300.000 | Pupus | Potongan 7 detik dipakai sebagai intro lagu lain secara komersial; lisensi sudah berakhir 30 Juni 2026. Label menilai penggunaan wajar, pemilik master menilai pelanggaran. |
| SK-024 | 2026-11-19 | kredit_tidak_dicantumkan | dilaporkan | 1.350.000 | Pupus (Versi Rock Alternatif) | Metadata keliru mencantumkan pencipta lain, sehingga royalti berpotensi salah salur. |

**Keluhan utama di seluruh sengketa pencipta terkait** (33 sengketa unik; 3 kategori menjadi pokok keluhan):

| Kategori | Jumlah | Total klaim (Rp) |
|---|---|---|
| cover_tanpa_lisensi | 12 | 23.200.000 |
| sampling_tanpa_izin | 4 | 357.600.000 |
| kredit_tidak_dicantumkan | 4 | 14.800.000 |
| lirik_diubah | 3 | 17.500.000 |

Jumlah sengketa per kategori di atas dihitung per sengketa unik. Keluhan terbanyak adalah **cover tanpa lisensi** dari sisi jumlah kasus, sedangkan **sampling tanpa izin** paling besar dari sisi nilai klaim.

**Jalur tercepat dari Rekam Teduh Records ke Ahmad Dhani (5 hop):**
Rekam Teduh Records –MERILIS→ *Sempurna (Cover Akustik)* –MEREKAM→ *Sempurna* ←MENCIPTAKAN– **Andra Ramadhan** –MENCIPTAKAN→ *Separuh Nafas* ←MENCIPTAKAN– **Ahmad Dhani**.

Artinya, label dapat menjangkau Ahmad Dhani lewat rekaman cover dari lagu *Sempurna*, lalu lewat kolaborasi pencipta Andra Ramadhan dan lagu *Separuh Nafas*.

### Catatan
Data lisensi, pemutaran, sengketa, dan nilai rupiah adalah simulasi dan bukan nasihat hukum. Pengaruh dan komunitas berasal dari hasil GDS yang sudah tersimpan di graf, bukan perhitungan ulang. Keluhan per kategori dihitung dari sengketa yang tertaut ke rekaman lagu pencipta, sehingga sengketa yang tidak tertaut ke rekaman tidak ikut terhitung.

```cypher
// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', 'Rekam^2 Rekam~1 Teduh^2 Teduh~1 Records^2 Records~1') YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5
```
```cypher
MATCH (s:Sengketa)-[:TERKAIT]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(m:Musisi)
RETURN m.musisi_id AS musisi_id, m.nama AS pencipta, round(m.pagerank, 4) AS pagerank, m.komunitas AS komunitas, m.komunitas_genre AS genre_komunitas, count(DISTINCT s) AS jumlah_sengketa
ORDER BY pagerank DESC LIMIT 50
```
```cypher
MATCH (s:Sengketa)-[:TERKAIT]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(m:Musisi {musisi_id: $musisi_id})
RETURN s.sengketa_id AS id, s.tanggal AS tanggal, s.kategori AS kategori, s.status AS status, s.nilai_klaim_rp AS nilai_klaim_rp, r.judul AS rekaman, s.deskripsi AS deskripsi
ORDER BY tanggal LIMIT 50
```
```cypher
MATCH (a:Label {label_id: $label_id}), (b:Musisi {musisi_id: $musisi_id})
MATCH path = shortestPath((a)-[:MERILIS|MEMBAWAKAN|MEREKAM|MENCIPTAKAN|ANGGOTA_DARI*..10]-(b))
RETURN path, length(path) AS hops
```
```cypher
MATCH (s:Sengketa)-[:TERKAIT]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(:Musisi)
RETURN s.kategori AS kategori, count(DISTINCT s) AS jumlah_sengketa, sum(s.nilai_klaim_rp) AS total_klaim_rp
ORDER BY jumlah_sengketa DESC
```

</details>

### Q3 run 4
Fakta 6/6; alat: cari_entitas, jalankan_cypher, jalankan_cypher, jalankan_cypher, jalankan_cypher; $0.0051; 16.5 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Ada tiga bagian: (1) pencipta yang karyanya pernah dilaporkan dalam sengketa dan paling berpengaruh di jaringan kolaborasi, (2) keluhan utama dalam laporan sengketa tersebut, dan (3) jalur terpendek dari label Rekam Teduh Records (SLB-01) ke pencipta itu. Data sengketa tidak dibatasi periode.

### Langkah penelusuran
1. **cari_entitas** untuk "Rekam Teduh Records" (label). Kandidat teratas adalah SLB-01 dengan skor paling tinggi.
2. **Pola multi-hop (jalankan_cypher)**: dari Sengketa → Rekaman → Lagu ← pencipta (Musisi). Hasilnya 29 pencipta yang karyanya terkait sengketa. Diurutkan menurut PageRank (GDS, properti yang sudah ada di node Musisi).
3. **Pola multi-hop (jalankan_cypher)** untuk Ahmad Dhani, pencipta dengan PageRank tertinggi, guna membaca isi dua sengketanya.
4. **Shortest path (jalankan_cypher)** dari label SLB-01 ke Ahmad Dhani melalui MERILIS, MEREKAM, MENCIPTAKAN, dan MEMBAWAKAN.
5. **Agregasi (jalankan_cypher)** jumlah sengketa per kategori untuk melihat keluhan utama.

### Hasil
**Pencipta paling berpengaruh di antara yang karyanya pernah disengketakan: Ahmad Dhani**
- PageRank 3,367, tertinggi dari 29 pencipta tersebut.
- Komunitas Louvain 3, genre komunitas rock.
- Ia terkait dengan 2 sengketa, yaitu SK-024 dan SK-021, keduanya terkait lagu "Pupus".

Peringkat berikutnya: Lentera Sore (PageRank 2,985; komunitas 2, keroncong) dan Intan Nugroho (2,181; komunitas 1, pop).

**Sengketa yang melibatkan Ahmad Dhani**

| ID | Kategori | Status | Nilai klaim | Inti keluhan |
|---|---|---|---|---|
| SK-024 | kredit_tidak_dicantumkan | dilaporkan | Rp1.350.000 | Metadata rekaman "Pupus (Versi Rock Alternatif)" keliru mencantumkan Hendra Saputra sebagai pencipta, sehingga royalti berpotensi salah salur. |
| SK-021 | sampling_tanpa_izin | mediasi | Rp16.300.000 | Potongan 7 detik "Pupus" dipakai sebagai intro "Hujan di Bandar Serai". Label menilai wajar, pemilik master menilai pelanggaran karena dipakai komersial. |

**Keluhan utama di seluruh sengketa yang terkait karya pencipta (23 sengketa)**
- cover_tanpa_lisensi: 12
- sampling_tanpa_izin: 4
- kredit_tidak_dicantumkan: 4
- lirik_diubah: 3

Keluhan paling dominan adalah cover tanpa lisensi, diikuti sampling tanpa izin dan kredit yang tidak dicantumkan.

**Jalur tercepat dari Rekam Teduh Records ke Ahmad Dhani (5 hop)**
Rekam Teduh Records → (MERILIS) cover "Sempurna (Cover Akustik)" → (MEREKAM) lagu "Sempurna" ← (MENCIPTAKAN) Andra Ramadhan → (MENCIPTAKAN) lagu "Separuh Nafas" ← (MENCIPTAKAN) Ahmad Dhani.

Jadi label dapat menghubungi Ahmad Dhani lewat rekaman cover yang diterbitkannya, lalu lewat pencipta bersama Andra Ramadhan.

### Catatan
Data sengketa, lisensi, dan jaringan ini bersifat simulasi, dan ini bukan nasihat hukum. Kategori sengketa dihitung dari sengketa yang terkait rekaman, bukan semua sengketa. Jalur kenalan hanya menunjukkan keterhubungan di graf, bukan kesediaan pihak tersebut untuk dihubungi.

```cypher
// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', 'Rekam^2 Rekam~1 Teduh^2 Teduh~1 Records^2 Records~1') YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5
```
```cypher
MATCH (s:Sengketa)-[:TERKAIT]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(m:Musisi)
RETURN DISTINCT m.musisi_id AS musisi_id, m.nama AS pencipta, round(m.pagerank, 4) AS pagerank, m.komunitas AS komunitas, m.komunitas_genre AS genre_komunitas, count(DISTINCT s) AS jumlah_sengketa
ORDER BY pagerank DESC
LIMIT 50
```
```cypher
MATCH (s:Sengketa)-[:TERKAIT]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(m:Musisi {musisi_id: $musisi_id})
RETURN s.sengketa_id AS id, s.kategori AS kategori, s.status AS status, s.nilai_klaim_rp AS nilai_klaim_rp, l.judul AS lagu, s.deskripsi AS deskripsi
LIMIT 50
```
```cypher
MATCH (a:Label {label_id: $label_id}), (b:Musisi {musisi_id: $musisi_id})
MATCH path = shortestPath((a)-[:MERILIS|MEMBAWAKAN|MEREKAM|MENCIPTAKAN|ANGGOTA_DARI*..10]-(b))
RETURN path, length(path) AS hops
```
```cypher
MATCH (s:Sengketa)-[:TERKAIT]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(:Musisi)
RETURN s.kategori AS kategori, count(DISTINCT s) AS jumlah
ORDER BY jumlah DESC
LIMIT 50
```

</details>

### Q3 run 5
Fakta 6/6; alat: jalankan_cypher, cari_entitas, jalankan_cypher, jalankan_cypher; $0.0052; 15.2 dtk.

<details><summary>Jawaban dan Cypher</summary>

### Maksud pertanyaan
Dari para pencipta yang lagunya terkait sengketa, siapa yang paling berpengaruh dalam jaringan kolaborasi (PageRank) dan berada di komunitas mana. Lalu apa keluhan utama sengketa-sengketa tersebut, dan jalur tercepat dari label Rekam Teduh Records (SLB-01) ke pencipta itu. Data sengketa mencakup seluruh periode yang tersedia.

### Langkah penelusuran
1. **Pencarian entitas** (`cari_entitas`): memastikan label "Rekam Teduh Records" dengan ID SLB-01 (kecocokan tertinggi).
2. **Multi-hop + agregasi** (Cypher): dari sengketa → rekaman yang terkait → lagu → pencipta, lalu diurutkan berdasarkan `pagerank` hasil GDS yang sudah ada di node Musisi. Ada 29 pencipta yang terkait sengketa.
3. **Agregasi per kategori** (Cypher): menghitung jumlah sengketa per kategori beserta contoh deskripsi dan pelapornya.
4. **Shortest path** (Cypher): dari label SLB-01 ke Ahmad Dhani dengan pola `MERILIS|MEMBAWAKAN|MEREKAM|MENCIPTAKAN|ANGGOTA_DARI*..10`.

### Hasil
**Pencipta paling berpengaruh yang terkait sengketa: Ahmad Dhani**
- PageRank: 3,367 (tertinggi di antara pencipta yang terkait sengketa)
- Komunitas: 3, genre komunitas **rock**
- Jumlah sengketa: 2, keduanya terkait lagu **Pupus**

Pencipta lain yang berpengaruh: Lentera Sore (2,985; komunitas keroncong) dan Intan Nugroho (2,181; komunitas pop).

**Keluhan utama sengketa (23 sengketa, 4 kategori):**

| Kategori | Jumlah | Keluhan utama |
|---|---|---|
| cover_tanpa_lisensi | 12 | Cover dipakai di tempat usaha (karaoke, kafe, pusat perbelanjaan) atau diunggah tanpa lisensi cover pencipta. Lisensi kedaluwarsa atau tidak pernah diajukan. Pelapor menuntut takedown, penghentian pemutaran, dan pembayaran royalti tertunggak. |
| sampling_tanpa_izin | 4 | Potongan lagu dipakai tanpa izin pemilik master atau pencipta. Label perilis mengklaim penggunaan wajar, sedangkan pemilik master menilai itu pelanggaran karena dipakai komersial. Ada tuntutan kredit dan bagi hasil. |
| kredit_tidak_dicantumkan | 4 | Nama pencipta tidak dicantumkan di platform atau metadata, sehingga royalti berpotensi salah salur. |
| lirik_diubah | 3 | Lirik diubah atau ditambah bait baru tanpa persetujuan pencipta. Lisensi cover tidak mencakup adaptasi lirik. |

**Jalur tercepat dari Rekam Teduh Records ke Ahmad Dhani: 5 hop**
Rekam Teduh Records → (MERILIS) *Sempurna (Cover Akustik)* → (MEREKAM) lagu *Sempurna* ← (MENCIPTAKAN) Andra Ramadhan → (MENCIPTAKAN) lagu *Separuh Nafas* ← (MENCIPTAKAN) Ahmad Dhani.

Jalur ini melewati pencipta Andra Ramadhan, yang menjadi penghubung lewat kolaborasi penulisan lagu.

### Catatan
Data lisensi, pemutaran, sengketa, dan nilai kerugian dalam basis ini adalah simulasi dan bukan nasihat hukum. Keterkaitan sengketa dihitung dari rekaman yang terkait sengketa lalu lagunya, sehingga satu sengketa bisa mengaitkan lebih dari satu pencipta. Skor PageRank dan komunitas berasal dari hasil GDS yang sudah tersimpan di graf, bukan perhitungan ulang.

```cypher
MATCH (s:Sengketa)-[:TERKAIT]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(m:Musisi)
RETURN m.nama AS pencipta, m.musisi_id AS musisi_id, round(m.pagerank, 4) AS pagerank, m.komunitas AS komunitas, m.komunitas_genre AS genre_komunitas, count(DISTINCT s) AS jumlah_sengketa, collect(DISTINCT l.judul) AS lagu
ORDER BY pagerank DESC LIMIT 50
```
```cypher
MATCH (s:Sengketa)-[:TERKAIT]->(r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[:MENCIPTAKAN]-(:Musisi)
WITH DISTINCT s
OPTIONAL MATCH (k:LMK)-[:MELAPORKAN]->(s)
RETURN s.kategori AS kategori, count(DISTINCT s) AS jumlah, collect(DISTINCT s.deskripsi)[0..5] AS contoh_deskripsi, collect(DISTINCT k.nama) AS pelapor
ORDER BY jumlah DESC LIMIT 50
```
```cypher
MATCH (a:Label {label_id: $label_id}), (b:Musisi {musisi_id: $musisi_id})
MATCH path = shortestPath((a)-[:MERILIS|MEMBAWAKAN|MEREKAM|MENCIPTAKAN|ANGGOTA_DARI*..10]-(b))
RETURN path, length(path) AS hops
```

</details>
