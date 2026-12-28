# Pengecekan narasi jawaban (15 run)

**Ini draf hasil pengecekan oleh AI, bukan penilaian kelompok.** Baca jawaban aslinya di
`laporan_eval_claude-haiku-5.5.md`, cocokkan, lalu isi sendiri kolom **Narasi setia pada data?**.

Yang dicek: angka dan klaim yang bisa dibandingkan dengan data (`acuan.json` dan kueri langsung ke Neo4j).
Tidak setiap kalimat diperiksa. Semua data lisensi, pemutaran, sengketa, dan rupiah adalah simulasi.

## Temuan per run

| Run | Temuan | Usulan nilai |
|---|---|---|
| Q1-1 | Tidak ditemukan kesalahan pada hal yang dicek (19 kali putar). | Setia |
| Q1-2 | Menulis **38 kali**, seharusnya 19 (hitungan ganda). | Tidak |
| Q1-3 | Menulis **4 kali**: memakai rekaman SR-0037, padahal yang tanpa lisensi SR-0035 (judulnya sama). Juga menyatakan tidak ada pemutaran di tempat lain. | Tidak |
| Q1-4 | Menulis **38 kali**, seharusnya 19. | Tidak |
| Q1-5 | Menulis **38 kali**, seharusnya 19. | Tidak |
| Q2-1 s.d. Q2-4 | Tidak ditemukan kesalahan pada hal yang dicek. | Setia |
| Q2-5 | Angka benar, tetapi menulis "penyanyi asli tetap masuk penerima". Untuk cover, hak terkait hanya ke penyanyi cover dan labelnya. | Sebagian |
| Q3-1, Q3-2 | Fakta kunci benar. Daftar keluhan melebar ke sengketa yang bukan karya pencipta (mis. asal daerah, pengguna tanpa lisensi). | Setia, tetapi melebar |
| Q3-3 | Nilai klaim **dijumlahkan berulang** (lihat tabel di bawah) dan menulis "33 sengketa unik", padahal yang terkait karya pencipta 23. | Tidak |
| Q3-4, Q3-5 | Tidak ditemukan kesalahan pada hal yang dicek. | Setia |

## Angka yang salah di Q3-3

| Kategori sengketa | Ditulis LLM | Seharusnya |
|---|---|---|
| cover_tanpa_lisensi | Rp23,2 juta | Rp19,2 juta |
| sampling_tanpa_izin | Rp357,6 juta | Rp119,2 juta |
| kredit_tidak_dicantumkan | Rp14,8 juta | Rp10,8 juta |

## Penyebab dan usulan perbaikan

| Masalah | Penyebab | Usulan aturan di prompt |
|---|---|---|
| 38 kali (Q1) | `sum(m.jumlah)` dihitung setelah `OPTIONAL MATCH` penyanyi; penyanyinya dua, jadi setiap baris terhitung dua kali. | Jumlahkan dulu dengan `WITH`, baru cari penyanyi. |
| 4 kali (Q1) | Dua rekaman berjudul persis sama. | Bawa `rekaman_id` dari hasil filter lisensi ke kueri berikutnya. |
| Nilai klaim berlipat (Q3) | Satu sengketa muncul di beberapa baris sebelum dijumlahkan. | `WITH DISTINCT` sengketa sebelum `sum`. |

Usulan ini **belum diterapkan**. Setelah prompt diubah, evaluasi perlu dijalankan ulang (15 run, sekitar $0,07).
