# Naskah presentasi JejakRoyalti

Versi lengkap untuk dibaca saat latihan, satu bagian per slide. Di Canva sudah ada catatan pembicara yang pendek untuk dipakai saat tampil.
Teks dalam tanda (kurung miring) adalah petunjuk, tidak usah dibaca.

Saran pembagian bila tiga pembicara: slide 1–5, slide 6–11, slide 12–17 dan demo.

---

## Slide 1 · Judul
Selamat pagi, Bapak/Ibu dosen dan teman-teman. Kami dari kelompok *(sebut nama anggota)*.
Proyek kami bernama JejakRoyalti, aplikasi untuk menelusuri siapa yang berhak atas royalti sebuah lagu.
Datanya disimpan di basis data graf Neo4j, dan kita bisa bertanya dengan bahasa Indonesia biasa karena dihubungkan dengan LLM.

## Slide 2 · Masalah
Sepanjang 2025 ramai polemik royalti musik: ada penyanyi yang digugat, ada kafe yang takut memutar musik, dan pembagian royalti dianggap tidak transparan.
Menurut kami akar masalahnya sama, yaitu sulit menelusuri siapa berhak atas apa. Satu lagu bisa punya banyak versi, banyak pemegang hak, dan banyak turunan.
Ada empat pengguna yang kami bayangkan. Analis LMK ingin tahu siapa berhak atas pemutaran di sebuah kafe. Label atau penerbit mencari cover yang belum berlisensi.
Pemilik kafe mengecek apakah lisensinya aktif. Pencipta ingin tahu lagunya dicover siapa saja.
Studi kasus kami tempat usaha di Pekanbaru, dengan data simulasi.

## Slide 3 · Kenapa graf
Kenapa memakai graf, bukan tabel biasa? Pertama, lagu cover bisa di-cover lagi, dan kita tidak tahu sedalam apa rantainya.
Di SQL kita butuh recursive CTE, sedangkan di Neo4j cukup satu pola, yaitu COVER_DARI bintang satu sampai lima.
Kedua, untuk tahu siapa yang berhak, kita harus melompat dari pemutaran ke rekaman, ke lagu, ke pencipta, sampai ke LMK. Di SQL itu lima sampai tujuh JOIN, di graf cukup satu MATCH.
Selain itu, satu orang bisa punya banyak peran, pertanyaan seperti siapa yang paling berpengaruh bisa dijawab dengan algoritma GDS, dan menambah jenis data baru tidak perlu mengubah struktur tabel.

## Slide 4 · Model graf
Ini model grafnya: 10 jenis node, 17 jenis relasi, dengan 876 node dan 5.941 relasi.
Alur utamanya begini. Pengguna, yaitu tempat usaha, MEMUTAR sebuah Rekaman. Rekaman itu MEREKAM sebuah Lagu. Musisi MENCIPTAKAN lagu tersebut, dan musisi bisa menjadi ANGGOTA sebuah LMK, lembaga yang menyalurkan royalti.
Rekaman juga bisa menjadi COVER_DARI atau SAMPLING_DARI rekaman lain.
Selain itu ada node Lisensi, Sengketa, Label, Penerbit, dan Daerah asal untuk lagu daerah.

## Slide 5 · Arsitektur
Aplikasinya terdiri dari tiga bagian. Browser membuka tampilan Vue yang disajikan Nginx. Permintaan data diteruskan ke backend FastAPI, lalu backend berbicara dengan Neo4j lewat protokol Bolt.
Untuk tanya jawab, backend memanggil model Claude Haiku 5.5 lewat OpenRouter.
Yang penting, LLM hanya boleh membaca. Setiap query Cypher buatannya diperiksa dulu, lalu dijalankan dalam sesi baca dengan batas waktu 10 detik dan maksimal 200 baris.
Menulis data hanya bisa lewat form.

## Slide 6 · Baca, tulis, dan agregasi
Ini operasi dasarnya. Untuk membaca, kami memakai MATCH, misalnya mencari pencipta sebuah lagu.
Untuk mencatat pemutaran kami memakai MERGE, supaya relasi untuk bulan yang sama tidak dobel. Jumlahnya ditambahkan ke angka yang sudah ada.
Status lisensi diubah dengan SET, sedangkan penghapusan hanya boleh untuk data yang dibuat dari form.
Untuk agregasi, contohnya menghitung lagu dengan cover terbanyak memakai count.
Di aplikasi, operasi tulis ini ada di halaman Kelola Data, dan query yang dijalankan ikut ditampilkan.

## Slide 7 · Variable-length dan multi-hop
Sekarang variable-length pattern. Tanda bintang satu sampai lima berarti ikuti panah COVER_DARI sampai lima tingkat, jadi cover dari cover ikut ditemukan.
Contoh multi-hop: dari sebuah tempat usaha kita melompat ke rekaman yang diputar, ke lagunya, ke penciptanya, lalu ke LMK.
Kami memakai OPTIONAL MATCH untuk LMK, supaya pencipta yang belum menjadi anggota tetap muncul.
Di halaman Jelajah Lagu hasilnya tampil sebagai pohon. Bengawan Solo punya 9 cover, paling dalam 3 generasi, dan 1 di antaranya tanpa lisensi aktif.

## Slide 8 · Shortest path
Berikutnya pencarian jalur terpendek. Misalnya label Rekam Teduh Records, yang merupakan label fiktif, ingin menghubungi Ahmad Dhani.
Neo4j mencari jalur terpendek, tetapi hanya lewat hubungan kerja: merilis, membawakan, merekam, mencipta, dan satu band.
LMK atau tempat usaha sengaja tidak dilewati, karena itu bukan hubungan kenal.
Hasilnya 5 lompatan. Ada beberapa jalur yang sama pendek, dan aplikasi menampilkan salah satunya.

## Slide 9 · PageRank dan Betweenness
Untuk GDS, kami membuat jaringan kolaborasi. Dua musisi terhubung kalau terlibat di lagu yang sama atau berada dalam satu band. Makin banyak lagu bersama, makin besar bobotnya.
PageRank mengukur seberapa berpengaruh seorang musisi: makin terhubung dengan musisi yang juga berpengaruh, makin tinggi nilainya. Teratas Dewa 19, lalu Wulan Pratama dan Noah.
Betweenness mengukur seberapa sering seseorang menjadi jembatan antar kelompok. Teratas Fikri Harahap.
Manfaatnya, PageRank membantu menentukan hak siapa yang diawasi lebih dulu, dan betweenness membantu mencari perantara negosiasi lisensi.
Selain Dewa 19 dan Noah, nama di daftar ini adalah musisi fiktif.

## Slide 10 · Louvain
Algoritma Louvain mengelompokkan musisi yang sering berkolaborasi. Hasilnya 8 komunitas, yang terbesar K1 bergenre pop dengan 41 musisi.
Nama genre tiap komunitas kami ambil dari genre yang paling banyak di dalamnya.
Ada 4 musisi tanpa kolaborasi yang tidak masuk komunitas mana pun.
Untuk bisnis, pengelompokan ini membantu pendekatan lisensi per skena musik.

## Slide 11 · Integrasi LLM
Begini cara kerja tanya jawabnya. Pengguna bertanya dalam bahasa Indonesia.
LLM memilih alat: cari_entitas untuk mencocokkan nama, jalankan_cypher untuk mengambil data, dan estimasi_royalti untuk hitungan rupiah.
Setiap query Cypher diperiksa dengan EXPLAIN dan hanya boleh membaca.
Jawabannya disusun dalam empat bagian: maksud, langkah, hasil, dan catatan.
Di dalam jawabannya ada graf bukti, yaitu node dan relasi dari hasil query, sehingga jawaban bisa kita periksa sendiri.

## Slide 12 · Pertanyaan uji 1
Sekarang pengujian. Pertanyaan pertama tentang cover Bengawan Solo, untuk menguji variable-length, filter lisensi, dan agregasi.
Kunci jawabannya kami buat dengan query Cypher acuan.
Jumlah cover, jumlah generasi, dan cover tanpa lisensi benar di 5 dari 5 percobaan. Tetapi jumlah pemutaran hanya benar 1 kali.
Tiga kali LLM menjawab 38, padahal seharusnya 19, karena pemutaran dijumlahkan setelah mencari penyanyi. Penyanyinya dua orang, jadi terhitung dua kali.
Satu kali menjawab 4, karena memilih rekaman lain yang judulnya sama persis.
Pelajarannya: query yang berjalan tanpa error belum tentu benar.

## Slide 13 · Pertanyaan uji 2
Pertanyaan kedua: siapa yang berhak atas royalti dari pemutaran di Kopi Kampus Tuah Madani pada November 2026.
Dananya dari lisensi Rp3,3 juta per tahun dibagi 12, yaitu Rp275.000. Separuh untuk hak cipta dan separuh untuk hak terkait, disalurkan lewat LMK. Semua aturan dan angka ini simulasi.
Semua fakta kunci benar di 5 percobaan.
Tetapi satu jawaban menambahkan kalimat keliru, bahwa penyanyi asli ikut menerima. Untuk cover, hak terkait hanya untuk penyanyi cover dan labelnya.

## Slide 14 · Pertanyaan uji 3
Pertanyaan ketiga menggabungkan GDS, shortest path, dan rangkuman keluhan.
Jawabannya Ahmad Dhani dengan PageRank 3,37, berada di komunitas rock. Keluhan pada karyanya adalah sampling tanpa izin dan kredit yang tidak dicantumkan. Jalurnya 5 lompatan lewat Andra Ramadhan.
Semua benar di 5 percobaan.
Tetapi satu jawaban menjumlahkan nilai klaim secara berulang: sampling tertulis Rp357,6 juta, padahal seharusnya Rp119,2 juta.
Perlu kami tegaskan, dilaporkan di sini artinya karyanya terkait sengketa. Pihak yang melanggar di data ini fiktif, jadi ini bukan tuduhan kepada pencipta.

## Slide 15 · Evaluasi
Ringkasnya, tiap pertanyaan dijalankan 5 kali. Pertanyaan pertama benar penuh hanya 1 dari 5, walaupun 16 dari 20 faktanya benar.
Pertanyaan kedua dan ketiga benar penuh 5 dari 5.
Waktu jawabnya sekitar 10 sampai 16 detik, dan biaya 15 percobaan hanya 0,068 dolar.
Walaupun angkanya benar, kalimat jawabannya tetap perlu dibaca manusia.

## Slide 16 · Keterbatasan
Keterbatasan aplikasi kami. LLM bisa salah menjumlahkan, bisa memilih data yang salah kalau judulnya kembar, bisa menambahkan kalimat keliru, dan jawabannya bisa berbeda setiap dicoba.
Dari sisi data, lisensi, pemutaran, sengketa, dan rupiah semuanya data sintetis. Porsi pembagian royalti adalah asumsi. Kredit 24 pencipta diisi manual dan belum diverifikasi. Aplikasi ini juga bukan nasihat hukum.
Rencana perbaikannya, menambah aturan pada prompt supaya pemutaran dijumlahkan lebih dulu dan ID rekaman ditampilkan.

## Slide 17 · Kesimpulan
Kesimpulannya, ketentuan tugas sudah kami penuhi: aplikasi basis data graf dengan LLM di Neo4j, dari baca tulis sampai shortest path, GDS, menjawab pertanyaan bisnis, dan pengujian tiga pertanyaan.
Data lagu kami berasal dari MusicBrainz dan LaguQA.
Sekian, terima kasih. Sekarang kami tunjukkan demonya.

---

## Demo singkat (sekitar 3 menit)

1. *Sebelum presentasi:* jalankan `npm run demo`, buka http://localhost:8080 di Chrome atau Edge. Layar awal hanya gambar latar dan deretan ikon di bawah. Klik ikon paling kanan (**Tampilan**) dan pastikan ketiga titik di bagian Status berwarna hijau.
2. Klik ikon **Jelajah Lagu** (ikon hijau), pilih Bengawan Solo: tunjukkan 9 cover dan 1 tanpa lisensi aktif. Ini tidak memakai LLM, jadi hasilnya pasti.
3. Klik ikon **Tanya Royalti** (ikon oranye), lalu klik **Royalti Kopi Kampus** atau **Karya bersengketa** di daftar kiri. Sekali klik langsung mengirim. Tunjukkan graf bukti, klik salah satu node untuk pindah halaman, lalu klik **Kembali ke jawaban**. Tab **Cypher** di sisi kiri menampilkan query yang dijalankan.
4. Hindari pertanyaan uji 1 lewat LLM saat demo: di pengujian, angka pemutarannya salah 4 dari 5 kali.
5. Setiap pertanyaan yang dikirim memakai kredit, sekitar $0,004–0,006.

## Pertanyaan yang mungkin muncul

**Apa beda variable-length dengan shortest path?**
Variable-length mengambil semua rantai sampai batas tertentu, sedangkan shortestPath hanya mencari satu jalur terpendek antara dua node.

**Bagaimana mencegah LLM mengubah atau menghapus data?**
Tiga lapis: teks query yang mengandung perintah tulis seperti CREATE, SET, atau DELETE ditolak; EXPLAIN harus menyatakan read-only; lalu dijalankan di transaksi baca.

**Apakah datanya asli?**
Lagu, musisi, dan label sebagian besar dari MusicBrainz dan LaguQA, ditambah data fiktif. Lisensi, pemutaran, sengketa, LMK, dan rupiah seluruhnya simulasi.

**Dari mana tahu jawaban LLM benar?**
Dibandingkan dengan query Cypher acuan, dan tiap jawaban punya graf bukti. Tetap perlu dicek manusia.

**Kenapa memakai Louvain?**
Louvain menemukan kelompok dari rapatnya hubungan tanpa kita tentukan dulu jumlah kelompoknya. Kami jalankan dengan satu thread (`concurrency: 1`) supaya hasilnya konsisten.

*Sebelum tampil, baca `cypher_acuan` di `eval/pertanyaan_uji.yaml` agar bisa menjelaskan kuncinya.*
