# Catatan perubahan JejakRoyalti

## 2026-12-28 · Desain liquid glass: 3 preview, aset di Canva, dan preview 1 diterapkan ke web

Permintaan pengguna: saat web dibuka hanya terlihat gambar latar dan deretan aplikasi di bawah seperti dok macOS.
Ikon chatbot diklik, lalu chatbot muncul dengan animasi. Gayanya liquid glass dengan latar buram. Versi HP dilewati.

**Preview dan aset (`desain/liquid-glass/`, baru):**
- `preview-1-jendela.html`, `preview-2-lembar-kaca.html`, `preview-3-ruang-graf.html`: tiga desain yang bisa diklik,
  cukup dibuka di Chrome atau Edge. Tangkapan layarnya di `hasil/`.
- `aset/`: gambar latar dari pengguna (diperbesar di Canva) dan 6 ikon aplikasi. Isi contohnya (`bersama/`) dari
  jawaban asli di `eval/hasil`, dibuat dengan `buat_data.mjs`.
- Canva: desain "JejakRoyalti Liquid Glass: ikon dan preview" (14 halaman), https://www.canva.com/d/xWlnuGo2V6yUxgD

**Preview 1 (Jendela) diterapkan ke web:**
- Alamat berubah: `/` sekarang tampilan awal (latar + dok). Chatbot pindah dari `/` ke `/tanya`.
  Alamat lain tetap (`/lagu/:id`, `/jalur`, `/analitik/:tab`, `/kelola`), dan semuanya dibuka di satu jendela kaca.
- Klik ikon = buka, klik ikon lain = pindah, klik ikon yang aktif, tombol ×, atau Esc = tutup.
- Jendela "dituang" dari ikonnya dan kembali ke sana saat ditutup. Kalau setelan Windows mengurangi animasi, langsung terbuka.
- Semua fitur chatbot tetap ada: pertanyaan uji, graf bukti, klik node, langkah, Cypher, tabel, ganti model, tulis ulang,
  reset, dan biaya. Isi jawaban dipilih lewat tab di sisi kiri jendela.
- Menutup jendela saat LLM masih menjawab tidak membuang jawabannya. Ikon chatbot diberi titik hijau kalau jawabannya sudah datang.
- Tema dan status Neo4j/GDS/LLM pindah ke ikon paling kanan (Tampilan).
- Graf: node bulat dengan ikon jenisnya. Ukuran huruf tetap, jarak antar node yang menyesuaikan lebar kartu, dan
  tulisan tidak lagi bertumpuk. Graf berbentuk rantai (pertanyaan uji 3) digambar dari kiri ke kanan.

**File baru** (`frontend/src/`): `components/` Dok, Kaca, KepalaJendela, PanelTampilan, Kabar, GrafMini,
`tanya/` (DaftarTanya, Jawaban, Wajah); `lib/` kaca, gerak, percakapan, status, kabar, mini-uji, ikon-node; `assets/`.
**Ditulis ulang:** `App.vue`, `router.js`, `style.css`, `lib/warna.js`, `pages/TanyaRoyalti.vue`, tata letak di `components/GrafView.vue`.
**Dihapus** (tidak dipakai lagi, masih ada di riwayat git): `components/KepalaHalaman.vue`, `components/BolaJejak.vue`.
**Tidak berubah:** backend, database, dan isi `data/final`.

**Pengecekan:** 62 pemeriksaan otomatis (buka/tutup, tanya, galat dan coba lagi, reset, Esc, tautan langsung, papan ketik) di
hasil build Docker. 59 langsung lolos; 3 di bagian chatbot gagal saat banyak halaman diuji bersamaan, lalu lolos saat diulang
sendiri. Kontras teks minimal 4,5:1 di kedua tema. Jawaban chatbot memakai rekaman evaluasi, jadi tidak ada kredit LLM terpakai.
Container frontend sudah dibangun ulang, `docs/NASKAH_PRESENTASI.md` disesuaikan dengan tampilan baru.

**Batasan:** pembiasan di tepi kaca hanya ada di Chrome dan Edge. Di browser lain kacanya tetap buram, tanpa pembiasan.

---

## 2026-12-27 · Evaluasi 3 pertanyaan uji (15 run asli) + slide presentasi di Canva + naskah

Permintaan pengguna: cek kesesuaian proyek dengan ketentuan tugas, lalu buat PPT-nya lewat Canva yang
terhubung. Izin menjalankan evaluasi sudah diberikan (5x per pertanyaan).

**Evaluasi (`eval/`, baru, belum di-commit):**
- `pertanyaan_uji.yaml`: teks 3 pertanyaan uji, parameter, dan `cypher_acuan` tiap fakta kunci.
- `jalankan_eval.py`: menjalankan tiap pertanyaan 5x ke `/api/tanya` (biaya nyata OpenRouter), menyimpan
  seluruh respons ke `hasil/run_<model>_<waktu>.jsonl`, lalu menilai otomatis dengan membandingkan fakta
  kunci terhadap `hasil/acuan.json` (dihasilkan dari query Cypher acuan langsung ke Neo4j).
  Ditambahkan opsi `--nilai-ulang <file.jsonl>` untuk menilai ulang tanpa memanggil LLM lagi (gratis).
  - Perbaikan bug skor: nominal rupiah di tabel Q2 tidak lagi mewajibkan "Rp" persis di dekatnya;
    cukup dekat nama penerima atau kata "rp" dalam 120 karakter (sebelumnya Q2 salah tercatat 0/5).
  - Kolom laporan "Cypher LLM benar?" diganti namanya jadi "Cypher jalan tanpa error?" karena kolom itu
    hanya mengecek query bisa dieksekusi, bukan logikanya benar.
- `hasil/run_claude-haiku-5.5_20261227-2322.jsonl`: 15 run asli (3 pertanyaan × 5), model
  `anthropic/claude-haiku-5.5`. Biaya total $0,068.
- `hasil/laporan_eval_claude-haiku-5.5.md`: laporan lengkap tiap run (maksud, langkah, hasil, catatan,
  cypher, biaya) + ringkasan. **Hasil: Q1 cover Bengawan Solo benar penuh hanya 1/5 (16/20 fakta benar;
  3 run salah hitung jumlah putar jadi 38 padahal 19 karena dijumlahkan setelah OPTIONAL MATCH penyanyi
  dua orang; 1 run memilih rekaman lain berjudul sama persis). Q2 royalti dan Q3 sengketa benar penuh 5/5
  (40/40 dan 30/30 fakta), tetapi narasi tambahan di 1 run Q2 dan 1 run Q3 keliru (lihat
  `hasil/pengecekan_narasi.md`).**
- `hasil/pengecekan_narasi.md` (baru): pengecekan kalimat naratif (bukan cuma angka fakta kunci) oleh
  AI untuk tiap run, ditandai jelas sebagai draf yang masih perlu diverifikasi kelompok sebelum mengisi
  kolom "Narasi setia pada data?" di laporan. Termasuk tabel nilai klaim sengketa yang dijumlahkan
  berulang pada Q3 run 3, dan usulan perbaikan prompt (belum diterapkan).

**Slide presentasi (Canva, desain "JejakRoyalti", 17 halaman):** dibuat dari nol mengikuti isi
`docs/RANCANGAN.md` dan hasil evaluasi di atas: judul, masalah, alasan memilih graf, model graf,
arsitektur, baca/tulis/agregasi, variable-length & multi-hop, shortest path, GDS (PageRank/Betweenness),
Louvain, integrasi LLM, 3 slide pertanyaan uji dengan tabel fakta vs acuan, ringkasan evaluasi,
keterbatasan, dan kesimpulan + sumber data (sitasi LaguQA tetap ada). Dicocokkan ulang dengan kode
(kueri `MERGE`/`SET` pemutaran, bobot proyeksi kolaborasi GDS, label "simulasi" pada dana royalti) dan
diberi catatan pembicara per halaman. Edit link: https://canva.link/ks46clyo96q96dg — slide 1 masih
perlu diisi manual nama anggota dan NIM.

**`docs/NASKAH_PRESENTASI.md`** (baru): naskah lengkap per slide untuk dibaca saat latihan (perkiraan
9–11 menit tanpa demo), termasuk langkah demo singkat dan draf jawaban untuk pertanyaan yang mungkin
ditanya dosen/teman.

**Status ketentuan tugas:** 6/6 terpenuhi, termasuk butir terakhir (3 pertanyaan diuji, dinilai, dan
keterbatasannya dijelaskan) yang baru selesai lewat evaluasi ini.


Semua perubahan file dicatat di sini (terbaru di atas). Git commit menyusul sesuai keputusan kelompok.

---

## 2026-12-27 · Desain FigCraft diterapkan ke web + node graf bisa diklik untuk pindah halaman

Permintaan pengguna: tetap 5 halaman (bukan one page), pakai desain baru, dan klik node di graf bukti membuka halaman terkait.

**Klik node → pindah halaman** (graf bukti di Tanya Royalti dan graf di Jalur Kolaborasi):

| Node | Halaman yang terbuka |
|---|---|
| Lagu | Jelajah Lagu untuk lagu itu |
| Rekaman | Jelajah Lagu untuk lagunya, baris rekaman itu disorot di tabel |
| Musisi | Jalur Kolaborasi, kolom "Ke" sudah terisi (`/jalur?ke=<musisi_id>`) |
| Label | Jalur Kolaborasi, kolom "Dari" sudah terisi (`/jalur?dari=<label_id>`) |
| LMK, lisensi, tempat usaha, sengketa, dll. | Tidak pindah, hanya menampilkan keterangan node |

Arahkan kursor ke node untuk melihat namanya. Tombol **Kembali ke jawaban** (atau tombol Kembali browser) memulihkan jawaban dan posisi gulir.

**Tampilan:**
- Panel besar membulat di atas gradasi teal; isi bergulir di dalam panel. Menu jadi rel ikon, nama menu muncul saat kursor di atasnya.
  Rincian status (Neo4j, GDS, LLM) muncul saat kursor di atas "Neo4j siap".
- Tanya Royalti: layar awal dengan pohon cover Bengawan Solo dan 3 kartu pertanyaan uji; jawaban di kiri, graf bukti di kanan.
  Empat contoh pertanyaan lain sekarang ada di tombol **Pertanyaan**.
- Pilihan model jadi satu tombol di kotak tanya: klik untuk berganti antara model utama dan pembanding.
- Jalur Kolaborasi: jalur ditulis juga sebagai kalimat ("Cara membaca jalur ini").
- Analitik: tab baru **Ringkasan** (angka utama, 8 musisi teratas, grafik pemutaran) jadi tab pertama; "Statistik" jadi "Cover dan lisensi".
- Mode terang dan layar HP dibuatkan turunannya (desain FigCraft hanya versi gelap untuk laptop).
- Biaya memakai koma desimal ($0,0027).

**File:** baru `lib/tujuan.js`, `components/BolaJejak.vue`, `components/CatatanKaki.vue`; dihapus `components/LogoJejak.vue` (tidak dipakai lagi);
diubah `App.vue`, `router.js`, `style.css`, kelima halaman, `GrafView.vue`, dan komponen kecil. **Backend tidak diubah.**

**Pengujian** (Edge otomatis ke Neo4j asli; jawaban LLM dipalsukan sehingga tidak memakai kredit): klik lagu, rekaman, musisi, dan LMK;
tombol kembali; ulangi, reset, dan klik dua kali; ganti tema; 1440x900, 1366x680, dan 390x844. Tidak ada galat di konsol.

## 2026-12-27 · Desain UI baru di FigCraft

Permintaan pengguna: revisi UI mengikuti template referensi (panel gelap membulat, gradasi teal, rel ikon kiri, kotak tanya di tengah),
disesuaikan dengan proyek ini, di file baru (bukan file ZaitunOrganik).
- File: `Documents/ArtCraft/Agents/FigCraft/JejakRoyalti/JejakRoyalti-UI.figcraft` (di OneDrive) + 6 PNG 2x di folder yang sama.
- Halaman **Layar**: Tanya Royalti (awal, jawaban), Jelajah Lagu, Jalur Kolaborasi, Analitik, Kelola Data (1440 x 900).
- Halaman **Komponen**: 15 ikon, tombol navigasi, rel, bingkai layar, pil, kartu pertanyaan, kotak tanya, node graf (6 jenis),
  baris data, isian, tombol utama, kepala halaman, angka ringkas; 16 variabel warna (warna node sama dengan mode gelap web).
- Isi memakai data asli dari API. Logo, bola kaca, dan teks template tidak dipakai; bola diganti pohon cover Bengawan Solo.
- Kode frontend **tidak diubah**.

## 2026-12-15 · Perbaikan graf bukti: jawaban berbentuk daftar tidak punya graf

Temuan pengguna: graf node tidak terlihat untuk sebagian jawaban. Penyebab: untuk jawaban berupa daftar entitas tanpa relasi
(mis. 5 tempat karaoke teratas), node yang cocok lewat nama dibuang karena "tidak berhubungan". Perbaikan:
- `backend/app/llm/bukti.py`: kalau tidak ada satu pun node yang berhubungan, semua node yang cocok (maks. 40) ditampilkan apa adanya,
  seperti hasil `MATCH (n:Pengguna) RETURN n` di Neo4j Browser. Nama kembar tetap dibuang kalau ada node lain yang berhubungan.
- `frontend/.../GrafView.vue`: graf tanpa relasi disusun rapat dalam kisi (label tidak bertabrakan).
- `frontend/.../TanyaRoyalti.vue`: penanda "Lihat graf bukti · N node" di atas jawaban, melompat ke graf di bawah.
- Tes baru `test_daftar_entitas_tanpa_relasi_tetap_tampil`; 81 tes lulus. Uji nyata: "Tempat usaha mana yang paling sering
  memutar lagu pada Oktober 2026?" → 5 node tempat usaha ($0,002).

## 2026-12-15 · Preview pertanyaan, reset dari awal, dan reset pertanyaan (halaman Tanya Royalti)

Permintaan pengguna: ada preview pertanyaan; kalau diklik bisa di-reset dari awal; plus reset pertanyaan. Kalimatnya bisa dibaca
lebih dari satu cara (bagian "4" kurang jelas), jadi versi ini mencakup beberapa pembacaan sekaligus. Mohon dikoreksi kalau meleset.

Tombol **Pertanyaan** di atas kotak tanya membuka panel *Preview pertanyaan*:
- **Sudah ditanyakan**: daftar pertanyaan sesi ini. Klik = lompat ke jawabannya. Tombol **Ulangi dari sini** membuang pertanyaan itu
  dan semua sesudahnya lalu mengisi kotak tanya dengan teksnya (tidak langsung dikirim, jadi tidak memakai kredit sebelum kirim).
- **Pertanyaan contoh**: Q1–Q3 dan 4 contoh lain (7 total) tetap tersedia setelah percakapan dimulai. Klik = tanya; kalau sudah
  ada percakapan, klik **dua kali** untuk **reset dari awal** lalu menanyakannya (dua kali karena memakai kredit LLM).
- **Reset pertanyaan** (header dan di sebelah tombol Pertanyaan): hapus semua dan kembali ke layar awal.

Diubah: `frontend/src/pages/TanyaRoyalti.vue`. Diuji di mode contoh (tanpa kredit LLM): 8 skenario lolos (dua pertanyaan, panel,
lompat, konfirmasi klik pertama, reset + tanya, ulangi dari sini, reset), konsol bersih.

## 2026-12-15 · Graf bukti: setiap jawaban LLM menampilkan node yang mendasarinya

Permintaan pengguna: saat pertanyaan dijawab, tampilkan node yang membuktikan hasil jawaban LLM.
Sebelumnya graf hanya muncul kalau query LLM kebetulan mengembalikan node; jawaban berbentuk teks/angka (mis. "siapa pencipta
Sephia") tidak punya graf.

**Tiga sumber graf (dari yang paling akurat), tercatat di respons `bukti.sumber`:**
1. `query`: query LLM mengembalikan node/relationship/path. Relasi di antara node itu dilengkapi dari Neo4j (kalau LLM hanya
   mengembalikan node, mis. Sephia sebelumnya "3 node · 0 relasi").
2. `royalti`: `estimasi_royalti` membangun graf perhitungannya: tempat usaha → 5 rekaman paling sering diputar → lagu →
   pencipta, pelaku, label → LMK (Kopi Kampus: 35 node, 49 relasi).
3. `otomatis`: hasil query hanya teks → node dicari dari ID parameter dan nama di hasil, lalu relasinya diambil. Node yang hanya
   cocok lewat nama dan tidak punya relasi ke node lain dibuang (nama kembar tidak jadi node sendirian). UI memberi catatan
   bahwa graf ini dicocokkan otomatis.

| File | Perubahan |
|---|---|
| `backend/app/llm/bukti.py` (baru) | Query graf bukti (satu pola MATCH → RETURN), `baris_estimasi`, `baris_dari_hasil`, `relasi_antar` |
| `backend/app/db.py` | `baca_mentah()`: query baca yang mengembalikan objek Node/Relationship asli |
| `backend/app/llm/alat.py` | Kolom node/relationship tidak diulang di tabel dan data LLM (hemat token), tetap dipakai untuk graf; `estimasi_royalti` mengirim graf |
| `backend/app/llm/agen.py` | Mengumpulkan bahan bukti, melengkapi relasi, fallback otomatis (gagal tidak merusak jawaban), respons `bukti` |
| `backend/app/llm/prompt.py` | Aturan 11: sertakan variabel node/path di RETURN supaya graf tepat |
| `frontend/.../TanyaRoyalti.vue` | Graf tampil langsung di bawah jawaban (bukan tab terpisah) dengan jumlah node/relasi dan keterangan sumber; node yang disebut di jawaban diberi sorotan |
| `frontend/.../GrafView.vue` | Sorotan `disebut`, entri legenda, jarak antar node lebih lebar untuk graf besar |
| `backend/tests/test_bukti.py` (baru) | 7 tes: ketiga sumber, nama kembar, kolom node tidak diulang, relasi dilengkapi |

**Diuji:** 80 tes lulus. Tiga pertanyaan nyata lewat UI: pencipta Sephia (3 node, 2 relasi), royalti Kafe Embun Kulim (35 node,
49 relasi), jalur label ke Iwan Fals (6 node, 5 relasi). Biaya LLM ±$0,003 per pertanyaan, tidak bertambah berarti.

## 2026-12-08 · Cypher disederhanakan mengikuti materi praktikum P1–P3

Permintaan pengguna: Cypher dibuat lebih mudah dimengerti dan disesuaikan dengan materi praktikum (P1 CREATE/MATCH,
P2 LOAD CSV + MERGE + constraint/index, P3 1-hop, 2-hop, branching, `*1..n`, `path`/`length(path)`, `shortestPath`).

**Prinsip:** satu query = satu pola `MATCH → (OPTIONAL MATCH) → WHERE → RETURN`, alias kolom bahasa Indonesia, dan setiap
query diberi komentar. Teknik di luar materi dihapus atau dikurangi: `CALL (x) {…}` subquery, `CASE … END`,
`FOREACH (_ IN CASE …)`, map projection, dan list comprehension. Lebih baik beberapa query kecil daripada satu query besar.

| File | Perubahan |
|---|---|
| `neo4j/cypher/02_node.cypher` | `CASE row.x WHEN '' THEN null …` dihapus. Sudah dicek: `LOAD CSV` membaca sel kosong sebagai `null` (100 dari 267 `gaya` kosong → semuanya `null`) |
| `neo4j/cypher/03_relasi.cypher` | Pola P2: `MATCH` asal, `MATCH` tujuan, `MERGE` relationship. Komentar per blok |
| `neo4j/cypher/04_gds.cypher` | Proyeksi 1 query panjang diganti: relationship bantu `KOLABORASI {bobot}` → `gds.graph.project('kolaborasi', 'Musisi', {KOLABORASI: …})` → algoritma → bantuan dihapus. Aturan "terlibat di lagu" memakai variable-length `[:MENCIPTAKAN\|MEMBAWAKAN\|MEREKAM*1..2]` |
| `neo4j/cypher/05_contoh_operasi.cypher` | Disusun ulang mengikuti urutan materi: validasi → 1-hop → 2-hop → branching → variable-length → path → shortest path → agregasi → multi-hop → tulis → GDS → acuan Q1–Q3 (Q2 dipecah menjadi 5 query kecil) |
| `backend/app/kueri.py` (baru) | Query kecil yang dipakai ulang: penyanyi, label, lisensi, dan putar sekumpulan rekaman (`WHERE r.rekaman_id IN $ids`) |
| `backend/app/routers/lagu.py` | Turunan: 1 query variable-length + query kecil (dulu 1 query dengan 4 subquery). Pemegang hak: 4 query multi-hop terpisah |
| `backend/app/royalti.py` | Pengambilan data: 9 query kecil (dulu 1 query dengan 8 subquery hasil template). Hak cipta/terkait tetap tepat 50:50 |
| `backend/app/routers/statistik.py` | Cover terbanyak & lisensi bermasalah tanpa subquery; "tidak punya lisensi aktif" ditulis `WHERE NOT (pola)` seperti P2 |
| `backend/app/routers/kelola.py` + `db.py` | Operasi tulis menjadi beberapa `MATCH … CREATE` pendek dalam **satu transaksi** (`tulis_bertahap`); `MERGE` pemutaran memakai `coalesce` |
| `backend/app/routers/jalur.py` | `MATCH path = shortestPath(…) RETURN path` + komentar |
| `backend/app/llm/alat.py`, `prompt.py` | Query pencarian entitas lebih pendek; contoh Cypher di prompt disederhanakan; aturan baru: "tulis Cypher sederhana, hindari subquery/CASE kalau tidak perlu" |
| `frontend/src/api/mock/index.js`, `pages/Analitik.vue` | Contoh Cypher yang tampil disamakan dengan versi baru |
| `backend/tests/test_api.py` | Tes tulis→baca→hapus kini membersihkan datanya di `finally` (sebelumnya data uji tertinggal saat tes gagal) |

**Bug yang ditemukan saat penyederhanaan GDS:** pola satu `MATCH` `(a)-[*1..2]->(l)<-[*1..2]-(b)` melewatkan pasangan
duet, karena di dalam satu `MATCH` Neo4j tidak boleh memakai relationship yang sama dua kali (`MEREKAM` rekaman duet).
Diperbaiki dengan dua `MATCH` terpisah. Hasilnya PageRank & Betweenness **identik** dengan versi lama, dan waktunya
1,8 detik (dulu 5,8 detik).

**Louvain dibuat stabil:** `concurrency: 1`, sehingga komunitas selalu sama setiap kali dihitung (dijalankan dua kali,
hasilnya identik). Komunitas sekarang 8 (pop 41, keroncong 35, rock 33, pop 24, pop 24, lagu nasional 22, rock 17,
folk 9). Sebelumnya 9, karena Louvain paralel bisa berbeda antar-run.

**Diuji:** 73 tes lulus. Angka acuan tetap: Q1 9 cover / 3 generasi / 19 putar; Q2 Rp275.000 / 41 rekaman / 489 putar
(total per LMK tepat Rp275.000); Q3 Ahmad Dhani via 5 hop; total relationship tetap 5.941 setelah GDS. Satu uji LLM nyata
("cover Sephia tanpa lisensi aktif") → LLM menulis `MATCH … WHERE NOT (pola) … OPTIONAL MATCH … RETURN` dan jawabannya
benar ($0,0027). Container backend & frontend di-build ulang; log backend bersih.

## 2026-12-05 · Cek log backend: peringatan "deprecated" dibersihkan

- **Temuan:** tidak ada error. Container tidak pernah crash (`RestartCount=0`), dan semua permintaan berstatus 200, termasuk
  `POST /api/tanya`. Yang tampak seperti error hanyalah notifikasi Neo4j 2026:
  `db.index.fulltext.queryNodes is deprecated. It is replaced by SEARCH`. Driver mencetaknya beserta seluruh query setiap
  kali alat `cari_entitas` dipakai.
- **Perbaikan:** `backend/app/db.py` sekarang membuat driver dengan
  `notifications_disabled_classifications=[DEPRECATION]`. Prosedur fulltext tetap dipakai karena masih berfungsi dan sesuai
  RANCANGAN §6. Notifikasi lain (performa, dll.) tetap muncul.
- **Catatan ke depan:** kalau Neo4j versi berikutnya menghapus prosedur ini, `cari_entitas` (`llm/alat.py`) dan daftar izin di
  `llm/validasi.py` perlu dipindah ke klausa `SEARCH`.
- Diuji: 73 tes lulus; image backend di-build ulang; `cari_entitas('kangen')` di dalam container → *Kangen (Ku Akan Datang)*;
  log backend tanpa peringatan maupun error.

## 2026-12-05 · Satu perintah untuk menjalankan semuanya + Docker penuh (Fase 7)

Permintaan pengguna: "fe, be, llm satukan di 1 sintaks". Ada dua cara:

| Perintah (dari folder root) | Untuk | Hasil |
|---|---|---|
| `npm run demo` (= `docker compose up -d --build`) | demo / pemakaian | Neo4j + backend (+ LLM) + frontend Nginx → **http://localhost:8080** |
| `npm run dev` | coding | Neo4j (Docker) + backend `--reload` + Vite dalam satu terminal → http://localhost:5173 |
| `npm run berhenti` / `npm run tes` | | matikan container / pytest backend |

**Baru:** `package.json` (root, tanpa dependensi), `jalankan.mjs` (cek Docker & `.env`, nyalakan Neo4j dan tunggu sehat,
buat `.venv`/`node_modules` kalau belum ada, jalankan backend+frontend dengan awalan `[be]`/`[fe]`, Ctrl+C mematikan keduanya),
`backend/Dockerfile` (python:3.12-slim), `backend/.dockerignore`, `frontend/Dockerfile` (node:22-alpine → nginx:alpine),
`frontend/.dockerignore`, `frontend/nginx.conf` (SPA fallback, `/api/` → backend).
**Diubah:** `docker-compose.yml` (+ layanan `backend` & `frontend`), `CLAUDE.md` (perintah baru).

**Penyimpangan kecil dari rancangan (beralasan):**
- Image build frontend memakai `node:22-alpine`, bukan `node:20-alpine`, karena Vite 8 butuh Node ≥ 20.19/22.12 dan Node 20 sudah EOL.
- `proxy_read_timeout` Nginx 180 detik (rancangan 120 detik), karena agen LLM bisa butuh beberapa langkah.

**Diuji:** `npm run dev` berhasil (Neo4j sehat → `[be]` + `[fe]` menyala, kedua port menjawab). `docker compose up -d --build`
berhasil: 3 container jalan, `http://localhost:8080` dan rute SPA → 200, `/api/kesehatan` via Nginx ok, satu pertanyaan LLM dari
dalam container dijawab ($0,0019), log biaya tersimpan di `backend/logs`. Uji dari kondisi bersih (`docker compose down -v`)
**belum** dilakukan karena menghapus data Neo4j, jadi perlu izin pengguna.

## 2026-12-05 · Mode gelap (permintaan pengguna)

- Tombol tema di sebelah logo: **Ikuti sistem → Terang → Gelap** (ikon monitor/matahari/bulan), disimpan di `localStorage`.
  Skrip kecil di `index.html` memasang tema sebelum halaman digambar, jadi tidak berkedip.
- Warna UI berganti lewat variabel CSS `:root[data-theme="dark"]` (`style.css`), jadi semua kelas Tailwind ikut berganti.
- Warna data memakai **langkah "dark" palet dataviz** (`lib/warna.js`), bukan sekadar dibalik. Graf Cytoscape membangun ulang
  gayanya saat tema berubah (`GrafView.vue`), dan grafik SVG memakai kelas `fill-*`/`stroke-*` yang mengikuti variabel tema.
- Warna yang sebelumnya ditulis langsung (`#f1c4c3`, `#d99a00`, `#fbfbf9`, warna sintaks Cypher, bayangan) diganti variabel.
- **Baru:** `frontend/src/lib/tema.js`. **Diubah:** `style.css`, `index.html`, `main.js`, `App.vue`, `lib/warna.js`,
  `LogoJejak.vue`, `GrafView.vue`, `DiagramKolom.vue`, `DiagramBatang.vue`, `BlokCypher.vue`, `Lencana.vue`, `KeadaanMuat.vue`,
  `PencarianEntitas.vue`, `Analitik.vue`, `KelolaData.vue`, `TanyaRoyalti.vue`.
- Diuji: build lulus, screenshot mode gelap (Jelajah Lagu, Statistik, Jalur), lalu ganti tema lewat tombol. Konsol bersih.

## 2026-12-05 · Fase 5: agen LLM lewat OpenRouter

- **Dicek dulu:** daftar model OpenRouter. `anthropic/claude-haiku-5.5` dan `openai/gpt-6-luna` ada ($0,10/$0,50 per 1 juta
  token, mendukung `tools` & `reasoning`). Dokumentasi terbaru: biaya otomatis ada di `usage.cost`; `tools` wajib dikirim di
  setiap panggilan; `reasoning_details` dikembalikan utuh ke riwayat; error bisa datang dalam respons 200.
- **Baru:** `backend/app/llm/klien.py` (OpenAI SDK → OpenRouter, `reasoning.effort`, `provider.require_parameters`, tanpa
  `temperature`, log biaya ke `backend/logs/llm_usage.jsonl`, pesan error 401/402/403/429/503/timeout bahasa Indonesia),
  `validasi.py` (cek statis + `EXPLAIN` harus `r` + transaksi READ, timeout 10 detik, maks 200 baris), `alat.py`
  (`cari_entitas` fulltext+fuzzy, `jalankan_cypher`, `estimasi_royalti`), `prompt.py` (skema, aturan royalti, aturan Cypher,
  **10 contoh yang bukan Q1–Q3**), `agen.py` (loop maksimal 6 langkah), `routers/tanya.py` (daftar izin model).
- **Format jawaban** (permintaan pengguna): *Maksud pertanyaan → Langkah penelusuran → Hasil → Catatan*.
- **Riwayat percakapan** (tambahan, permintaan pengguna): `POST /api/tanya` menerima `riwayat` (maks. 3), sehingga pertanyaan
  lanjutan seperti "jelaskan semua maksud pertanyaan, langkah hingga hasil akhirnya" dijawab dari riwayat tanpa memanggil
  alat lagi. Frontend mengirimnya otomatis.
- **Uji nyata** (bukan Q1–Q3): Sephia → Eross Candra, LMK Nada Pertiwi ✅; cover terbanyak → Bengawan Solo 9 cover,
  3 generasi ✅; royalti Kafe Embun Kulim Okt → Rp365.000 ✅. Q1 lewat UI → 9 cover, 3 generasi, 1 tanpa lisensi, 19 putar ✅.
  Biaya ±$0,002–0,004 per pertanyaan. **Total biaya LLM sesi ini ±$0,021.**
- Diperbaiki setelah uji: riwayat yang memuat query fulltext membingungkan model, sehingga kini hanya ringkasan langkah dan
  Cypher utama yang dikirim. Pembulatan rupiah memakai metode sisa terbesar karena total per LMK sempat selisih Rp1.

## 2026-12-05 · Fase 4: backend FastAPI

- **Baru:** `backend/requirements.txt` (fastapi 0.165.1, uvicorn 0.55, neo4j 6.4.1, openai 3.65, pydantic-settings 2.16,
  httpx 0.29, pytest 9.2, PyYAML 6.0.4), `backend/.venv` (Python 3.14 lokal), `app/config.py`, `app/db.py`, `app/graf.py`,
  `app/royalti.py`, `app/main.py`, `app/routers/{umum,lagu,pengguna,jalur,statistik,analitik,kelola}.py`, `pytest.ini`,
  `tests/{conftest,test_royalti,test_api,test_validasi,test_agen,test_prompt,test_contoh_operasi}.py`.
- `royalti.py` mengikuti RANCANGAN §7. Perhitungan murni dipisah dari pengambilan data. **LMK penyalur dipilih sesuai peran**
  karena 24 pihak tercatat di dua LMK (pencipta sekaligus penyanyi). Q2: dana Rp275.000, 41 rekaman, 489 putar ✅.
- Etika: catatan pada baris pencipta ditulis "**dari** cover tanpa lisensi aktif", supaya tidak terbaca sebagai tuduhan
  kepada pencipta asli.
- **73 tes lulus** (tanpa memanggil LLM).
- Mock frontend ikut diperbaiki: LMK juga dipilih sesuai peran (sebelumnya Gesang tampil lewat LMK pelaku).

## 2026-12-05 · Fase 3: GDS + contoh operasi

- **Baru:** `neo4j/cypher/04_gds.cypher`: proyeksi Cypher `kolaborasi` (lagu bersama / satu band, `bobot`), PageRank & Louvain
  berbobot, Betweenness, komunitas dinomori ulang 1…k, `komunitas_genre`, musisi tanpa kolaborasi = 0 / komunitas −1.
- **Baru:** `neo4j/cypher/05_contoh_operasi.cypher`: baca/tulis, agregasi, multi-hop, variable-length, shortest path, hasil GDS,
  dan **Cypher acuan Q1–Q3**. Semuanya dites berjalan.
- Hasil: 9 komunitas (pop, keroncong, rock, lagu nasional, folk, indie folk, …); PageRank teratas Dewa 19; Betweenness
  teratas Fikri Harahap. Acuan Q3: Ahmad Dhani (PageRank tertinggi di antara pencipta bersengketa), jalur 5 hop dari
  Rekam Teduh Records.

## 2026-12-05 · Fase 2: skema & pemuatan data

- **Baru:** `neo4j/cypher/01_skema.cypher` (10 constraint, 8 index termasuk `MEMUTAR.bulan`, fulltext `cari_nama` &
  `cari_sengketa`), `02_node.cypher`, `03_relasi.cypher` (MEMUTAR memakai MERGE berkunci `bulan` + `sumber`, jadi aman diulang),
  `backend/app/seed.py` (`--reset`, `--tanpa-gds`, `--hanya-gds`; membandingkan jumlah dengan CSV lewat `LOAD CSV`).
- Hasil: semua 10 label node dan 17 relasi **cocok persis** dengan CSV (876 node, 5.941 relasi, 3.884 di antaranya `MEMUTAR`).
  Ketiga cek acak lulus.

## 2026-12-05 · UI web (Fase 6 dikerjakan lebih awal, atas permintaan pengguna)

**Keputusan:** frontend dibangun sebelum backend (Fase 2–5). Supaya bisa dicoba sekarang, ada **mode contoh**
(`npm run dev:mock`) yang membaca CSV `data/final` langsung di browser. Bentuk data antar frontend↔backend
ditetapkan di `docs/KONTRAK_API.md`, dan backend nanti wajib mengikutinya.

**Arah desain** (hasil riset referensi: tren dashboard 2026, daftar "AI slop", sistem desain Linear, pola Neo4j Bloom):
UI hampir monokrom (tinta, kertas, garis 1px) dengan warna hanya untuk data. Font **Plus Jakarta Sans** (karya Tokotype,
Indonesia) + **JetBrains Mono**. Tidak ada gradien dekoratif, efek kaca, atau ikon emoji. Palet graf dan grafik memakai
palet kategorikal yang sudah tervalidasi untuk buta warna, dengan bentuk node sebagai penanda kedua. Status selalu
ditampilkan sebagai ikon + teks.

**File baru**
| File | Isi |
|---|---|
| `docs/KONTRAK_API.md` | Kontrak semua endpoint `/api/*` (bentuk permintaan & respons) |
| `docs/CATATAN_PERUBAHAN.md` | Catatan ini |
| `frontend/package.json` | Vue 3.5, Vue Router 5, Vite 8, Tailwind 4.3, Cytoscape 3.35 + dagre, marked, DOMPurify, lucide, font |
| `frontend/vite.config.js` | Proxy `/api` → `localhost:8000`; izin baca `../data/final` untuk mode contoh |
| `frontend/.env.mock` | `VITE_MOCK=true` untuk `npm run dev:mock` |
| `frontend/index.html`, `public/favicon.svg` | Halaman dasar + logo "jejak" |
| `frontend/src/main.js`, `App.vue`, `router.js`, `style.css` | Kerangka: sidebar 5 menu, status sistem, banner mode contoh, footer simulasi |
| `frontend/src/api/klien.js` | Klien API tunggal + pesan galat bahasa Indonesia; mengalihkan ke mock di mode contoh |
| `frontend/src/api/mock/{csv,db,index}.js` | "Backend tiruan": urai CSV, pohon turunan, status lisensi, pemegang hak, jalur terpendek (BFS), PageRank/komunitas/betweenness tiruan, statistik, operasi tulis di memori |
| `frontend/src/lib/{format,warna,muat,pertanyaan}.js` | Format angka/tanggal/status, palet, util memuat, teks Q1–Q3 |
| `frontend/src/components/*.vue` | `GrafView`, `TabelHasil`, `BlokCypher`, `PencarianEntitas`, `DiagramBatang`, `DiagramKolom`, `StripStat`, `JejakLangkah`, `Lencana`, `KeadaanMuat`, `KepalaHalaman`, `LogoJejak` |
| `frontend/src/pages/*.vue` | `TanyaRoyalti`, `JelajahLagu`, `JalurKolaborasi`, `Analitik`, `KelolaData` |

**File diubah**
- `CLAUDE.md`: tambah perintah `npm run dev:mock`.

**Diuji**
- `npm run build` dan `npm run build:mock` lulus. Build produksi tidak membawa CSV maupun kode mock.
- Kelima halaman dibuka di Edge headless, dan konsol bersih tanpa error.
- Q1 di mode contoh menghasilkan angka yang sama dengan RANCANGAN §13: 9 cover, 3 generasi, 1 cover tanpa lisensi
  aktif, diputar 19 kali pada November 2026.
- Alur tulis: tambah cover → catat pemutaran → ubah status lisensi → hapus, semuanya berhasil.

**Bug yang ditemukan & diperbaiki saat uji:** graf Cytoscape tidak tampil karena Cytoscape memaksa `position: relative`
pada wadahnya sehingga `absolute inset-0` membuat tingginya 0. Wadah kini memakai `w-full h-full`. Pohon turunan
dengan banyak saudara saling tindih, jadi label di mode pohon dipindah ke kanan node.

**Catatan untuk fase berikutnya**
- Di mode contoh, PageRank dan betweenness dihitung dengan rumus yang sama seperti GDS, tetapi **komunitas memakai
  propagasi label**, bukan Louvain. Hasil asli datang dari Neo4j GDS di Fase 3.
- Endpoint `GET /api/pengguna/{id}/royalti` belum ada di mode contoh (dikerjakan di Fase 4 bersama `royalti.py`).

## 2026-12-05 · Fase 1: Neo4j + GDS + APOC di Docker
- **Baru:** `docker-compose.yml` berisi layanan `neo4j:2026.10.2`, plugin GDS + APOC, heap 1 GB, page cache 512 MB, volume
  `neo4j_data`, `./data/final` → `/import` (read-only), dan healthcheck `cypher-shell` (password diambil dari `NEO4J_AUTH` di dalam container).
- **Hasil:** container healthy; `gds.version()` = `apoc.version()` = `2026.10.2`; `LOAD CSV` dari `/import` berhasil.
- `git init` dijalankan (belum ada commit).

## 2026-12-05 · Fase 0: Persiapan
- **Dicek:** Docker 29.7.2 + Compose v5.5.1, Python 3.14.2, Node 22.15, npm 10.9, Git 2.49; port 7474/7687/8000/8080/5173 kosong.
  `scripts/validasi_data.py` menghasilkan "Semua pemeriksaan LULUS".
- **Baru:** `.env.example`.
- **Diubah:** `.gitignore` (+ `.pytest_cache/`, `backend/logs/`, `eval/hasil/*.jsonl`).
- **Catatan:** Python lokal 3.14 (rancangan: 3.12). Container backend nanti tetap memakai `python:3.12-slim`.
