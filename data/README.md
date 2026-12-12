# Data JejakRoyalti

Data graf untuk studi kasus **penelusuran hak royalti lagu, cover, dan sampling**.
Data ini adalah gabungan **data asli** (MusicBrainz) dan **data simulasi (sintetis)**.

## Alur pembuatan data

```
scripts/daftar_lagu.csv   ──► scripts/fetch_musicbrainz.py ──► data/asli/*.csv
scripts/daftar_laguqa.csv ──► scripts/fetch_laguqa.py      ──► data/asli/laguqa_lagu.csv
                                                                  │
                             scripts/generate_synthetic.py ◄──────┘
                                         │
                                         ▼
                                  data/final/*.csv  ──► (dimuat ke Neo4j)
                                         │
                             scripts/validasi_data.py  (cek integritas)
```

| Folder | Isi |
|---|---|
| `data/raw/musicbrainz/` | Cache respons API (tidak di-commit; dibuat ulang otomatis) |
| `data/asli/` | Data asli dari MusicBrainz + `laporan_pengambilan.csv` (status tiap lagu) |
| `data/final/` | **Data siap pakai** = asli + sintetis. File inilah yang dimuat ke Neo4j |

Menjalankan ulang dari awal:

```bash
python scripts/fetch_musicbrainz.py     # ±10 menit pertama kali (batas 1 request/detik), selanjutnya instan dari cache
python scripts/fetch_laguqa.py          # unduh LaguQA dari Kaggle (tanpa login) lalu ambil 22 lagu terpilih
python scripts/generate_synthetic.py    # hasil selalu sama (seed acak tetap)
python scripts/validasi_data.py
```

## Sumber dan lisensi

| Data | Sumber | Keterangan |
|---|---|---|
| Lagu, pencipta, penerbit, rekaman asli, cover asli, penyanyi, label, anggota band | [MusicBrainz](https://musicbrainz.org) | Data inti MusicBrainz berlisensi **CC0** (domain publik). Kelengkapan untuk lagu Indonesia bervariasi |
| 22 lagu daerah & nasional: judul, pencipta tercetak, daerah asal, golongan hak | [LaguQA](https://www.kaggle.com/datasets/ireddragonicy/laguqa) (Kaggle) | **CC BY-NC 4.0** — wajib menyebut sumber: Hendianto, M. F. (2026), *LaguQA*, diturunkan dari buku *Koleksi Lengkap Lagu-Lagu Daerah & Wajib Nasional* (Tim Pustaka Baru, 2025). Lirik & notasi tidak diambil |
| Genre lagu | Ditetapkan manual oleh kelompok (`daftar_lagu.csv`) | Untuk pengelompokan, bukan data resmi |
| Penyanyi/grup cover fiktif, label fiktif, cover fiktif, lagu sampling fiktif | Sintetis | Nama dibuat acak |
| LMK, keanggotaan LMK | Sintetis | Nama LMK fiktif, "LMKN (simulasi)" |
| Kafe/restoran/hotel/karaoke/pusat belanja di Pekanbaru | Sintetis | Nama dan lokasi fiktif |
| Lisensi, log pemutaran (Sep–Nov 2026), sengketa | Sintetis | Tarif & nilai rupiah = **angka simulasi**, bukan tarif resmi |

Kolom `sumber` pada setiap file node menandai asal data: `musicbrainz`, `manual`, atau `sintetis`.

## Aturan etika data

- Status lisensi **tidak aktif / tanpa lisensi** dan **sengketa** hanya dikenakan pada rekaman dan tempat usaha **fiktif**.
- Semua cover asli (dari MusicBrainz) diasumsikan **berlisensi aktif**.
- Pelapor sengketa adalah **LMK fiktif**, bukan orang sungguhan. Teks sengketa tidak menyebut nama pencipta asli.
- Data ini adalah simulasi untuk keperluan tugas kuliah, **bukan** data royalti atau sengketa yang sebenarnya.

## Ringkasan isi `data/final`

| Node | Jumlah | Asal |
|---|---|---|
| Lagu | 94 | 36 MusicBrainz, 24 pencipta diisi manual, 22 LaguQA, 12 lagu sampling fiktif |
| Musisi | 209 | 122 MusicBrainz, 6 pencipta dari LaguQA, 81 fiktif |
| Rekaman | 267 | 60 asli + 28 cover asli (MusicBrainz), 167 cover fiktif + 12 sampling fiktif |
| Label | 39 | 32 MusicBrainz, 7 fiktif |
| Penerbit | 3 | MusicBrainz |
| LMK | 5 | fiktif |
| Daerah | 10 | LaguQA (daerah asal lagu daerah) |
| Pengguna | 40 | fiktif (16 kafe, 10 restoran, 6 hotel, 5 karaoke, 3 pusat belanja) |
| Lisensi | 176 | fiktif (37 pengumuman, 130 cover, 9 sampling) |
| Sengketa | 33 | fiktif (6 kategori, teks bahasa Indonesia) |

Lagu per kategori: 72 populer, 7 nasional (berpencipta), 2 daerah berpencipta, 13 daerah **ekspresi budaya tradisional**
(hak cipta dipegang negara menurut UU 28/2014 Pasal 38, sehingga tidak punya node pencipta dan cover-nya tidak butuh
lisensi pencipta; hak terkait penyanyi & label tetap berlaku).

Relasi terbanyak: `MEMUTAR` 3.884 baris (40.792 kali putar, September–November 2026). Rantai cover terpanjang 3 lompatan.

## Yang perlu diverifikasi kelompok

`scripts/pencipta_manual.csv` berisi **24 lagu** yang rekamannya ada di MusicBrainz tetapi data penciptanya kosong
(terutama dangdut, campursari, dan beberapa lagu pop). Pencipta di file itu diisi dari pengetahuan umum dan
**belum diverifikasi**. Cek ke sampul album, kredit di layanan streaming, atau situs resmi, lalu jalankan ulang
`fetch_musicbrainz.py` dan `generate_synthetic.py` jika ada yang diubah.

## Keterbatasan data

- Cakupan MusicBrainz untuk lagu Indonesia tidak merata: lengkap untuk band pop/rock arus utama, tetapi data
  pencipta dangdut, campursari, dan pop Melayu hampir kosong. Lagu yang sama sekali tidak tercatat dibuang dari daftar.
- Genre **Melayu** terwakili 1 lagu populer asli ("Cindai") dan 4 lagu daerah bernuansa Melayu dari LaguQA
  (termasuk "Soleram" dari Riau); sisanya berasal dari data fiktif.
- Lagu daerah & nasional (LaguQA) tidak punya "rekaman asli"; semua rekamannya adalah versi/cover fiktif.
  Tahun wafat pencipta tidak tersedia, sehingga status "masih dilindungi / sudah domain publik" belum dimodelkan.
- Beberapa rekaman tidak punya tahun rilis (misalnya rekaman asli "Yogyakarta" oleh KLa Project).
- Tanggal "rilis" di MusicBrainz bisa berasal dari kompilasi, sehingga ada cover yang tampak lebih tua dari
  rekaman asli (misalnya "Bengawan Solo"). Lihat kolom `catatan` di `data/asli/laporan_pengambilan.csv`.
- Kebenaran kredit pencipta bergantung pada kontribusi komunitas MusicBrainz.

## Kamus data (`data/final`)

### Node

| File | Label Neo4j | Kolom |
|---|---|---|
| `lagu.csv` | `Lagu` | lagu_id, judul, genre, bahasa, tahun, kategori (populer/nasional/daerah), status_hak (berpencipta/ekspresi_budaya_tradisional), sumber |
| `daerah.csv` | `Daerah` | daerah_id, nama |
| `musisi.csv` | `Musisi` | musisi_id, nama, tipe (Person/Group), negara, sumber |
| `rekaman.csv` | `Rekaman` | rekaman_id, judul, jenis (asli/cover/sampling), gaya, tahun, sumber |
| `label.csv` | `Label` | label_id, nama, sumber |
| `penerbit.csv` | `Penerbit` | penerbit_id, nama, sumber |
| `lmk.csv` | `LMK` | lmk_id, nama, jenis (nasional/hak_cipta/hak_terkait_pelaku/hak_terkait_produser) |
| `pengguna.csv` | `Pengguna` | pengguna_id, nama, jenis, kecamatan, kota, kapasitas, satuan_kapasitas, sumber |
| `lisensi.csv` | `Lisensi` | lisensi_id, no_lisensi, jenis (pengumuman/cover/sampling), berlaku_dari, berlaku_hingga, status, nilai_rp, sumber |
| `sengketa.csv` | `Sengketa` | sengketa_id, tanggal, kategori, status, nilai_klaim_rp, deskripsi (teks), sumber |

### Relasi

| File | Relasi Neo4j | Properti |
|---|---|---|
| `rel_menciptakan.csv` | `(Musisi)-[:MENCIPTAKAN]->(Lagu)` | peran (musik/lirik/musik & lirik), porsi |
| `rel_membawakan.csv` | `(Musisi)-[:MEMBAWAKAN]->(Rekaman)` | |
| `rel_merekam.csv` | `(Rekaman)-[:MEREKAM]->(Lagu)` | |
| `rel_merilis.csv` | `(Label)-[:MERILIS]->(Rekaman)` | |
| `rel_menerbitkan.csv` | `(Penerbit)-[:MENERBITKAN]->(Lagu)` | |
| `rel_cover_dari.csv` | `(Rekaman)-[:COVER_DARI]->(Rekaman)` | |
| `rel_sampling_dari.csv` | `(Rekaman)-[:SAMPLING_DARI]->(Rekaman)` | detik |
| `rel_anggota_band.csv` | `(Musisi)-[:ANGGOTA_DARI]->(Musisi)` | |
| `rel_anggota_lmk.csv` | `(Musisi\|Label\|Penerbit)-[:ANGGOTA]->(LMK)` | |
| `rel_memegang.csv` | `(Pengguna\|Label\|Musisi)-[:MEMEGANG]->(Lisensi)` | |
| `rel_mengizinkan.csv` | `(Lisensi)-[:MENGIZINKAN]->(Rekaman)` | |
| `rel_atas.csv` | `(Lisensi)-[:ATAS]->(Lagu)` | |
| `rel_diterbitkan_oleh.csv` | `(Lisensi)-[:DITERBITKAN_OLEH]->(LMK)` | |
| `rel_memutar.csv` | `(Pengguna)-[:MEMUTAR]->(Rekaman)` | bulan, jumlah |
| `rel_melaporkan.csv` | `(LMK)-[:MELAPORKAN]->(Sengketa)` | |
| `rel_terkait.csv` | `(Sengketa)-[:TERKAIT]->(Rekaman\|Pengguna)` | |
| `rel_berasal_dari.csv` | `(Lagu)-[:BERASAL_DARI]->(Daerah)` | |

Kategori sengketa: `cover_tanpa_lisensi`, `pengguna_tanpa_lisensi`, `sampling_tanpa_izin`,
`kredit_tidak_dicantumkan`, `lirik_diubah`, `asal_daerah_tidak_dicantumkan`.
