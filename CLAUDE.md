# JejakRoyalti — panduan kerja untuk Claude Code

Tugas kuliah kelompok: aplikasi basis data graf **Neo4j + LLM** untuk penelusuran hak royalti lagu, cover, dan sampling
(studi kasus Pekanbaru). Spesifikasi lengkap ada di `docs/RANCANGAN.md`, urutan kerja di `docs/PROMPT_CLAUDE_CODE.md`,
dan kamus data di `data/README.md`. **Baca ketiganya sebelum mengubah apa pun.**

## Cara berkomunikasi
- Selalu pakai **bahasa Indonesia** yang ramah pemula. Pengguna adalah mahasiswa yang sedang belajar stack ini.
- Sebelum membangun sesuatu, jelaskan singkat apa yang akan dibuat dan kenapa (boleh tabel atau diagram kecil).
- Di akhir tiap fase: ringkas hasil, tunjukkan cara mengecek sendiri, lalu tunggu konfirmasi, kecuali pengguna bilang "lanjut terus".

## Stack yang sudah disepakati (jangan diganti tanpa persetujuan)
- Neo4j `2026.10.2` + GDS + APOC lewat Docker Compose. Data dimuat dengan `LOAD CSV` dari `data/final` (di-mount ke `/import`).
- Backend: Python 3.12 + FastAPI + driver `neo4j`. Frontend: Vue 3 + Vite + Tailwind + Vue Router + Cytoscape.js, disajikan Nginx.
- LLM: **OpenRouter** lewat SDK `openai` (`base_url=https://openrouter.ai/api/v1`). Model utama `anthropic/claude-haiku-5.5`.
  Kredit hanya **$4**, jadi hemat: jangan menjalankan panggilan LLM berulang tanpa perlu, dan catat biaya setiap panggilan.

## Aturan data
- `data/final/*.csv` adalah hasil pipeline. **Jangan edit manual.** Perubahan lewat `scripts/` lalu jalankan:
  `python scripts/generate_synthetic.py` → `python scripts/validasi_data.py` (harus "Semua pemeriksaan LULUS").
- Jangan menjalankan `scripts/fetch_musicbrainz.py` atau `fetch_laguqa.py` kecuali diminta (cache sudah ada, MusicBrainz membatasi 1 request/detik).
- Etika: status tidak berlisensi dan sengketa hanya untuk entitas fiktif (`sumber = 'sintetis'`). Jangan membuat data
  yang menuduh artis, pencipta, atau tempat usaha nyata. Semua nilai rupiah adalah simulasi.
- Sitasi LaguQA (CC BY-NC 4.0) wajib tetap ada di README dan laporan.

## Aturan keamanan
- API key dan password hanya di `.env` (sudah di `.gitignore`). Jangan menampilkan, menyalin, atau meng-commit isinya.
  Jangan minta pengguna menempelkan API key di chat. Minta mereka mengisi `.env` sendiri.
- Cypher dari LLM **hanya boleh membaca**: validasi `EXPLAIN` + sesi READ + timeout. Operasi tulis hanya lewat endpoint form.
- Jangan commit atau push tanpa persetujuan pengguna. Tawarkan commit di akhir fase.

## Perintah penting
```bash
npm run dev                                     # SATU perintah untuk coding: Neo4j + backend + frontend → http://localhost:5173
npm run demo                                    # SATU perintah untuk demo (Docker penuh) → http://localhost:8080
npm run berhenti                                # matikan container
npm run tes                                     # pytest backend
docker compose up -d neo4j                      # database saja (saat coding)
docker compose up -d --build                    # semua layanan (demo) → http://localhost:8080
docker compose logs -f neo4j                    # cek plugin GDS/APOC terpasang
cd backend && uvicorn app.main:app --reload     # backend lokal → http://localhost:8000/docs
cd backend && python -m app.seed --reset        # kosongkan lalu muat ulang data + GDS
cd backend && pytest                            # tes backend
cd frontend && npm run dev                      # frontend lokal → http://localhost:5173
cd frontend && npm run dev:mock                 # frontend TANPA backend (data dari CSV, LLM & GDS contoh)
python eval/jalankan_eval.py                    # evaluasi 3 pertanyaan uji
```

## Catatan lingkungan
- Windows 11 + Docker Desktop. Matikan instance **Neo4j Desktop** dulu karena port 7474/7687 bentrok.
- Di dalam Docker, backend memakai `bolt://neo4j:7687`. Dari laptop memakai `bolt://localhost:7687`.
