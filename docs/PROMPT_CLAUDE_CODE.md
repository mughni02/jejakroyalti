# Prompt pembangunan JejakRoyalti untuk Claude Code

## Cara memakai (untuk anggota kelompok)

1. Buka folder `D:\bgd` di VS Code, lalu buka panel **Claude Code**. File `CLAUDE.md` akan terbaca otomatis.
2. Salin teks di bawah ini dan tempel sebagai pesan pertama:

```text
Kita akan membangun aplikasi JejakRoyalti di folder ini sampai selesai.
Baca dulu CLAUDE.md, docs/RANCANGAN.md, dan data/README.md, lalu kerjakan
docs/PROMPT_CLAUDE_CODE.md bagian "Instruksi untuk Claude Code" fase demi fase, mulai dari Fase 0.
Sebelum tiap fase, jelaskan rencananya dalam bahasa Indonesia yang mudah dipahami pemula.
Di akhir tiap fase, tunjukkan hasil dan cara saya mengeceknya, lalu tunggu konfirmasi saya.
```

3. Kalau ingin Claude Code mengerjakan beberapa fase tanpa berhenti, balas: **"lanjut terus sampai Fase N"**.
4. Kalau sesi terputus, mulai sesi baru dengan pesan: *"Lanjutkan docs/PROMPT_CLAUDE_CODE.md dari Fase N. Cek dulu
   file yang sudah ada."*

---

## Instruksi untuk Claude Code

### Peran dan tujuan

Kamu adalah engineer yang membangun **JejakRoyalti**, aplikasi basis data graf Neo4j + LLM untuk tugas kuliah kelompok.
Spesifikasinya sudah final di `docs/RANCANGAN.md`. Ikuti dokumen itu: skema, model royalti, endpoint, halaman, dan
3 pertanyaan uji. Data di `data/final/` sudah selesai dan tervalidasi.

### Prinsip kerja

- **Ikuti RANCANGAN.** Kalau ternyata perlu menyimpang (misalnya versi GDS tidak cocok), jelaskan alasannya dan minta persetujuan dulu.
- **Kerja bertahap dan bisa dicek.** Setelah menulis kode, jalankan dan uji. Laporkan hasil apa adanya: kalau gagal,
  tunjukkan error-nya. Jangan mengklaim berhasil sebelum benar-benar dijalankan.
- **Bahasa Indonesia** untuk penjelasan, teks UI, pesan error ke pengguna, dan komentar kode yang memang perlu.
  Nama variabel dan fungsi mengikuti istilah data (`lagu`, `rekaman`, `pengguna`, `lisensi`, ...).
- **Lingkungan:** Windows 11, Docker Desktop, VS Code. Perhatikan path Windows.
- **Hemat kredit LLM ($4 di OpenRouter):**
  - Tes otomatis **tidak boleh** memanggil OpenRouter. Pakai klien palsu (mock).
  - Minta izin sebelum menjalankan evaluasi.
  - Laporkan biaya kumulatif setiap kali memanggil LLM.
- **Rahasia:** jangan membaca, menampilkan, atau meng-commit isi `.env`. Cukup cek apakah variabelnya terisi lewat config.
- **Git:** jangan commit atau push tanpa persetujuan. Tawarkan commit di akhir tiap fase.
- **Perintah merusak** (`docker compose down -v`, menghapus volume atau data): minta konfirmasi dulu.

---

### Fase 0 — Persiapan

**Kerjakan:**
1. Cek prasyarat: `docker --version`, `docker compose version`, `python --version` (≥ 3.11), `node --version` (≥ 20),
   `npm --version`, `git --version`. Kalau ada yang belum terpasang, jelaskan cara memasangnya lalu berhenti.
2. Cek port 7474 dan 7687 tidak dipakai, misalnya oleh Neo4j Desktop (`netstat -ano | findstr :7687`). Kalau dipakai, minta pengguna mematikannya.
3. Jalankan `python scripts/validasi_data.py`. Hasilnya harus "Semua pemeriksaan LULUS".
4. Buat `.env.example`:
   ```dotenv
   # Neo4j (password minimal 8 karakter)
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=ganti-minimal-8-karakter
   NEO4J_URI=bolt://localhost:7687
   # LLM lewat OpenRouter
   OPENROUTER_API_KEY=
   LLM_BASE_URL=https://openrouter.ai/api/v1
   LLM_MODEL=anthropic/claude-haiku-5.5
   LLM_MODEL_PEMBANDING=openai/gpt-6-luna
   LLM_REASONING_EFFORT=low
   LLM_MAX_TOKENS=4000
   LLM_MAX_LANGKAH=6
   # Aplikasi
   TANGGAL_ACUAN=2026-12-05
   AUTO_SEED=true
   ```
5. Lengkapi `.gitignore`: `.env`, `backend/logs/`, `eval/hasil/*.jsonl`, `node_modules/`, `dist/`, `__pycache__/`, `.venv/`, `.pytest_cache/`.
6. Minta pengguna menyalin `.env.example` → `.env` dan mengisi `NEO4J_PASSWORD` sendiri. `OPENROUTER_API_KEY` boleh diisi nanti sebelum Fase 5.
7. Kalau folder belum menjadi repo git, tawarkan `git init`.

**Selesai jika:** semua prasyarat ada, validasi data lulus, dan `.env` sudah ada (cek keberadaannya saja).

### Fase 1 — Neo4j + GDS + APOC di Docker

**Kerjakan:**
1. Buat `docker-compose.yml` berisi layanan `neo4j` saja. Layanan lain ditambahkan di Fase 7.
   - Image: `neo4j:2026.10.2`, sama dengan Neo4j Desktop di laptop.
   - Port: `7474:7474` dan `7687:7687`.
   - `NEO4J_AUTH=${NEO4J_USER}/${NEO4J_PASSWORD}` dari `.env`.
   - `NEO4J_PLUGINS='["graph-data-science","apoc"]'` dan `NEO4J_dbms_security_procedures_unrestricted=gds.*,apoc.*`.
   - Memori: `NEO4J_server_memory_heap_max__size=1G`, `NEO4J_server_memory_pagecache_size=512M`.
   - Volume bernama `neo4j_data:/data` dan `./data/final:/import:ro`.
   - Healthcheck dengan `cypher-shell ... 'RETURN 1'`, `start_period` ±120 detik karena unduhan plugin saat start pertama.
2. Jalankan `docker compose up -d neo4j`, lalu pantau `docker compose logs -f neo4j` sampai siap.
3. Verifikasi `RETURN gds.version(), apoc.version()`. Jangan menulis password di perintah yang tampil; ambil dari variabel lingkungan.
4. Kalau plugin GDS gagal karena versi Neo4j tidak cocok, cek matriks kompatibilitas GDS di dokumentasi Neo4j, usulkan
   tag Neo4j terbaru yang didukung, jelaskan ke pengguna, dan minta persetujuan.

**Selesai jika:** Neo4j Browser terbuka di `http://localhost:7474`, dan `gds.version()` serta `apoc.version()` mengembalikan versi.

### Fase 2 — Skema dan pemuatan data

**Kerjakan:**
1. **`neo4j/cypher/01_skema.cypher`**: 10 constraint unik, index biasa, dan 2 fulltext index (`cari_nama`, `cari_sengketa`)
   sesuai RANCANGAN §6. Semua memakai `IF NOT EXISTS`.
2. **`neo4j/cypher/02_node.cypher`**: satu blok `LOAD CSV WITH HEADERS FROM 'file:///<file>.csv'` per file node.
   - `MERGE` pada kunci, lalu `SET` properti.
   - Konversi tipe: `toInteger` untuk tahun/kapasitas/nilai, `toFloat` untuk porsi, `date()` untuk tanggal.
   - String kosong menjadi `null`.
3. **`neo4j/cypher/03_relasi.cypher`**: satu blok per file relasi, mengikuti arah di RANCANGAN §6.
   - File polimorfik (`rel_anggota_lmk`, `rel_memegang`, `rel_terkait`) ditangani per tipe dengan `WHERE row.<x>_tipe = '...'`.
   - `MEMUTAR` memakai `CREATE` dengan properti `bulan` dan `jumlah` (int).
4. **Kerangka backend:**
   - `backend/requirements.txt` berisi fastapi, uvicorn[standard], neo4j, pydantic-settings, openai, httpx, pytest, pyyaml. Pin versi terbaru yang stabil.
   - Virtualenv di `backend/.venv`.
   - `app/config.py` membaca `.env` dari root project atau dari environment.
   - `app/db.py` berisi driver.
5. **`backend/app/seed.py`** (CLI `python -m app.seed [--reset] [--tanpa-gds] [--hanya-gds]`):
   - Tunggu Neo4j siap, lalu jalankan file `.cypher` berurutan (pecah per `;` di akhir baris, abaikan komentar `//`).
   - `--reset` menghapus semua data secara bertahap sebelum memuat ulang.
   - Di akhir, cetak jumlah node per label dan relasi per tipe, lalu **bandingkan dengan jumlah baris tiap CSV**.
     Kalau ada selisih, gagal dengan pesan jelas.
   - Folder Cypher diatur lewat config `CYPHER_DIR`, default `../neo4j/cypher`. Di Docker nanti `/app/cypher`.

**Selesai jika:**
- Jumlah node cocok: Lagu 94, Musisi 209, Rekaman 267, Label 39, Penerbit 3, LMK 5, Pengguna 40, Lisensi 176, Sengketa 33, Daerah 10.
- Jumlah setiap relasi sama dengan jumlah baris file `rel_*.csv`.
- Cek acak lulus:
  - rantai cover "Bengawan Solo" sampai 3 generasi;
  - pemutaran "Kopi Kampus Tuah Madani" di November ada;
  - lagu `ekspresi_budaya_tradisional` tidak punya `MENCIPTAKAN`.

### Fase 3 — GDS dan kumpulan contoh query

**Kerjakan:**
1. **`neo4j/cypher/04_gds.cypher`** (sesuai RANCANGAN §10):
   - Hapus proyeksi lama kalau ada, lalu buat proyeksi `kolaborasi` dengan agregasi `gds.graph.project(...)`
     (Cypher projection, tak berarah, properti `bobot`).
   - `gds.pageRank.write` (berbobot) → `pagerank`, `gds.louvain.write` (berbobot) → `komunitas`, `gds.betweenness.write` → `betweenness`.
   - Musisi di luar proyeksi diberi nilai 0.
   - Hitung `komunitas_genre` (genre lagu terbanyak di tiap komunitas) dan tulis ke anggotanya.
   - Hapus proyeksi di akhir.
   - Opsional: proyeksi `turunan` → `Lagu.skor_pengaruh`.
2. Seeder menjalankan `04` setelah `03`. Opsi `--hanya-gds` hanya menghitung ulang GDS.
3. **`neo4j/cypher/05_contoh_operasi.cypher`** sebagai bahan laporan dan demo di Neo4j Browser:
   - query untuk kelima operasi (baca/tulis, agregasi, multi-hop, variable-length, shortest path);
   - pembacaan hasil GDS;
   - **Cypher acuan Q1–Q3**.
   Tiap query diberi komentar bahasa Indonesia tentang maksud dan cara membacanya, dengan parameter gaya `:param`.
4. Jalankan semuanya, lalu tampilkan ke pengguna: 10 PageRank teratas, daftar komunitas beserta genrenya, dan 5 Betweenness
   teratas. Jelaskan artinya secara bisnis.

**Selesai jika:** properti GDS terisi di semua Musisi, komunitasnya masuk akal (jelaskan), dan semua query di `05` berjalan tanpa error.

### Fase 4 — Backend API data (FastAPI)

**Kerjakan:**
1. `app/main.py`:
   - router di bawah `/api` dan CORS untuk `http://localhost:5173`;
   - lifespan membuka/menutup driver;
   - kalau `AUTO_SEED=true` dan database kosong, jalankan seeder.
2. **Router** sesuai RANCANGAN §9:
   - `lagu.py`: cari, detail, turunan, pemegang-hak.
   - `pengguna.py`: cari, detail, `GET /api/pengguna/{id}/royalti?bulan=`.
   - `jalur.py`: asal bisa Label atau Musisi.
   - `statistik.py`: ringkasan, cover terbanyak, pemutaran per jenis tempat per bulan, lisensi bermasalah.
   - `analitik.py`: pagerank, komunitas, betweenness, `POST hitung-ulang`.
   - `kelola.py`: tulis.
   - Tambahan: `GET /api/kesehatan` (status Neo4j, versi GDS, jumlah node) dan daftar untuk dropdown (`/api/musisi?cari=`, `/api/label`).
   Semua query memakai parameter, tidak boleh merangkai string.
3. **`app/royalti.py`**: implementasi persis RANCANGAN §7.
   - Parameter porsi sebagai konstanta di atas file.
   - Hasil: daftar penerima (nama, peran, jenis hak, nominal, LMK penyalur, catatan/pelanggaran) dan ringkasan (dana, status dana, total per jenis hak).
4. **Endpoint tulis:**
   - Input divalidasi dengan Pydantic.
   - ID baru berawalan `UI-`, dengan `sumber = 'input_ui'`.
   - `DELETE` hanya untuk data `input_ui`.
   - Respons menyertakan Cypher yang dijalankan (untuk edukasi di UI).
5. **Respons berisi graf** menyertakan `elements` siap pakai untuk Cytoscape: node `{id, label, nama}`, edge `{source, target, tipe}`.
6. **Tes (pytest):**
   - `royalti.py` diuji dengan contoh kecil yang dihitung manual, mencakup cover, sampling, lagu daerah, tanpa label, dan bukan anggota LMK;
   - smoke test semua endpoint terhadap Neo4j yang berjalan (lewati otomatis kalau Neo4j mati);
   - uji bolak-balik tulis → baca → hapus.

**Selesai jika:** `http://localhost:8000/docs` menampilkan semua endpoint, `pytest` lulus, dan kamu menunjukkan ke pengguna
endpoint mana yang mewakili tiap jenis operasi tugas.

### Fase 5 — Agen LLM lewat OpenRouter

**Sebelum mulai:**
- Pastikan pengguna sudah mengisi `OPENROUTER_API_KEY` di `.env` (cek lewat config tanpa menampilkannya).
- Sarankan memasang batas kredit pada API key di dashboard OpenRouter, misalnya $3.
- Cek dokumentasi OpenRouter terbaru (openrouter.ai/docs) untuk nama parameter `reasoning`, `provider`, `usage`, dan format tool calling.

**Kerjakan:**
1. **`llm/klien.py`**:
   - Klien `openai.OpenAI(base_url=LLM_BASE_URL, api_key=OPENROUTER_API_KEY, default_headers={"X-Title": "JejakRoyalti"})`.
   - Panggilan `chat.completions.create` dengan `tools`, `tool_choice="auto"`, `max_tokens`, serta `extra_body` berisi
     `reasoning.effort`, `provider.require_parameters=true`, dan permintaan data biaya pada `usage`.
   - **Jangan mengirim `temperature`** (sebagian model menolaknya).
   - Catat setiap panggilan (waktu, model, token masuk/keluar, biaya) ke `backend/logs/llm_usage.jsonl`.
   - Terjemahkan error ke pesan bahasa Indonesia: 401 key salah, 402 kredit habis, 429 terlalu banyak permintaan (coba ulang maksimal 2 kali), dan timeout.
2. **`llm/validasi.py`**:
   - Tolak `LOAD CSV`, `apoc.`, `gds.`, `dbms.`, dan prosedur tulis.
   - `EXPLAIN` harus menghasilkan `query_type == 'r'`.
   - Eksekusi lewat `execute_read` di sesi READ, timeout 10 detik, maksimal 200 baris (beri tanda jika dipotong).
3. **`llm/alat.py`**, berisi 3 alat (skema JSON + implementasi):
   - `cari_entitas(teks, label?)`: fulltext `cari_nama` dengan karakter Lucene di-escape dan pencarian fuzzy, mengembalikan 5 teratas `{label, id, nama, skor}`.
   - `jalankan_cypher(query, params?)`: lewat `validasi.py`. Hasilnya diubah ke JSON; node, relasi, dan path juga diubah menjadi `elements` graf.
   - `estimasi_royalti(pengguna_id, bulan)`: memanggil `royalti.py`.
4. **`llm/prompt.py`** (prompt sistem bahasa Indonesia):
   - Isi: peran, tanggal acuan, skema (label, properti, **arah relasi**), aturan royalti (RANCANGAN §3 dan §7, ringkas), dan aturan Cypher:
     - cari entitas dulu dengan `cari_entitas` lalu pakai ID-nya;
     - `COVER_DARI` mengarah dari cover ke sumbernya;
     - variable-length maksimal `*1..5`;
     - pelanggaran lisensi hanya untuk lagu `berpencipta`;
     - pertanyaan royalti memakai `estimasi_royalti`;
     - properti GDS sudah ada di node;
     - selalu `LIMIT`.
   - Aturan menjawab: hanya dari hasil alat, sebut angka kunci, akui kalau data tidak ditemukan, sebut bahwa datanya simulasi, dan bukan nasihat hukum.
   - Sertakan **8–10 contoh** pertanyaan → Cypher yang mencakup semua jenis operasi, **tetapi tidak sama dengan Q1–Q3**:
     pakai lagu, tempat, dan label lain.
5. **`llm/agen.py`**, loop manual sampai `LLM_MAX_LANGKAH`:
   - Simpan **pesan asisten secara utuh** ke riwayat (termasuk `tool_calls` dan field penalaran seperti `reasoning_details` jika ada).
   - Jalankan setiap tool call dan kirim satu pesan `role: "tool"` per `tool_call_id`.
   - Error alat dikirim balik agar model memperbaiki.
   - Kalau batas langkah habis, minta jawaban akhir tanpa alat.
   - Kumpulkan `langkah[]`, `cypher[]`, tabel terakhir, `elements` graf, dan total biaya.
6. **`routers/tanya.py`**:
   - `POST /api/tanya {pertanyaan, model?}`.
   - `model` hanya boleh `LLM_MODEL` atau `LLM_MODEL_PEMBANDING` (daftar izin, demi menjaga anggaran).
7. **Tes tanpa biaya:** unit test validator (CREATE/MERGE/SET/DELETE/LOAD CSV/apoc ditolak, query baca lolos) dan tes loop agen dengan klien LLM palsu.
8. **Uji coba nyata:** jalankan **3 pertanyaan contoh yang bukan Q1–Q3**, tampilkan jawaban, Cypher, dan biayanya, lalu laporkan total biaya.

**Selesai jika:** tes lulus, 3 pertanyaan contoh dijawab dengan benar menurut data, dan biaya per pertanyaan dilaporkan
(perkiraan < $0,01).

### Fase 6 — Frontend Vue

**Kerjakan:**
1. Buat proyek Vite + Vue 3 di `frontend/`, dengan Tailwind CSS (plugin Vite), Vue Router, dan Cytoscape.js. Untuk tata letak
   pohon turunan boleh memakai `cytoscape-dagre`. Proxy Vite `/api` → `http://localhost:8000`.
2. **Tata letak:** sidebar 5 menu, teks UI bahasa Indonesia, dan footer *"Data lisensi, pemutaran, sengketa, dan nilai rupiah adalah simulasi."*
3. **Komponen:** `GrafView.vue` (warna per label + legenda), `TabelHasil.vue`, `BlokCypher.vue` (bisa dilipat, tombol salin),
   `PencarianEntitas.vue` (autocomplete).
4. **Halaman** sesuai RANCANGAN §11:
   - **Tanya Royalti:** riwayat chat per sesi, chip contoh pertanyaan (termasuk Q1–Q3 untuk demo), status memuat, error,
     panel langkah agen, Cypher, tabel, graf, dan lencana biaya.
   - **Jelajah Lagu:** cari lagu → info (lencana `status_hak`, daerah asal), graf pohon turunan, tabel pemegang hak + LMK, dan status lisensi tiap cover.
   - **Jalur Kolaborasi:** pilih asal (label/musisi) dan tujuan (musisi) → graf jalur + urutan langkah.
   - **Analitik:** tab PageRank, Betweenness, Komunitas (dikelompokkan, dengan genre dominan), dan Statistik, plus tombol hitung ulang GDS.
   - **Kelola Data:** form tambah cover, tambah lisensi, catat pemutaran, ubah status lisensi, dan hapus data input UI.
     Tiap aksi menampilkan Cypher yang dijalankan.

**Selesai jika:** `npm run build` lulus, semua halaman memanggil backend lokal tanpa error, dan pengguna sudah membuka
kelima halaman lalu mengonfirmasi tampilannya.

### Fase 7 — Docker penuh (satu perintah)

**Kerjakan:**
1. `backend/Dockerfile` (python:3.12-slim, uvicorn `0.0.0.0:8000`) dan `.dockerignore`.
2. `frontend/Dockerfile` multi-stage (node:20-alpine untuk build → nginx:alpine) dan `frontend/nginx.conf`
   (SPA fallback `try_files $uri /index.html`, `location /api/` → `http://backend:8000`, `proxy_read_timeout 120s`).
3. Tambahkan layanan ke `docker-compose.yml`:
   - **`backend`:** `env_file: .env`, `NEO4J_URI=bolt://neo4j:7687`, `CYPHER_DIR=/app/cypher`, `AUTO_SEED=true`.
     Volume `./neo4j/cypher:/app/cypher:ro` dan `./backend/logs:/app/logs`. `depends_on` neo4j dalam keadaan healthy. Port 8000.
   - **`frontend`:** port `8080:80`, `depends_on` backend.
4. Uji dari kondisi bersih. **Minta izin dulu** sebelum `docker compose down -v` karena perintah ini menghapus data Neo4j.
   Lalu jalankan `docker compose up -d --build`, tunggu auto-seed, dan cek `http://localhost:8080` serta `/api/kesehatan`.

**Selesai jika:** satu perintah menyalakan semuanya, data termuat otomatis, dan chat berfungsi dari dalam container.

### Fase 8 — Evaluasi 3 pertanyaan dan dokumentasi

**Kerjakan:**
1. **`eval/pertanyaan_uji.yaml`:** Q1–Q3 dengan teks **persis** seperti RANCANGAN §13, `operasi_diuji`, `cypher_acuan`
   (diambil dari `05_contoh_operasi.cypher`), `fakta_kunci` (angka/nama yang wajib muncul, diturunkan dari hasil acuan),
   dan `jumlah_run: 5`.
2. **`eval/jalankan_eval.py`** (opsi `--model`, `--run`, `--hanya-acuan`):
   - Hitung acuan langsung ke Neo4j → `eval/hasil/acuan.json`.
   - Panggil `POST /api/tanya` sebanyak N kali → `eval/hasil/run_<model>_<waktu>.jsonl`.
   - Penilaian otomatis:
     - Cypher dieksekusi tanpa error;
     - fakta kunci muncul di jawaban (normalisasi angka "1.234" = "1234" = "Rp1.234");
     - konsistensi = jumlah run yang benar ÷ N;
     - total biaya.
   - Tulis `eval/hasil/laporan_eval_<model>.md` berisi tabel RANCANGAN §13. Kolom "Narasi setia pada data?" dibiarkan
     kosong untuk dinilai manual oleh kelompok. Sertakan juga rincian tiap run (jawaban + Cypher).
3. Sebelum menjalankan, **tampilkan perkiraan biaya dan minta izin**. Jalankan model utama 5×3. Model pembanding hanya kalau pengguna setuju.
4. **`README.md` (root):**
   - deskripsi singkat, diagram arsitektur, prasyarat;
   - cara menjalankan (demo dan mode coding), cara mengisi `.env`, cara reset data, struktur folder;
   - sumber data dan lisensi: MusicBrainz CC0 dan **sitasi LaguQA CC BY-NC 4.0**;
   - aturan etika;
   - troubleshooting: port bentrok dengan Neo4j Desktop, plugin GDS gagal diunduh, kredit OpenRouter habis (402).
5. **`docs/BAHAN_LAPORAN.md`** (draf untuk diedit kelompok):
   - alasan memakai graf (RANCANGAN §4) dan diagram skema graf;
   - contoh Cypher tiap operasi beserta potongan hasilnya;
   - hasil GDS beserta interpretasinya;
   - hasil evaluasi dan keterbatasan (RANCANGAN §13).

**Selesai jika:** laporan evaluasi berisi angka nyata, README lengkap, dan kamu menyebutkan apa yang masih harus dikerjakan
manual oleh kelompok:
- menilai kolom "narasi setia pada data";
- memverifikasi 24 pencipta di `scripts/pencipta_manual.csv` (kalau berubah: jalankan ulang pipeline data, `python -m app.seed --reset`, lalu evaluasi ulang);
- membuat screenshot untuk laporan.
