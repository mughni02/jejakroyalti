# Rancangan JejakRoyalti (keputusan final kelompok)

Dokumen ini merangkum semua keputusan yang sudah disepakati. Dokumen ini menjadi **acuan tunggal** untuk membangun aplikasi.
Detail data (kolom, sumber, lisensi) ada di [`data/README.md`](../data/README.md). Urutan kerja untuk Claude Code ada di
[`docs/PROMPT_CLAUDE_CODE.md`](PROMPT_CLAUDE_CODE.md).

Tanggal acuan data: **5 Desember 2026**. Data pemutaran mencakup **September–November 2026**, jadi "bulan lalu" = **November 2026**.

---

## 1. Tugas dan pemetaan syaratnya

| Syarat tugas | Cara JejakRoyalti memenuhinya |
|---|---|
| Aplikasi basis data graf + LLM, satu studi kasus | Web app "JejakRoyalti": penelusuran hak royalti lagu, cover, dan sampling |
| Alasan graf lebih cocok daripada relasional | Bagian 4 |
| Baca/tulis dasar | Form tambah rekaman cover, lisensi, dan pemutaran; ubah status lisensi; hapus data input |
| Agregasi | Cover terbanyak, pemutaran per tempat/bulan, estimasi royalti |
| Multi-hop traversal | Pengguna → Rekaman → Lagu → Pencipta → LMK (jumlah hop tetap) |
| Variable-length pattern | Rantai turunan `[:COVER_DARI\|SAMPLING_DARI*1..5]` |
| Shortest path | Jalur kenalan terdekat dari label/musisi ke pencipta |
| GDS | PageRank, Louvain, Betweenness pada jaringan kolaborasi musisi |
| Menjawab pertanyaan bisnis | Chat "Tanya Royalti" (LLM → Cypher → jawaban) |
| Uji 3 pertanyaan + evaluasi + keterbatasan | Bagian 13, script `eval/` |

## 2. Studi kasus

**Masalah:** sepanjang 2025 ramai polemik royalti musik di Indonesia, seperti penyanyi digugat karena membawakan lagu
tanpa izin, kafe yang takut memutar musik, dan pembagian royalti yang dianggap tidak transparan. Akarnya sama: **sulit
menelusuri siapa berhak atas apa**, karena satu lagu punya banyak versi, banyak pemegang hak, dan banyak turunan.

**Posisi aplikasi:** prototipe "pusat data lagu dan musik" berbasis graf (diamanatkan PP 56/2021), dengan data di
Pekanbaru sebagai contoh.

| Pengguna sasaran | Pertanyaan khas |
|---|---|
| Analis LMK/LMKN | Siapa saja yang berhak atas royalti dari pemutaran di kafe X? |
| Label/penerbit | Cover lagu kami mana yang belum berlisensi? |
| Pemilik kafe | Apakah lisensi saya aktif? Lagu apa yang diputar dan siapa pemegang haknya? |
| Pencipta | Lagu saya dicover siapa saja dan seberapa sering diputar? |

**Di luar lingkup:** bukan sistem pembayaran sungguhan, bukan nasihat hukum, tarif royalti adalah simulasi, dan tidak
terhubung ke sistem LMKN.

## 3. Aturan royalti yang dimodelkan

Dasar: UU 28/2014 tentang Hak Cipta dan PP 56/2021.

- **Lagu ≠ Rekaman.** Lagu (karya cipta) dimiliki pencipta. Rekaman adalah satu versi lagu (asli, cover, sampling).
- **Hak Cipta** milik pencipta (dan penerbit). **Hak Terkait** milik pelaku (penyanyi/musisi) dan produser (label).

| Situasi | Hak Cipta → | Hak Terkait → |
|---|---|---|
| Memutar rekaman **asli** | Pencipta lagu | Pelaku dan label rekaman asli |
| Memutar rekaman **cover** | Pencipta lagu **asli** | Pelaku dan label **cover** (penyanyi asli tidak dapat) |
| Memutar rekaman **sampling** | Pencipta lagu baru **dan** pencipta lagu yang disampling | Pelaku/label rekaman baru, ditambah pemilik master yang disampling |
| Lagu **ekspresi budaya tradisional** (lagu daerah tanpa pencipta) | **Dipegang negara** (UU 28/2014 Pasal 38). Tidak ada node pencipta, cover tidak butuh lisensi pencipta | Pelaku dan label versi tersebut |

- **Lembaga:** LMKN menarik royalti dari pengguna komersial lewat lisensi pengumuman (*blanket license*), lalu
  menyalurkannya lewat LMK ke anggotanya. Pencipta/penerbit → LMK hak cipta, pelaku → LMK pelaku, label → LMK produser.
- **Lisensi:** pengguna memegang lisensi pengumuman. Cover/sampling butuh lisensi dari pencipta.
  **"Cover tanpa lisensi aktif" hanya berlaku untuk lagu `status_hak = 'berpencipta'`.**

## 4. Kenapa graf, bukan tabel relasional

1. **Rantai turunan yang dalamnya tidak tentu.** Cover dari cover lalu disampling: SQL butuh *recursive CTE*, Cypher cukup `[:COVER_DARI|SAMPLING_DARI*1..5]`.
2. **Satu orang banyak peran.** Seseorang bisa pencipta, penyanyi, dan anggota band sekaligus. Cukup satu node dengan beberapa relasi.
3. **"Siapa berhak" adalah penelusuran jalur:** pemutaran → rekaman → (turunan) → lagu → pencipta → LMK. Di SQL itu 5–7 JOIN, di graf satu pola.
4. **Analisis jaringan (GDS)** seperti komunitas musisi dan musisi paling berpengaruh tidak praktis di SQL.
5. **Skema fleksibel.** Menambah jenis turunan atau label baru (contoh: `Daerah`) tanpa migrasi tabel.

## 5. Data (sudah selesai)

Data siap pakai ada di `data/final/` (27 file CSV). Data ini gabungan data asli **MusicBrainz** (CC0), **LaguQA** dari Kaggle
(CC BY-NC 4.0, wajib dicantumkan), dan data **sintetis** (seed tetap 2026).

| Node | Jumlah | | Node | Jumlah |
|---|---|---|---|---|
| Lagu | 94 | | LMK | 5 |
| Musisi | 209 | | Daerah | 10 |
| Rekaman | 267 | | Pengguna | 40 |
| Label | 39 | | Lisensi | 176 |
| Penerbit | 3 | | Sengketa | 33 |

Relasi `MEMUTAR`: 3.884 baris (40.792 kali putar).

**Aturan etika (wajib dijaga di aplikasi dan laporan):**
- Status tidak berlisensi dan sengketa hanya dikenakan ke rekaman/tempat **fiktif**. Pelapor sengketa adalah LMK fiktif.
- Semua angka rupiah adalah simulasi. Data ini bukan data royalti atau sengketa sungguhan.

**Pekerjaan kelompok yang belum selesai:** memverifikasi 24 pencipta di `scripts/pencipta_manual.csv` (lewat kredit
Spotify: lagu → ⋯ → *Lihat kredit*). Kalau ada perubahan, jalankan ulang pipeline data, validasi, lalu muat ulang Neo4j.

## 6. Skema graf di Neo4j

**10 label node:**

| Label | Kunci unik | Properti (tipe) |
|---|---|---|
| `Lagu` | `lagu_id` | judul, genre, bahasa, tahun (int), kategori (`populer`/`nasional`/`daerah`), status_hak (`berpencipta`/`ekspresi_budaya_tradisional`), sumber |
| `Musisi` | `musisi_id` | nama, tipe (`Person`/`Group`), negara, sumber; hasil GDS: pagerank, komunitas, komunitas_genre, betweenness |
| `Rekaman` | `rekaman_id` | judul, jenis (`asli`/`cover`/`sampling`), gaya, tahun (int), sumber |
| `Label` | `label_id` | nama, sumber |
| `Penerbit` | `penerbit_id` | nama, sumber |
| `LMK` | `lmk_id` | nama, jenis (`nasional`/`hak_cipta`/`hak_terkait_pelaku`/`hak_terkait_produser`) |
| `Pengguna` | `pengguna_id` | nama, jenis (kafe/restoran/hotel/karaoke/pusat_perbelanjaan), kecamatan, kota, kapasitas (int), satuan_kapasitas, sumber |
| `Lisensi` | `lisensi_id` | no_lisensi, jenis (`pengumuman`/`cover`/`sampling`), berlaku_dari (date), berlaku_hingga (date), status, nilai_rp (int), sumber |
| `Sengketa` | `sengketa_id` | tanggal (date), kategori, status, nilai_klaim_rp (int), deskripsi (teks), sumber |
| `Daerah` | `daerah_id` | nama |

**17 jenis relasi** (arah penting, terutama `COVER_DARI` yang mengarah **dari cover ke sumbernya**):

```
(Musisi)-[:MENCIPTAKAN {peran, porsi}]->(Lagu)          (Lisensi)-[:MENGIZINKAN]->(Rekaman)
(Musisi)-[:MEMBAWAKAN]->(Rekaman)                         (Lisensi)-[:ATAS]->(Lagu)
(Rekaman)-[:MEREKAM]->(Lagu)                              (Lisensi)-[:DITERBITKAN_OLEH]->(LMK)
(Label)-[:MERILIS]->(Rekaman)                             (Pengguna|Label|Musisi)-[:MEMEGANG]->(Lisensi)
(Penerbit)-[:MENERBITKAN]->(Lagu)                         (Pengguna)-[:MEMUTAR {bulan, jumlah}]->(Rekaman)
(Rekaman)-[:COVER_DARI]->(Rekaman)                        (LMK)-[:MELAPORKAN]->(Sengketa)
(Rekaman)-[:SAMPLING_DARI {detik}]->(Rekaman)             (Sengketa)-[:TERKAIT]->(Rekaman|Pengguna)
(Musisi)-[:ANGGOTA_DARI]->(Musisi:Group)                  (Lagu)-[:BERASAL_DARI]->(Daerah)
(Musisi|Label|Penerbit)-[:ANGGOTA]->(LMK)
```

Satu baris `rel_memutar.csv` menjadi satu relasi `MEMUTAR` per bulan, jadi pakai `CREATE`, bukan `MERGE` tanpa bulan.

**Constraint dan index:**
- Constraint unik untuk kunci setiap label.
- Index biasa: `Rekaman.jenis`, `Lisensi.status`, `Lisensi.jenis`, `Lagu.status_hak`, `Lagu.kategori`, `Pengguna.jenis`, `Sengketa.kategori`.
- Fulltext `cari_nama` pada `Lagu|Rekaman|Musisi|Pengguna|Label|Penerbit|LMK|Daerah` atas `[judul, nama]`, agar "lagu kangen" → *Kangen (Ku Akan Datang)*.
- Fulltext `cari_sengketa` pada `Sengketa.deskripsi`.

## 7. Model estimasi royalti (simulasi)

Dipakai oleh endpoint royalti dan alat LLM `estimasi_royalti`. Semua parameter ada di satu file, `backend/app/royalti.py`.

1. **Dana bulanan pengguna** = `nilai_rp` lisensi pengumuman ÷ 12.
   - Lisensi **berlaku** pada bulan itu (rentang tanggal mencakup bulan, status bukan `dicabut`): dana berstatus **tersalurkan**.
   - Lisensi **tidak berlaku** pada bulan itu: dana berstatus **terutang**.
   - **Tanpa lisensi:** pakai median `nilai_rp` lisensi pengumuman pengguna sejenis, dengan status **potensi (tanpa lisensi)**.
2. Dana dibagi ke tiap rekaman **sebanding jumlah putar** bulan itu.
3. Bagian tiap rekaman: **50% hak cipta, 50% hak terkait**.
4. **Hak cipta:**
   - Dibagi ke pencipta lagu menurut `porsi`. Rekaman cover tetap ke pencipta lagu aslinya.
   - Rekaman **sampling**: 70% ke pencipta lagu baru, 30% ke pencipta lagu yang disampling.
   - Lagu **ekspresi budaya tradisional**: penerima khusus "Negara (ekspresi budaya tradisional)", dikelola LMKN.
5. **Hak terkait:**
   - 50% pelaku (`MEMBAWAKAN`, dibagi rata; grup dihitung sebagai satu penerima) dan 50% produser (`Label` yang `MERILIS`).
   - Tanpa label: seluruh hak terkait ke pelaku.
   - Sampling: 80% ke pemegang hak rekaman baru, 20% ke pelaku dan label master yang disampling.
6. **Penyaluran:** tiap penerima disalurkan ke LMK tempatnya menjadi `ANGGOTA`. Bukan anggota: "ditahan di LMKN (belum anggota LMK)".
7. Cover tanpa lisensi aktif atau sampling tanpa izin **tetap dihitung**, tetapi diberi tanda pelanggaran.
8. Penerbit hanya ditampilkan sebagai pengelola hak cipta, tidak mendapat bagian terpisah. Ini disebut sebagai keterbatasan.

## 8. Arsitektur

```
┌──────────────────────────────── docker compose ────────────────────────────────┐
│  ┌──────────────┐  /api/*  ┌──────────────────────────┐  Bolt  ┌──────────────┐ │
│  │ frontend     │ ───────► │ backend (FastAPI)        │ ─────► │ neo4j        │ │
│  │ Vue + Nginx  │ (proxy)  │ ├─ API data & analitik   │        │ + GDS + APOC │ │
│  │ :8080        │          │ ├─ Agen LLM (3 alat)     │        │ :7474 :7687  │ │
│  └──────────────┘          │ └─ Seeder (muat data)    │        └──────▲───────┘ │
│                            └────────────┬─────────────┘               │         │
│                                         │ HTTPS            LOAD CSV dari        │
│                                         ▼                  ./data/final → /import│
│                               OpenRouter API (LLM)                               │
└──────────────────────────────────────────────────────────────────────────────────┘
```

| Komponen | Teknologi | Tugas |
|---|---|---|
| Database | Neo4j `2026.10.2` (Docker), plugin GDS + APOC | Graf, Cypher, algoritma GDS |
| Seeder | Python (bagian backend) | Kalau DB kosong: jalankan `neo4j/cypher/01..04` (skema, node, relasi, GDS) |
| Backend | Python 3.12, FastAPI, driver `neo4j`, SDK `openai` (ke OpenRouter) | API data, analitik, tulis, dan agen LLM |
| Frontend | Vue 3 + Vite + Tailwind CSS + Vue Router + Cytoscape.js; disajikan Nginx | 5 halaman (bagian 11) |
| Evaluasi | Script Python di `eval/` | Uji 3 pertanyaan dan buat tabel laporan |

**Cara menjalankan:**
- **Demo:** `docker compose up -d --build`, buka `http://localhost:8080`. Neo4j Browser ada di `http://localhost:7474`.
- **Coding:** `docker compose up -d neo4j`, backend `uvicorn app.main:app --reload` (port 8000), frontend `npm run dev`
  (Vite meneruskan `/api` ke backend).
- Instance Neo4j Desktop harus **dimatikan** dulu karena memakai port 7474/7687 yang sama.

## 9. Pemetaan operasi ke Cypher dan API

| Operasi | Contoh pola | Endpoint |
|---|---|---|
| Baca dasar | `MATCH (l:Lagu) WHERE ...` | `GET /api/lagu?cari=`, `GET /api/lagu/{id}` |
| Tulis dasar | `CREATE` rekaman cover, `MERGE` pemutaran, `SET` status lisensi, `DETACH DELETE` data input UI | `POST /api/rekaman`, `POST /api/lisensi`, `PATCH /api/lisensi/{id}`, `POST /api/pemutaran`, `DELETE /api/rekaman/{id}` |
| Agregasi | `count`, `sum`, `collect` + `ORDER BY` | `GET /api/statistik/...` |
| Multi-hop | `(p:Pengguna)-[:MEMUTAR]->(:Rekaman)-[:MEREKAM]->(:Lagu)<-[:MENCIPTAKAN]-(m)-[:ANGGOTA]->(k:LMK)` | `GET /api/lagu/{id}/pemegang-hak`, `GET /api/pengguna/{id}/royalti?bulan=` |
| Variable-length | `(t:Rekaman)-[:COVER_DARI\|SAMPLING_DARI*1..5]->(asli)` | `GET /api/lagu/{id}/turunan` |
| Shortest path | `shortestPath((a)-[:MERILIS\|MEMBAWAKAN\|MEREKAM\|MENCIPTAKAN\|ANGGOTA_DARI*..10]-(b))` | `GET /api/jalur?dari=&ke=` |
| GDS | Hasil ditulis ke node (`m.pagerank`, ...) | `GET /api/analitik/{pagerank\|komunitas\|betweenness}`, `POST /api/analitik/hitung-ulang` |

Hanya data yang dibuat lewat UI (`sumber = 'input_ui'`) yang boleh dihapus. Setelah ada operasi tulis, hasil GDS menjadi
usang dan dihitung ulang lewat tombol atau endpoint `hitung-ulang`.

## 10. GDS

**Proyeksi `kolaborasi`** (Musisi ↔ Musisi, tak berarah):
- Dua musisi terhubung jika terlibat pada **lagu yang sama**, baik sebagai pencipta lagu itu maupun pembawa rekaman lagu itu, atau jika **satu band** (`ANGGOTA_DARI`).
- `bobot` = jumlah lagu bersama, ditambah 1 untuk satu band.

| Algoritma | Ditulis ke | Makna bisnis |
|---|---|---|
| PageRank (berbobot) | `m.pagerank` | Pencipta/musisi paling berpengaruh, prioritas pengawasan hak |
| Louvain (berbobot) | `m.komunitas` + `m.komunitas_genre` (genre dominan lagu di komunitas itu) | Skena musisi, untuk segmentasi |
| Betweenness | `m.betweenness` | Musisi penghubung antarkomunitas, perantara negosiasi lisensi |

Musisi tanpa kolaborasi tidak masuk proyeksi, jadi beri nilai 0. **Opsional:** proyeksi `turunan` (Rekaman lewat
`COVER_DARI|SAMPLING_DARI`) untuk PageRank, lalu diagregasi ke `l.skor_pengaruh`.

## 11. Frontend (5 halaman)

| Halaman | Isi |
|---|---|
| 💬 Tanya Royalti | Chat. Tiap jawaban menampilkan Cypher (bisa dibuka), langkah agen, tabel hasil, graf (jika ada), dan biaya token |
| 🌳 Jelajah Lagu | Cari lagu → pohon turunan (asli → cover → cover dari cover → sampling), pemegang hak, daerah asal, dan status hak |
| 🔗 Jalur Kolaborasi | Pilih label/musisi asal dan musisi tujuan → jalur terpendek sebagai graf |
| 📊 Analitik | Peringkat PageRank/Betweenness, komunitas Louvain, statistik pemutaran dan lisensi, tombol hitung ulang GDS |
| 📝 Kelola Data | Form tambah cover, lisensi, dan pemutaran; ubah status lisensi; hapus data input UI |

Ada catatan tetap di footer: *"Data lisensi, pemutaran, sengketa, dan nilai rupiah adalah simulasi."*

## 12. Integrasi LLM (OpenRouter)

**Penyedia: OpenRouter** (API kompatibel OpenAI, `https://openrouter.ai/api/v1`). Kredit kelompok **$4**.

| | Model | Harga per 1 juta token (input / output)* | Peran |
|---|---|---|---|
| **Utama** | `anthropic/claude-haiku-5.5` | $0,10 / $0,50 | Murah, cepat, tool calling andal |
| Cadangan 1 | `openai/gpt-6-luna` | $0,10 / $0,50 | Pembanding di evaluasi |
| Cadangan 2 | `deepseek/deepseek-v4.1-flash` | $0,05 / $0,48 | Paling murah |

\*Harga dari daftar model OpenRouter per 5 Desember 2026. Cek ulang sebelum dipakai. Model `:free` tidak dipakai untuk
evaluasi karena kuota dan kemampuan *tool calling*-nya tidak menentu.

**Perkiraan biaya:** satu pertanyaan (≤6 langkah, prompt ±6 ribu token) ≈ **$0,002–0,01**. Evaluasi (3 pertanyaan × 5 kali)
< **$0,15**. Kredit $4 cukup untuk ratusan pertanyaan. Pengaman biaya:
- Pasang **batas kredit pada API key** di dashboard OpenRouter (misalnya $3).
- Batas `max_tokens` per panggilan dan maksimal 6 langkah agen.
- Setiap panggilan dicatat (token dan biaya) di `backend/logs/llm_usage.jsonl`.

**Pola agen (tool calling, maksimal 6 langkah):**

```
Pertanyaan ──► LLM (prompt sistem: skema + aturan royalti + contoh) ──┬─► cari_entitas(teks, label?)     → fulltext index
                       ▲                                              ├─► jalankan_cypher(query, params) → validasi → sesi READ
                       └──────── hasil alat / pesan error ◄────────────┴─► estimasi_royalti(pengguna, bulan) → template teruji
LLM menyusun jawaban HANYA dari hasil alat → {jawaban, langkah[], cypher[], tabel, graf, biaya}
```

- **Pengaman `jalankan_cypher`:**
  - `EXPLAIN` dulu: tolak jika `query_type` bukan read-only.
  - Tolak `LOAD CSV`, `apoc.*`, `gds.*`, dan `dbms.*`.
  - Dijalankan di sesi **READ** dengan timeout 10 detik, maksimal 200 baris.
  - Error dikembalikan ke LLM agar diperbaiki.
- **Prompt sistem** berisi:
  - skema (label, properti, arah relasi) dan aturan royalti (bagian 3 dan 7);
  - tanggal acuan;
  - aturan menjawab: bahasa Indonesia, hanya dari data, sebut angka, sebut bahwa datanya simulasi, bukan nasihat hukum;
  - 8–10 contoh pertanyaan → Cypher yang **tidak sama** dengan 3 pertanyaan uji.
- Operasi tulis **hanya** lewat form, tidak pernah lewat LLM.

## 13. Tiga pertanyaan uji dan evaluasi

| # | Pertanyaan bisnis | Yang diuji |
|---|---|---|
| **Q1** | "Lagu **Bengawan Solo** sudah dicover berapa kali, termasuk cover dari cover? Cover mana yang belum punya lisensi aktif, dan berapa kali cover itu diputar di tempat usaha Pekanbaru pada **November 2026**?" | Variable-length, filter lisensi, agregasi |
| **Q2** | "**Kopi Kampus Tuah Madani** banyak memutar lagu pada November 2026. Siapa saja pemegang hak (pencipta, penyanyi, label) yang berhak atas royaltinya, berapa estimasi bagian masing-masing, dan lewat LMK mana disalurkan?" | Multi-hop, aturan cover/sampling/lagu daerah, agregasi |
| **Q3** | "Di antara pencipta yang karyanya pernah dilaporkan dalam sengketa, siapa yang paling berpengaruh di jaringan kolaborasi dan di komunitas mana ia berada? Apa keluhan utama dalam laporan-laporan sengketa itu, dan lewat jalur siapa label **Rekam Teduh Records** bisa menghubunginya paling cepat?" | GDS (PageRank + Louvain), shortest path, rangkuman teks oleh LLM |

Angka indikatif dari data saat ini (acuan resmi tetap hasil Cypher acuan):
- **Q1:** Bengawan Solo punya 9 cover, rantai terdalam 3 generasi, dan 1 cover tanpa lisensi aktif yang diputar 19 kali pada November.
- **Q2:** pada November tempat ini memutar 41 rekaman sebanyak 489 kali. Rekamannya terdiri dari 33 cover, 5 asli, dan 3 sampling; 4 di antaranya rekaman lagu daerah. Lisensinya aktif senilai Rp3.300.000/tahun, jadi dana November = Rp275.000.
- **Q3:** pencipta yang punya sengketa antara lain Ahmad Dhani, Eross Candra, Gesang Martohartono, Iwan Fals, Ariel, dan Didi Kempot (masing-masing 2). Pemenangnya ditentukan PageRank.

**Cara evaluasi:**
1. Tulis **Cypher acuan** manual untuk tiap pertanyaan. Hasilnya menjadi kunci jawaban (`eval/hasil/acuan.json`).
2. Jalankan tiap pertanyaan **5 kali** lewat `POST /api/tanya` dengan model utama, dan boleh juga dengan satu model cadangan sebagai pembanding.
3. Isi tabel penilaian:

| Pertanyaan | Cypher LLM benar? | Data cocok dengan acuan? | Narasi setia pada data? | Konsistensi | Biaya | Catatan |
|---|---|---|---|---|---|---|
| Q1 | ✅/⚠️/❌ (otomatis) | sama/sebagian/salah (otomatis: fakta kunci) | ya/tidak (**dinilai manual oleh kelompok**) | x/5 | $ | … |

**Keterbatasan yang dibahas di laporan:**
- Model royalti disederhanakan. Tarif riil dihitung per kursi/luas per tahun; porsi 50/50 dan 70/30 adalah asumsi.
- Data lisensi, pemutaran, dan sengketa sintetis. Data kredit pencipta lagu Indonesia di sumber terbuka tidak lengkap (24 pencipta diisi manual).
- Judul lagu bisa kembar atau mirip, sehingga LLM bisa salah memilih entitas.
- LLM bisa salah arah relasi (misalnya `COVER_DARI` terbalik) atau lupa memakai variable-length.
- Jawaban bisa berbeda antar-run (non-deterministik).
- Hasil GDS adalah snapshot, sehingga harus dihitung ulang setelah data berubah.
- Batas hukum cover, aransemen, dan medley tidak selalu tegas. Status domain publik (pencipta wafat > 70 tahun) belum dimodelkan.
- Penerbit tidak mendapat bagian terpisah. Aplikasi ini bukan nasihat hukum.

## 14. Struktur folder target

```
D:\bgd
├── CLAUDE.md                  ← aturan kerja untuk Claude Code
├── README.md                  ← cara menjalankan (dibuat di fase akhir)
├── docker-compose.yml   .env.example   .gitignore
├── docs\  RANCANGAN.md  PROMPT_CLAUDE_CODE.md
├── data\  scripts\            ← SUDAH SELESAI (jangan diubah tanpa alasan)
├── neo4j\cypher\  01_skema.cypher  02_node.cypher  03_relasi.cypher  04_gds.cypher  05_contoh_operasi.cypher
├── backend\
│   ├── Dockerfile  requirements.txt  tests\
│   └── app\  main.py  config.py  db.py  seed.py  royalti.py
│       ├── routers\  tanya.py  lagu.py  pengguna.py  jalur.py  statistik.py  analitik.py  kelola.py
│       └── llm\      klien.py  prompt.py  alat.py  agen.py  validasi.py
├── frontend\  Dockerfile  nginx.conf  src\pages\  src\components\
└── eval\  pertanyaan_uji.yaml  jalankan_eval.py  hasil\
```
