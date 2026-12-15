# Kontrak API JejakRoyalti

Bentuk permintaan dan respons setiap endpoint `/api/*`. Frontend (termasuk mode contoh di
`frontend/src/api/mock/`) dibangun mengikuti dokumen ini. **Backend (Fase 4–5) wajib mengikuti bentuk yang sama.**
Kalau ada perubahan, ubah dokumen ini, mock, dan backend bersamaan, lalu catat di `CATATAN_PERUBAHAN.md`.

## Konvensi umum

- Semua JSON memakai nama kolom bahasa Indonesia `snake_case`. Tanggal: `YYYY-MM-DD`; bulan: `YYYY-MM`. Rupiah: integer.
- **Error:** status 4xx/5xx dengan `{"detail": "pesan bahasa Indonesia"}` (bentuk bawaan FastAPI `HTTPException`).
  Error validasi Pydantic (422) boleh memakai bentuk bawaan FastAPI (`detail` berupa daftar).
- **`cypher`:** endpoint yang menjalankan query menyertakan teks Cypher utama yang dijalankan (string, atau daftar string
  untuk beberapa query), untuk edukasi di UI.
- **`elements` (graf untuk Cytoscape):**
  ```json
  {
    "nodes": [{"id": "…", "label": "Rekaman", "nama": "Bengawan Solo (Versi Folk)", "jenis": "cover", "tanda": "pelanggaran"}],
    "edges": [{"source": "…", "target": "…", "tipe": "COVER_DARI"}]
  }
  ```
  `label` = label Neo4j. `sub` (opsional) = baris kedua label node (mis. nama pelaku). `jenis` (opsional) = `Rekaman.jenis`.
  `tanda` (opsional) = `asal` | `tujuan` | `pelanggaran` | `akar`. Properti lain (mis. `generasi`, `lisensi`) boleh
  ditambahkan dan akan tampil di panel info node. Arah edge mengikuti arah relasi di Neo4j.

## Umum

### `GET /api/kesehatan`
```json
{
  "status": "ok",
  "neo4j": {"terhubung": true, "versi": "2026.10.2", "gds_versi": "2026.10.2", "apoc_versi": "2026.10.2"},
  "jumlah_node": {"Lagu": 94, "Musisi": 209, "...": 0},
  "llm": {"siap": true, "model_utama": "anthropic/claude-haiku-5.5", "model_pembanding": "openai/gpt-6-luna"},
  "mock": false
}
```
`status` = `"gangguan"` kalau Neo4j tidak terhubung. `llm.siap` = API key terisi (nilainya tidak pernah dikirim).

### Daftar untuk dropdown/autocomplete
| Endpoint | Respons (array) |
|---|---|
| `GET /api/musisi?cari=&limit=20` | `{musisi_id, nama, tipe}` |
| `GET /api/label` | `{label_id, nama}` (semua, urut nama) |
| `GET /api/lmk` | `{lmk_id, nama, jenis}` |
| `GET /api/rekaman?cari=&jenis=&limit=20` | `{rekaman_id, judul, jenis, tahun, lagu_id, lagu_judul, pelaku: [nama]}` |
| `GET /api/pengguna?cari=&limit=20` | `{pengguna_id, nama, jenis, kecamatan, kota}` |
| `GET /api/lisensi?cari=&jenis=&status=&limit=30` | `{lisensi_id, no_lisensi, jenis, status, berlaku_dari, berlaku_hingga, nilai_rp, pemegang, objek, sumber}` |

`cari` mencocokkan sebagian nama/judul, tidak peka huruf besar-kecil. Untuk lisensi, `cari` juga mencocokkan `no_lisensi`,
`pemegang` (nama pemegang), dan `objek` (judul rekaman/lagu atau "Lisensi pengumuman").

## Lagu

### `GET /api/lagu?cari=&limit=30`
Array `{lagu_id, judul, genre, tahun, kategori, status_hak, jumlah_rekaman, jumlah_cover}`, urut judul.

### `GET /api/lagu/{lagu_id}`
```json
{
  "lagu_id": "…", "judul": "Bengawan Solo", "genre": "keroncong", "bahasa": "ind", "tahun": 2005,
  "kategori": "populer", "status_hak": "berpencipta", "sumber": "musicbrainz",
  "daerah": {"daerah_id": "daerah-riau", "nama": "Riau"},
  "pencipta": [{"musisi_id": "…", "nama": "Gesang Martohartono", "peran": "musik & lirik", "porsi": 1.0}],
  "penerbit": [{"penerbit_id": "…", "nama": "…"}]
}
```
`daerah` = `null` kalau tidak ada. 404 kalau `lagu_id` tidak ditemukan.

### `GET /api/lagu/{lagu_id}/turunan`
Pohon turunan: semua rekaman yang `MEREKAM` lagu ini, ditambah rekaman sampling (lagu lain) yang `SAMPLING_DARI` rekaman lagu ini.
```json
{
  "ringkasan": {"jumlah_rekaman": 10, "asli": 1, "cover": 9, "sampling": 0, "generasi_terdalam": 3, "tanpa_lisensi_aktif": 1},
  "rekaman": [{
    "rekaman_id": "SR-0036", "judul": "Bengawan Solo (Live Session)", "jenis": "cover", "gaya": "…", "tahun": 2024,
    "generasi": 3, "asal_id": "SR-0035", "asal_judul": "Bengawan Solo (Versi Folk)", "lagu_judul": "Bengawan Solo",
    "pelaku": ["…"], "label": ["…"],
    "status_lisensi": "tanpa_lisensi", "no_lisensi": null, "putar_total": 52, "putar_bulan_ini": 19
  }],
  "elements": {"nodes": [], "edges": []},
  "cypher": "…"
}
```
- `generasi`: asli = 0; cover tanpa `COVER_DARI` (versi lagu daerah) = 1; selain itu generasi asal + 1.
- `status_lisensi`: `tidak_perlu` (rekaman asli, atau lagu `ekspresi_budaya_tradisional`) | `aktif` | `kedaluwarsa` | `dicabut` | `tanpa_lisensi`.
  Kalau ada lisensi aktif → `aktif`; kalau ada lisensi tapi tidak aktif → status lisensi itu; kalau tidak ada → `tanpa_lisensi`.
  Yang dihitung untuk cover adalah lisensi `jenis = 'cover'`, sedangkan untuk sampling lisensi `jenis = 'sampling'`.
- `putar_bulan_ini` = jumlah putar pada bulan acuan terakhir (November 2026).
- `elements`: node `Lagu` (`tanda: "akar"`) + semua rekaman. Edge `MEREKAM` hanya dari rekaman akar (asli/cover tanpa asal), sedangkan
  sisanya `COVER_DARI`/`SAMPLING_DARI`, supaya graf berbentuk pohon. Rekaman bermasalah diberi `tanda: "pelanggaran"`.

### `GET /api/lagu/{lagu_id}/pemegang-hak`
```json
{
  "pemegang": [{
    "pihak_id": "…", "nama": "…", "tipe": "Musisi", "peran": "pencipta",
    "jenis_hak": "hak_cipta", "keterangan": "musik & lirik · porsi 100%", "jumlah_rekaman": 0,
    "lmk": {"lmk_id": "LMK-02", "nama": "LMK Swara Cipta"}
  }],
  "cypher": "…"
}
```
- `tipe`: `Musisi` | `Label` | `Penerbit` | `Negara`. `peran`: `pencipta` | `penerbit` | `pelaku` | `produser`.
- `jenis_hak`: `hak_cipta` (pencipta, penerbit, negara) | `hak_terkait` (pelaku, produser).
- Lagu ekspresi budaya tradisional: satu baris `{pihak_id: "NEGARA", nama: "Negara (ekspresi budaya tradisional)", tipe: "Negara", lmk: LMKN}`.
- `lmk` = `null` kalau bukan anggota LMK (royaltinya "ditahan di LMKN").
- Urutan: hak cipta dulu, lalu pelaku, lalu produser; di dalamnya urut `jumlah_rekaman` menurun.

## Pengguna (tempat usaha)

### `GET /api/pengguna/{pengguna_id}`
`{pengguna_id, nama, jenis, kecamatan, kota, kapasitas, satuan_kapasitas, lisensi: [{lisensi_id, no_lisensi, jenis, status, berlaku_dari, berlaku_hingga, nilai_rp}], putar_per_bulan: [{bulan, jumlah}]}`

### `GET /api/pengguna/{pengguna_id}/royalti?bulan=2026-11`
Implementasi RANCANGAN §7 (`backend/app/royalti.py`).
```json
{
  "pengguna": {"pengguna_id": "PG-005", "nama": "…", "jenis": "kafe"},
  "bulan": "2026-11",
  "ringkasan": {
    "dana_rp": 275000, "status_dana": "tersalurkan", "dasar_dana": "lisensi LP/2026/0005 (Rp3.300.000/tahun)",
    "total_putar": 489, "jumlah_rekaman": 41, "hak_cipta_rp": 137500, "hak_terkait_rp": 137500, "jumlah_pelanggaran": 2
  },
  "penerima": [{
    "pihak_id": "…", "nama": "…", "tipe": "Musisi", "peran": "pencipta", "jenis_hak": "hak_cipta",
    "nominal_rp": 12345, "lmk": "LMK Swara Cipta", "catatan": "cover tanpa lisensi aktif"
  }],
  "cypher": "…"
}
```
`status_dana`: `tersalurkan` | `terutang` | `potensi`. `lmk` berisi nama LMK atau `"ditahan di LMKN (belum anggota LMK)"`.
Tambahan: `ringkasan.rekaman_per_jenis` (`{cover, asli, sampling}`), `ringkasan.rekaman_lagu_ebt`, `per_lmk: [{lmk, nominal_rp}]`,
`pelanggaran: [{rekaman_id, judul, jenis, jumlah, masalah}]`. Nominal dibulatkan dengan metode sisa terbesar, sehingga jumlahnya
selalu sama dengan `dana_rp`. Catatan penerima memakai kata "dari …" (mis. "dari cover tanpa lisensi aktif") karena pelanggaran
dilakukan pembuat rekaman, bukan pencipta. LMK penyalur dipilih **sesuai peran**: pencipta/penerbit → `hak_cipta`,
pelaku → `hak_terkait_pelaku`, label → `hak_terkait_produser`.

## Jalur kolaborasi

### `GET /api/jalur?dari={label_id|musisi_id}&ke={musisi_id}`
Jalur terpendek lewat `MERILIS|MEMBAWAKAN|MEREKAM|MENCIPTAKAN|ANGGOTA_DARI` (tak berarah, maksimal 10 hop).
```json
{
  "ditemukan": true, "panjang": 4,
  "langkah": [{
    "dari": {"id": "SLB-01", "label": "Label", "nama": "Rekam Teduh Records"},
    "tipe": "MERILIS", "arah": "maju",
    "ke": {"id": "…", "label": "Rekaman", "nama": "…"}
  }],
  "elements": {"nodes": [], "edges": []},
  "cypher": "…"
}
```
`arah` = `maju` kalau relasi di Neo4j mengarah dari `dari` ke `ke`, `mundur` kalau sebaliknya. Node awal `tanda: "asal"`,
node akhir `tanda: "tujuan"`. Kalau tidak ada jalur: `ditemukan: false`, `langkah: []`.

## Statistik

| Endpoint | Respons |
|---|---|
| `GET /api/statistik/ringkasan` | `{node: {Label: jumlah}, total_relasi, total_putar, putar_per_bulan: [{bulan, jumlah}], lisensi_per_status: [{jenis, status, jumlah}], sengketa_per_status: [{status, jumlah}], cypher}` |
| `GET /api/statistik/cover-terbanyak?limit=10` | array `{lagu_id, judul, status_hak, jumlah_cover, generasi_terdalam}` |
| `GET /api/statistik/pemutaran` | array `{bulan, jenis, jumlah}` (jenis tempat usaha × bulan) |
| `GET /api/statistik/lisensi-bermasalah?limit=50` | array `{rekaman_id, judul, jenis, lagu_judul, pelaku: [nama], masalah: "tanpa_lisensi"\|"kedaluwarsa", putar_total, putar_bulan_ini}` urut `putar_bulan_ini` menurun. Hanya lagu `berpencipta`. |

## Analitik (GDS)

| Endpoint | Respons |
|---|---|
| `GET /api/analitik/pagerank?limit=20` | array `{musisi_id, nama, tipe, nilai, komunitas, komunitas_genre}` urut `nilai` menurun. `komunitas` = `null` untuk musisi tanpa kolaborasi (di Neo4j disimpan sebagai -1) |
| `GET /api/analitik/betweenness?limit=20` | bentuk sama, `nilai` = betweenness |
| `GET /api/analitik/komunitas` | array `{komunitas, genre, jumlah_anggota, anggota: [{musisi_id, nama, pagerank}]}`. `anggota` = 8 teratas menurut PageRank. Urut `jumlah_anggota` menurun |
| `POST /api/analitik/hitung-ulang` | `{pesan, durasi_detik, cypher}` |

## Tanya Royalti (LLM)

### `POST /api/tanya`
Permintaan:
```json
{
  "pertanyaan": "…",
  "model": "anthropic/claude-haiku-5.5",
  "riwayat": [{"pertanyaan": "…", "jawaban": "…", "cypher": ["MATCH …"], "langkah": ["cari_entitas {…} → 1 kandidat"]}]
}
```
`model` opsional (hanya model utama/pembanding). `riwayat` opsional, berisi maksimal 3 tanya-jawab terakhir, supaya pertanyaan
lanjutan seperti "jelaskan maksud, langkah, dan hasilnya" bisa dijawab tanpa memanggil alat lagi. Jawaban LLM selalu berformat
**Maksud pertanyaan → Langkah penelusuran → Hasil → Catatan**.
```json
{
  "jawaban": "teks markdown bahasa Indonesia",
  "model": "anthropic/claude-haiku-5.5",
  "langkah": [{"no": 1, "alat": "cari_entitas", "argumen": {"teks": "bengawan solo"}, "ringkasan": "5 entitas ditemukan", "error": null}],
  "cypher": ["MATCH …"],
  "tabel": {"kolom": ["judul", "putar"], "baris": [["…", 19]], "terpotong": false},
  "elements": {"nodes": [], "edges": []},
  "biaya": {"token_masuk": 6100, "token_keluar": 420, "usd": 0.0018},
  "durasi_detik": 4.2
}
```
`tabel` dan `elements` boleh `null`.
`bukti` = `{"sumber": "query" | "royalti" | "otomatis"}` (atau `null` kalau tidak ada graf): asal graf bukti di `elements`.
Backend selalu mengusahakan `elements` terisi supaya UI menampilkan node yang membuktikan jawaban:
`query` = node/path dari query agen sendiri (relasi di antara node itu dilengkapi dari Neo4j);
`royalti` = jalur perhitungan `estimasi_royalti` (tempat usaha → 5 rekaman teratas → lagu → pencipta/pelaku/label → LMK);
`otomatis` = dicocokkan dari ID parameter dan nama di hasil kalau query hanya mengembalikan teks/angka.
Node di `elements` boleh punya `disebut: true` (diisi frontend untuk node yang namanya muncul di jawaban). Error LLM (401/402/429/timeout) dikembalikan sebagai `{"detail": "…"}` dengan status 502/503.

## Kelola data (tulis)

Semua data baru memakai ID berawalan `UI-` dan `sumber = 'input_ui'`. Hanya data `input_ui` yang boleh dihapus (selain itu 403).
Respons tulis: `{"pesan": "…", "data": {…}, "cypher": "…"}`.

| Endpoint | Body |
|---|---|
| `POST /api/rekaman` | `{judul, lagu_id, asal_rekaman_id, jenis: "cover", pelaku_ids: [musisi_id], label_id?, gaya?, tahun?}` |
| `DELETE /api/rekaman/{rekaman_id}` | — (`DETACH DELETE`) |
| `POST /api/lisensi` | `{jenis: "pengumuman"\|"cover"\|"sampling", pemegang_tipe: "Pengguna"\|"Label"\|"Musisi", pemegang_id, rekaman_id?, lagu_id?, lmk_id, berlaku_dari, berlaku_hingga, nilai_rp}` |
| `PATCH /api/lisensi/{lisensi_id}` | `{status: "aktif"\|"kedaluwarsa"\|"dicabut"}` (boleh untuk semua lisensi) |
| `DELETE /api/lisensi/{lisensi_id}` | — |
| `POST /api/pemutaran` | `{pengguna_id, rekaman_id, bulan: "2026-11", jumlah}`: `MERGE` relasi `MEMUTAR {bulan, sumber: 'input_ui'}` lalu tambah `jumlah` |
| `DELETE /api/pemutaran?pengguna_id=&rekaman_id=&bulan=` | — (hanya relasi `sumber = 'input_ui'`) |
| `GET /api/kelola/input-ui` | `{rekaman: [{rekaman_id, judul, lagu_judul}], lisensi: [{lisensi_id, no_lisensi, jenis, status}], pemutaran: [{pengguna_id, pengguna_nama, rekaman_id, rekaman_judul, bulan, jumlah}]}` |
