"""
generate_synthetic.py - Lengkapi data asli (MusicBrainz) dengan data SIMULASI untuk JejakRoyalti.

Input : data/asli/*.csv    (hasil scripts/fetch_musicbrainz.py)
Output: data/final/*.csv   (gabungan asli + sintetis, siap dimuat ke Neo4j)

Yang dibuat sintetis (semuanya FIKTIF, kolom `sumber` = "sintetis"):
  - penyanyi/grup cover dan label indie fiktif, rekaman cover fiktif (termasuk cover dari cover)
  - lagu baru fiktif yang memakai sampling rekaman asli
  - LMK (nama fiktif + "LMKN (simulasi)") dan keanggotaannya
  - pengguna komersial fiktif di Pekanbaru (kafe, restoran, hotel, karaoke, pusat belanja)
  - lisensi, log pemutaran September-November 2026, dan laporan sengketa (teks)

Aturan etika:
  - status "tanpa lisensi"/"kedaluwarsa" dan sengketa HANYA dikenakan ke rekaman & pengguna fiktif
  - rekaman cover asli (MusicBrainz) selalu diberi lisensi aktif (asumsi simulasi)
  - pelapor sengketa adalah LMK fiktif, bukan orang sungguhan
  - tarif dan nilai rupiah adalah angka simulasi, bukan tarif resmi

Seed acak tetap, jadi hasilnya selalu sama setiap kali dijalankan.
Jalankan:  python scripts/generate_synthetic.py
"""
from __future__ import annotations

import csv
import random
import re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASLI = ROOT / "data" / "asli"
FINAL = ROOT / "data" / "final"

SEED = 2026
TANGGAL_ACUAN = date(2026, 12, 5)          # "hari ini" dalam simulasi -> menentukan status lisensi
BULAN = ["2026-09", "2026-10", "2026-11"]  # periode log pemutaran
rng = random.Random(SEED)

# ----------------------------------------------------------------------------- kamus nama fiktif
NAMA_DEPAN = ["Raka", "Nadia", "Bima", "Salsa", "Dimas", "Ayu", "Fikri", "Laras", "Gilang", "Putri",
              "Reza", "Intan", "Arya", "Citra", "Yoga", "Tiara", "Fajar", "Nabila", "Rizky", "Dinda",
              "Hendra", "Mega", "Bayu", "Sekar", "Aldi", "Wulan", "Ilham", "Rara", "Teguh", "Anisa"]
NAMA_BELAKANG = ["Pratama", "Lestari", "Saputra", "Maharani", "Wijaya", "Anggraini", "Nugroho", "Permata",
                 "Siregar", "Harahap", "Hasibuan", "Effendi", "Syahputra", "Rahmawati", "Kurniawan",
                 "Sitompul", "Purba", "Melati", "Ramadhan", "Fitriani"]
KLASTER = ["pop", "rock", "jawa-dangdut", "indie-folk", "melayu"]
GENRE_KLASTER = {"pop": "pop", "rock": "rock", "jawa-dangdut": "dangdut koplo",
                 "indie-folk": "indie folk", "melayu": "pop melayu"}
NAMA_GRUP = [("Duo Senja Tepian", "pop"), ("Akustik Selasih", "indie-folk"), ("Trio Rintik", "pop"),
             ("Lentera Sore", "indie-folk"), ("Kopi Pagi Project", "pop"), ("Harmoni Sampan", "melayu"),
             ("Nada Kampus Binawidya", "rock"), ("Sanggar Serai", "jawa-dangdut"),
             ("Rumah Nada Rumbai", "rock"), ("Orkes Melayu Bandar", "melayu")]
NAMA_LABEL = ["Rekam Teduh Records", "Ruang Nada Indie", "Tepian Musik", "Senandung Digital",
              "Gelombang Suara Rekaman", "Akar Rumput Records", "Selasih Musik Mandiri"]
JUDUL_BARU = ["Senja di Tepian Siak", "Malam Minggu di Panam", "Kopi Sore Jalan Riau", "Lampu Jalan Sudirman",
              "Hujan di Bandar Serai", "Pulang ke Rumbai", "Surat untuk Tenayan", "Selasih di Ujung Senja",
              "Kenangan Pasar Bawah", "Langit Marpoyan", "Sampan di Sungai Siak", "Gerimis di Jembatan Siak"]
GAYA = {"pop": ["Cover Akustik", "Cover Piano", "Live Session", "Versi Jazz"],
        "rock": ["Cover Akustik", "Versi Rock Alternatif", "Live Session"],
        "jawa-dangdut": ["Versi Koplo", "Cover Akustik", "Versi Campursari"],
        "indie-folk": ["Cover Akustik", "Versi Folk", "Live Session"],
        "melayu": ["Versi Melayu", "Cover Akustik", "Versi Dangdut"]}
GAYA_ADAPTASI = {"Versi Koplo", "Versi Dangdut", "Versi Campursari", "Versi Melayu"}
LAGU_MELAYU = {"Soleram", "Selendang Mayang", "Injit Injit Semut", "Tari Tanggai"}   # lagu daerah bernuansa Melayu
ALIAS_PENCIPTA = {"gesang": "gesang martohartono"}   # ejaan buku LaguQA -> nama di MusicBrainz

KECAMATAN = ["Binawidya", "Tuah Madani", "Marpoyan Damai", "Bukit Raya", "Sail", "Sukajadi", "Lima Puluh",
             "Pekanbaru Kota", "Senapelan", "Rumbai", "Payung Sekaki", "Tenayan Raya", "Kulim"]
# jenis, jumlah, satuan kapasitas, rentang kapasitas, tarif simulasi per satuan per tahun (Rp)
JENIS_PENGGUNA = [("kafe", 16, "kursi", (20, 80), 60_000), ("restoran", 10, "kursi", (40, 150), 60_000),
                  ("hotel", 6, "kamar", (40, 200), 120_000), ("karaoke", 5, "room", (8, 30), 2_000_000),
                  ("pusat_perbelanjaan", 3, "m2", (5_000, 30_000), 2_500)]
NAMA_TEMPAT = {
    "kafe": ["Kafe Senja", "Kopi Tepian", "Kafe Selasih", "Kopi Rintik", "Kafe Teduh", "Kopi Sampan",
             "Kafe Embun", "Kopi Lentera", "Kafe Jendela Kota", "Kopi Serai", "Kafe Pelita", "Kopi Kampus",
             "Kafe Bayang", "Kopi Simpang", "Kafe Akar", "Kopi Sudut"],
    "restoran": ["Resto Gulai Patin", "Rumah Makan Lado Mudo", "Resto Bolu Kemojo", "Rumah Makan Sagu Raya",
                 "Resto Tepian Siak", "Rumah Makan Selera Kampung", "Resto Ikan Salai",
                 "Rumah Makan Pondok Serai", "Resto Laksa Riau", "Rumah Makan Asam Pedas"],
    "hotel": ["Hotel Tepian Permai", "Hotel Lancang Indah", "Hotel Selasih Raya", "Hotel Kota Bertuah",
              "Hotel Embun Pagi", "Hotel Sampan Emas"],
    "karaoke": ["Karaoke Nada Ceria", "Karaoke Suara Emas", "Karaoke Bintang Malam", "Karaoke Irama Kita",
                "Karaoke Gema Senja"],
    "pusat_perbelanjaan": ["Pusat Belanja Tepian Plaza", "Pusat Belanja Riau Sentosa", "Pusat Belanja Kota Lama"],
}
LMK = [{"lmk_id": "LMK-01", "nama": "LMKN (simulasi)", "jenis": "nasional"},
       {"lmk_id": "LMK-02", "nama": "LMK Swara Cipta", "jenis": "hak_cipta"},
       {"lmk_id": "LMK-03", "nama": "LMK Nada Pertiwi", "jenis": "hak_cipta"},
       {"lmk_id": "LMK-04", "nama": "LMK Insan Panggung", "jenis": "hak_terkait_pelaku"},
       {"lmk_id": "LMK-05", "nama": "LMK Rekam Nusantara", "jenis": "hak_terkait_produser"}]
KODE_LISENSI = {"pengumuman": "LP", "cover": "LC", "sampling": "LS"}

# perilaku pemutaran per jenis tempat
FAKTOR_JENIS = {"kafe": {"asli": 1.0, "cover": 2.0, "sampling": 1.2},
                "restoran": {"asli": 1.5, "cover": 1.0, "sampling": 0.8},
                "hotel": {"asli": 1.5, "cover": 0.8, "sampling": 0.5},
                "karaoke": {"asli": 3.0, "cover": 0.3, "sampling": 0.5},
                "pusat_perbelanjaan": {"asli": 1.5, "cover": 1.0, "sampling": 1.0}}
UKURAN_PLAYLIST = {"kafe": (25, 50), "restoran": (15, 35), "hotel": (15, 30), "karaoke": (40, 80),
                   "pusat_perbelanjaan": (20, 40)}
PUTAR_DASAR = {"kafe": 6, "restoran": 4, "hotel": 3, "karaoke": 10, "pusat_perbelanjaan": 8}
TARIF_PER_PUTAR = 2_500  # simulasi, untuk menaksir nilai klaim sengketa

NAMA_BULAN = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
              "September", "Oktober", "November", "Desember"]

TEMPLATE = {
    "cover_tanpa_lisensi": [
        "{pelapor} atas nama pemegang hak cipta lagu '{lagu}' melaporkan rekaman cover '{rekaman}' oleh {penampil} "
        "yang beredar tanpa lisensi cover ({status_lisensi}). Rekaman itu tercatat diputar {jumlah} kali di {tempat} "
        "pada September-November 2026. Pemegang hak meminta pemutaran dihentikan dan royalti tertunggak sekitar {nilai} dibayar.",
        "Cover '{rekaman}' ({penampil}) diunggah ke platform digital lalu dipakai sebagai musik latar di {tempat} "
        "tanpa izin pencipta lagu '{lagu}' ({status_lisensi}). Kerugian ditaksir {nilai}; "
        "pelapor menuntut takedown dan permintaan maaf tertulis.",
        "Pemegang hak lagu '{lagu}' keberatan karena {penampil} merilis ulang lagu tersebut dalam '{gaya}' tanpa izin "
        "({status_lisensi}), dan versi itu populer di tempat usaha di Pekanbaru dengan {total} kali putar tercatat, "
        "terbanyak di {tempat}. Diminta penyelesaian lewat mediasi dan pembagian royalti.",
    ],
    "pengguna_tanpa_lisensi": [
        "{tempat} ({jenis}, Kec. {kecamatan}) memutar musik secara komersial sebanyak {jumlah} kali putar "
        "pada September-November 2026 tanpa lisensi pengumuman yang berlaku ({status_lisensi}). "
        "Tagihan royalti simulasi sebesar {nilai} belum dibayarkan.",
        "Pengelola {tempat} menyatakan keberatan atas tagihan royalti karena merasa hanya memutar lagu dari akun "
        "streaming pribadi. LMKN (simulasi) menegaskan pemutaran di ruang usaha tetap wajib berlisensi; "
        "tercatat {jumlah} kali putar, sementara {status_lisensi}. Nilai tagihan {nilai}.",
        "{tempat} tetap memutar musik ({jumlah} kali putar tercatat) padahal {status_lisensi}. "
        "Pengelola beralasan sedang mengurus perpanjangan; LMKN (simulasi) meminta pembayaran {nilai}.",
    ],
    "sampling_tanpa_izin": [
        "Lagu '{lagu_baru}' oleh {penampil} memakai sampling {detik} detik dari rekaman '{asal}' tanpa izin pemilik "
        "master maupun pencipta ({status_lisensi}). Pelapor meminta kredit pencipta asli dicantumkan dan bagi hasil royalti "
        "senilai sekitar {nilai}.",
        "Potongan {detik} detik dari '{asal}' dipakai sebagai intro '{lagu_baru}' ({penampil}). Label perilis mengklaim "
        "penggunaan wajar, sedangkan pemilik master menilai itu pelanggaran karena dipakai komersial "
        "({status_lisensi}). Klaim kerugian {nilai}.",
    ],
    "kredit_tidak_dicantumkan": [
        "Cover '{rekaman}' oleh {penampil} sudah berlisensi, tetapi nama pencipta lagu '{lagu}' tidak dicantumkan "
        "di platform digital maupun materi promosi. Pelapor meminta perbaikan metadata kredit pencipta.",
        "Metadata rekaman '{rekaman}' keliru mencantumkan {penampil} sebagai pencipta lagu '{lagu}', sehingga royalti "
        "pencipta berpotensi salah salur. Diminta koreksi data di pusat data lagu.",
    ],
    "asal_daerah_tidak_dicantumkan": [
        "'{rekaman}' oleh {penampil} adalah aransemen lagu daerah '{lagu}' dari {daerah} yang tergolong ekspresi budaya "
        "tradisional (hak cipta dipegang negara). Rilisan dan pemutarannya ({total} kali putar) tidak menyebut asal daerah "
        "lagu. LMKN (simulasi) meneruskan keberatan pemerintah daerah dan meminta keterangan asal dicantumkan.",
        "Pemerintah daerah {daerah} melalui LMKN (simulasi) keberatan karena '{rekaman}' ({penampil}) mengubah lagu "
        "tradisional '{lagu}' tanpa menjaga kepatutan dan tanpa menyebut asalnya. Versi ini tercatat diputar {total} kali "
        "di tempat usaha di Pekanbaru.",
    ],
    "lirik_diubah": [
        "{penampil} mengubah sebagian lirik lagu '{lagu}' pada '{gaya}' tanpa persetujuan pencipta. Pemegang hak "
        "menilai perubahan itu mengubah makna lagu dan meminta versi tersebut ditarik.",
        "'{rekaman}' oleh {penampil} menambahkan bait baru bernuansa parodi pada lagu '{lagu}'. Lisensi cover yang "
        "dimiliki tidak mencakup adaptasi lirik, sehingga pelapor meminta lisensi adaptasi terpisah.",
    ],
}


# ----------------------------------------------------------------------------- utilitas
def baca(nama: str) -> list[dict]:
    with (ASLI / nama).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def tulis(nama: str, kolom: list[str], baris: list[dict]) -> int:
    with (FINAL / nama).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=kolom, extrasaction="ignore")
        w.writeheader()
        w.writerows(baris)
    return len(baris)


def klaster(genre: str) -> str:
    g = (genre or "").lower()
    if "melayu" in g:
        return "melayu"
    if any(k in g for k in ("dangdut", "campursari", "koplo")):
        return "jawa-dangdut"
    if any(k in g for k in ("indie", "folk", "keroncong", "daerah", "nasional")):
        return "indie-folk"
    if "rock" in g and "pop" not in g:
        return "rock"
    return "pop"


def norm_nama(teks: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (teks or "").lower()).strip()


def rupiah(n: float) -> str:
    return "Rp" + f"{int(n):,}".replace(",", ".")


def tgl_indo(d: date) -> str:
    return f"{d.day} {NAMA_BULAN[d.month]} {d.year}"


class Penomor:
    def __init__(self) -> None:
        self.n: dict[str, int] = defaultdict(int)

    def baru(self, prefix: str, lebar: int = 4) -> str:
        self.n[prefix] += 1
        return f"{prefix}-{self.n[prefix]:0{lebar}d}"


# ----------------------------------------------------------------------------- utama
def main() -> None:
    FINAL.mkdir(parents=True, exist_ok=True)
    ids = Penomor()

    lagu, musisi, rekaman = baca("lagu.csv"), baca("musisi.csv"), baca("rekaman.csv")
    label, penerbit = baca("label.csv"), baca("penerbit.csv")
    menciptakan, membawakan = baca("rel_menciptakan.csv"), baca("rel_membawakan.csv")
    merekam, merilis = baca("rel_merekam.csv"), baca("rel_merilis.csv")
    cover_dari, menerbitkan = baca("rel_cover_dari.csv"), baca("rel_menerbitkan.csv")
    anggota_band = baca("rel_anggota_band.csv")
    sampling_dari: list[dict] = []
    for r in rekaman:
        r["gaya"] = ""
    for l in lagu:
        l["kategori"], l["status_hak"] = "populer", "berpencipta"
    laguqa = baca("laguqa_lagu.csv") if (ASLI / "laguqa_lagu.csv").exists() else []

    lagu_by_id = {l["lagu_id"]: l for l in lagu}
    rek_by_id = {r["rekaman_id"]: r for r in rekaman}
    lagu_of_rek = {m["rekaman_id"]: m["lagu_id"] for m in merekam}
    asli_of_lagu = {lagu_of_rek[r["rekaman_id"]]: r["rekaman_id"] for r in rekaman if r["jenis"] == "asli"}
    cover_asli = defaultdict(list)
    for r in rekaman:
        if r["jenis"] == "cover":
            cover_asli[lagu_of_rek[r["rekaman_id"]]].append(r["rekaman_id"])

    def tahun(rid: str) -> int:
        t = rek_by_id[rid]["tahun"]
        return int(t) if t.isdigit() else 2000

    # ------------------------------------------------------------------ musisi & label fiktif
    nama_orang = [f"{d} {b}" for d in NAMA_DEPAN for b in NAMA_BELAKANG]
    rng.shuffle(nama_orang)
    nama_iter = iter(nama_orang)

    def musisi_baru(nama: str, tipe: str) -> str:
        mid = ids.baru("SM")
        musisi.append({"musisi_id": mid, "nama": nama, "tipe": tipe, "negara": "ID", "sumber": "sintetis"})
        return mid

    penampil: list[tuple[str, str]] = [(musisi_baru(next(nama_iter), "Person"), KLASTER[i % 5]) for i in range(36)]
    for nama, k in NAMA_GRUP:
        gid = musisi_baru(nama, "Group")
        penampil.append((gid, k))
        for _ in range(rng.choice([2, 3])):
            anggota_band.append({"musisi_id": musisi_baru(next(nama_iter), "Person"), "grup_id": gid})
    per_klaster = defaultdict(list)
    for pid, k in penampil:
        per_klaster[k].append(pid)
    semua_penampil = [p for p, _ in penampil]
    pencipta_baru = [musisi_baru(next(nama_iter), "Person") for _ in range(8)]

    label_fiktif = []
    for nama in NAMA_LABEL:
        lid = ids.baru("SLB", 2)
        label.append({"label_id": lid, "nama": nama, "sumber": "sintetis"})
        label_fiktif.append(lid)

    def rekaman_baru(judul, jenis, gaya, thn, lagu_id, pemain, lbl) -> str:
        rid = ids.baru("SR")
        row = {"rekaman_id": rid, "judul": judul, "jenis": jenis, "gaya": gaya, "tahun": str(thn), "sumber": "sintetis"}
        rekaman.append(row)
        rek_by_id[rid] = row
        lagu_of_rek[rid] = lagu_id
        merekam.append({"rekaman_id": rid, "lagu_id": lagu_id})
        for p in pemain:
            membawakan.append({"musisi_id": p, "rekaman_id": rid})
        if lbl:
            merilis.append({"label_id": lbl, "rekaman_id": rid})
        return rid

    # ------------------------------------------------------------------ cover fiktif (termasuk cover dari cover)
    cover_fiktif = []
    for lid in sorted(asli_of_lagu):
        l = lagu_by_id[lid]
        k = klaster(l["genre"])
        judul_dasar = re.sub(r"\s*\(.*\)\s*$", "", l["judul"]) or l["judul"]   # "Kangen (Ku Akan Datang)" -> "Kangen"
        dibuat: list[str] = []
        for _ in range(rng.choice([1, 2, 2, 3])):
            utama = rng.choice(per_klaster[k] if rng.random() < 0.75 else semua_penampil)
            pemain = [utama]
            if rng.random() < 0.15:
                kedua = rng.choice(semua_penampil)
                if kedua != utama:
                    pemain.append(kedua)
            r = rng.random()
            if dibuat and r < 0.35:
                asal = rng.choice(dibuat)                 # cover dari cover fiktif
            elif cover_asli[lid] and r < 0.55:
                asal = rng.choice(cover_asli[lid])        # cover dari cover asli
            else:
                asal = asli_of_lagu[lid]                  # cover dari rekaman asli
            gaya = rng.choice(GAYA[k])
            awal = min(max(tahun(asal), 2016), 2026)
            rid = rekaman_baru(f"{judul_dasar} ({gaya})", "cover", gaya, rng.randint(awal, 2026), lid, pemain,
                               rng.choice(label_fiktif) if rng.random() < 0.7 else None)
            cover_dari.append({"rekaman_id": rid, "asal_id": asal})
            dibuat.append(rid)
            cover_fiktif.append(rid)

    # ------------------------------------------------------------------ lagu daerah & nasional (LaguQA)
    daerah, berasal_dari = {}, []
    idx_nama = {norm_nama(m["nama"]): m["musisi_id"] for m in musisi}
    for q in laguqa:
        if q["kategori"] == "daerah":
            genre = "melayu daerah" if q["judul"] in LAGU_MELAYU else "lagu daerah"
        else:
            genre = "lagu nasional"
        lagu.append({"lagu_id": q["lagu_id"], "judul": q["judul"], "genre": genre, "bahasa": "", "tahun": "",
                     "kategori": q["kategori"], "status_hak": q["status_hak"], "sumber": "laguqa"})
        lagu_by_id[q["lagu_id"]] = lagu[-1]
        if q["daerah"]:
            did = "daerah-" + norm_nama(q["daerah"]).replace(" ", "-")
            daerah.setdefault(did, {"daerah_id": did, "nama": q["daerah"]})
            berasal_dari.append({"lagu_id": q["lagu_id"], "daerah_id": did})
        for nama in (re.split(r"\s+dan\s+|\s*&\s*", q["pencipta"]) if q["pencipta"] else []):
            kunci = ALIAS_PENCIPTA.get(norm_nama(nama), norm_nama(nama))
            mid = idx_nama.get(kunci)
            if not mid:   # pencipta belum ada -> node Musisi baru bersumber LaguQA
                mid = "laguqa-" + kunci.replace(" ", "-")
                musisi.append({"musisi_id": mid, "nama": nama.strip(), "tipe": "Person", "negara": "ID", "sumber": "laguqa"})
                idx_nama[kunci] = mid
            menciptakan.append({"musisi_id": mid, "lagu_id": q["lagu_id"], "peran": "musik & lirik"})
        # versi rekaman (semuanya fiktif: lagu daerah/nasional tidak punya satu "rekaman asli")
        k = klaster(genre)
        dibuat: list[str] = []
        for _ in range(rng.choice([1, 2, 2, 3])):
            asal = rng.choice(dibuat) if dibuat and rng.random() < 0.35 else None
            gaya = rng.choice(GAYA[k])
            rid = rekaman_baru(f"{q['judul']} ({gaya})", "cover", gaya,
                               rng.randint(max(tahun(asal), 2016) if asal else 2016, 2026), q["lagu_id"],
                               [rng.choice(per_klaster[k] if rng.random() < 0.75 else semua_penampil)],
                               rng.choice(label_fiktif) if rng.random() < 0.7 else None)
            if asal:
                cover_dari.append({"rekaman_id": rid, "asal_id": asal})
            dibuat.append(rid)
            cover_fiktif.append(rid)

    # ------------------------------------------------------------------ lagu baru fiktif dengan sampling
    asli_list = sorted(asli_of_lagu.items())
    sampling = []
    for judul in JUDUL_BARU:
        k = rng.choice(KLASTER)
        thn = rng.randint(2022, 2026)
        lid_baru = ids.baru("SL", 3)
        lagu.append({"lagu_id": lid_baru, "judul": judul, "genre": GENRE_KLASTER[k], "bahasa": "ind",
                     "tahun": str(thn), "kategori": "populer", "status_hak": "berpencipta", "sumber": "sintetis"})
        lagu_by_id[lid_baru] = lagu[-1]
        penulis = [rng.choice(pencipta_baru)]
        if rng.random() < 0.5:
            penulis.append(rng.choice(per_klaster[k]))   # penyanyi ikut menulis -> jejaring kolaborasi
        penulis = list(dict.fromkeys(penulis))
        peran = ["musik & lirik"] if len(penulis) == 1 else ["musik", "lirik"]
        for p, pr in zip(penulis, peran):
            menciptakan.append({"musisi_id": p, "lagu_id": lid_baru, "peran": pr})
        kandidat = [rid for l_id, rid in asli_list if klaster(lagu_by_id[l_id]["genre"]) == k] or [r for _, r in asli_list]
        asal = rng.choice(kandidat)
        rid = rekaman_baru(judul, "sampling", "", thn, lid_baru, [rng.choice(per_klaster[k])], rng.choice(label_fiktif))
        sampling_dari.append({"rekaman_id": rid, "asal_id": asal, "detik": rng.randint(3, 20)})
        sampling.append(rid)

    # ------------------------------------------------------------------ porsi pencipta per lagu
    per_lagu = defaultdict(list)
    for m in menciptakan:
        per_lagu[m["lagu_id"]].append(m)
    for rows in per_lagu.values():
        for m in rows:
            m["porsi"] = round(1 / len(rows), 4)

    # ------------------------------------------------------------------ keanggotaan LMK
    sumber_musisi = {m["musisi_id"]: m["sumber"] for m in musisi}
    anggota_lmk, lmk_pencipta = [], {}
    for pid in sorted({m["musisi_id"] for m in menciptakan}):
        if sumber_musisi[pid] == "sintetis" and rng.random() < 0.2:
            continue
        lmk_pencipta[pid] = rng.choice(["LMK-02", "LMK-03"])
        anggota_lmk.append({"pihak_id": pid, "pihak_tipe": "Musisi", "lmk_id": lmk_pencipta[pid]})
    for pid in sorted({m["musisi_id"] for m in membawakan}):
        if sumber_musisi[pid] == "sintetis" and rng.random() < 0.3:
            continue
        anggota_lmk.append({"pihak_id": pid, "pihak_tipe": "Musisi", "lmk_id": "LMK-04"})
    for lb in label:
        if lb["sumber"] == "sintetis" and rng.random() < 0.3:
            continue
        anggota_lmk.append({"pihak_id": lb["label_id"], "pihak_tipe": "Label", "lmk_id": "LMK-05"})
    for pb in penerbit:
        anggota_lmk.append({"pihak_id": pb["penerbit_id"], "pihak_tipe": "Penerbit", "lmk_id": rng.choice(["LMK-02", "LMK-03"])})

    # ------------------------------------------------------------------ pengguna komersial fiktif
    pengguna = []
    tarif = {}
    for jenis, jumlah, satuan, (lo, hi), tarif_satuan in JENIS_PENGGUNA:
        nama_list = NAMA_TEMPAT[jenis][:]
        rng.shuffle(nama_list)
        tarif[jenis] = tarif_satuan
        for i in range(jumlah):
            kec = rng.choice(KECAMATAN)
            kap = rng.randint(lo, hi)
            pengguna.append({"pengguna_id": ids.baru("PG", 3),
                             "nama": nama_list[i] + (f" {kec}" if jenis in ("kafe", "restoran") else ""),
                             "jenis": jenis, "kecamatan": kec, "kota": "Pekanbaru",
                             "kapasitas": round(kap, -2) if satuan == "m2" else kap,
                             "satuan_kapasitas": satuan, "sumber": "sintetis"})

    # ------------------------------------------------------------------ lisensi
    lisensi, memegang, mengizinkan, atas, diterbitkan = [], [], [], [], []
    status_lis, hingga_lis = {}, {}

    def lisensi_baru(jenis: str, dari: date, hingga: date, nilai="") -> str:
        lid = ids.baru("LIS")
        lisensi.append({"lisensi_id": lid, "no_lisensi": f"{KODE_LISENSI[jenis]}/{dari.year}/{lid[-4:]}",
                        "jenis": jenis, "berlaku_dari": dari.isoformat(), "berlaku_hingga": hingga.isoformat(),
                        "status": "aktif" if hingga >= TANGGAL_ACUAN else "kedaluwarsa",
                        "nilai_rp": nilai, "sumber": "sintetis"})
        return lid

    for p in pengguna:   # lisensi pengumuman (blanket) dari LMKN
        r = rng.random()
        if r < 0.15:
            status_lis[p["pengguna_id"]] = "tanpa_lisensi"
            continue
        if r < 0.30:
            dari, hingga = rng.choice([(date(2025, 7, 1), date(2026, 6, 30)), (date(2025, 10, 1), date(2026, 9, 30))])
        else:
            dari, hingga = rng.choice([(date(2026, 1, 1), date(2026, 12, 31)), (date(2026, 7, 1), date(2027, 6, 30))])
        lid = lisensi_baru("pengumuman", dari, hingga, p["kapasitas"] * tarif[p["jenis"]])
        status_lis[p["pengguna_id"]] = lisensi[-1]["status"]
        hingga_lis[p["pengguna_id"]] = hingga
        memegang.append({"pemegang_id": p["pengguna_id"], "pemegang_tipe": "Pengguna", "lisensi_id": lid})
        diterbitkan.append({"lisensi_id": lid, "lmk_id": "LMK-01"})

    label_of_rek = defaultdict(list)
    for m in merilis:
        label_of_rek[m["rekaman_id"]].append(m["label_id"])
    pemain_of_rek = defaultdict(list)
    for m in membawakan:
        pemain_of_rek[m["rekaman_id"]].append(m["musisi_id"])
    pencipta_of_lagu = defaultdict(list)
    for m in menciptakan:
        pencipta_of_lagu[m["lagu_id"]].append(m["musisi_id"])
    asal_sampling = {s["rekaman_id"]: s["asal_id"] for s in sampling_dari}

    for rek in rekaman:   # lisensi cover / sampling
        rid, jenis = rek["rekaman_id"], rek["jenis"]
        if jenis == "asli":
            continue
        if lagu_by_id[lagu_of_rek[rid]]["status_hak"] == "ekspresi_budaya_tradisional":
            status_lis[rid] = "tidak_diperlukan"   # hak cipta dipegang negara: tidak ada lisensi pencipta
            continue
        if rek["sumber"] != "sintetis":
            status = "aktif"                       # cover asli: selalu diasumsikan berlisensi
        else:
            peluang = (0.60, 0.15) if jenis == "cover" else (0.50, 0.15)
            r = rng.random()
            status = "aktif" if r < peluang[0] else "kedaluwarsa" if r < sum(peluang) else "tanpa_lisensi"
        status_lis[rid] = status
        if status == "tanpa_lisensi":
            continue
        dari = date(min(tahun(rid), 2026), 1, 1)
        hingga = date(2030, 12, 31) if status == "aktif" else rng.choice([date(2026, 6, 30), date(2026, 10, 31)])
        lid = lisensi_baru(jenis, dari, hingga)
        hingga_lis[rid] = hingga
        if label_of_rek[rid]:
            memegang.append({"pemegang_id": label_of_rek[rid][0], "pemegang_tipe": "Label", "lisensi_id": lid})
        else:
            memegang.append({"pemegang_id": pemain_of_rek[rid][0], "pemegang_tipe": "Musisi", "lisensi_id": lid})
        mengizinkan.append({"lisensi_id": lid, "rekaman_id": rid})
        lagu_target = lagu_of_rek[asal_sampling[rid]] if jenis == "sampling" else lagu_of_rek[rid]
        atas.append({"lisensi_id": lid, "lagu_id": lagu_target})
        penerbit_lis = next((lmk_pencipta[p] for p in pencipta_of_lagu[lagu_target] if p in lmk_pencipta), "LMK-02")
        diterbitkan.append({"lisensi_id": lid, "lmk_id": penerbit_lis})

    # ------------------------------------------------------------------ log pemutaran
    populer = {r["rekaman_id"]: rng.lognormvariate(0, 0.7) for r in rekaman}
    memutar = []
    for p in pengguna:
        jenis = p["jenis"]
        favorit = rng.choice(KLASTER)
        bobot = {}
        for r in rekaman:
            rid = r["rekaman_id"]
            k = klaster(lagu_by_id[lagu_of_rek[rid]]["genre"])
            bobot[rid] = populer[rid] * FAKTOR_JENIS[jenis][r["jenis"]] * (2.5 if k == favorit else 1.0)
        n = min(rng.randint(*UKURAN_PLAYLIST[jenis]), len(bobot))
        dipilih = sorted(bobot, key=lambda x: rng.random() ** (1 / bobot[x]), reverse=True)[:n]
        for rid in dipilih:
            mu = PUTAR_DASAR[jenis] * min(populer[rid], 3)
            for b in BULAN:
                j = max(0, round(rng.gauss(mu, mu * 0.4)))
                if j:
                    memutar.append({"pengguna_id": p["pengguna_id"], "rekaman_id": rid, "bulan": b, "jumlah": j})

    # ------------------------------------------------------------------ sengketa (teks untuk LLM)
    putar_rek = defaultdict(lambda: defaultdict(int))
    putar_peng = defaultdict(int)
    for m in memutar:
        putar_rek[m["rekaman_id"]][m["pengguna_id"]] += m["jumlah"]
        putar_peng[m["pengguna_id"]] += m["jumlah"]
    nama_musisi = {m["musisi_id"]: m["nama"] for m in musisi}
    nama_lmk = {l["lmk_id"]: l["nama"] for l in LMK}
    peng_by_id = {p["pengguna_id"]: p for p in pengguna}

    def nama_pemain(rid: str) -> str:
        return " & ".join(nama_musisi[p] for p in pemain_of_rek[rid])

    def ket_lisensi(kunci: str) -> str:
        if status_lis.get(kunci) == "kedaluwarsa":
            return f"lisensi berakhir {tgl_indo(hingga_lis[kunci])}"
        return "lisensi tidak pernah diajukan"

    def pelapor_lagu(lid: str) -> str:
        return next((lmk_pencipta[p] for p in pencipta_of_lagu[lid] if p in lmk_pencipta), "LMK-02")

    sengketa, melaporkan, terkait = [], [], []

    def sengketa_baru(kategori: str, pelapor: str, nilai: float, target: list[tuple[str, str]], **isi) -> None:
        sid = ids.baru("SK", 3)
        teks = rng.choice(TEMPLATE[kategori]).format(pelapor=nama_lmk[pelapor], nilai=rupiah(nilai), **isi)
        sengketa.append({"sengketa_id": sid, "tanggal": (date(2026, 9, 1) + timedelta(days=rng.randint(0, 90))).isoformat(),
                         "kategori": kategori,
                         "status": rng.choices(["dilaporkan", "mediasi", "selesai"], [0.5, 0.3, 0.2])[0],
                         "nilai_klaim_rp": int(nilai), "deskripsi": teks, "sumber": "sintetis"})
        melaporkan.append({"lmk_id": pelapor, "sengketa_id": sid})
        for tid, tipe in target:
            terkait.append({"sengketa_id": sid, "target_id": tid, "target_tipe": tipe})

    def bulatkan(n: float) -> int:
        return int(round(n / 50_000) * 50_000) or 50_000

    terpakai = set()
    # A. cover fiktif tanpa lisensi aktif yang diputar
    kandidat_a = sorted((rid for rid in cover_fiktif if status_lis[rid] in ("kedaluwarsa", "tanpa_lisensi") and putar_rek[rid]),
                        key=lambda x: -sum(putar_rek[x].values()))
    for rid in kandidat_a[:12]:
        tempat, jumlah = max(putar_rek[rid].items(), key=lambda kv: kv[1])
        total = sum(putar_rek[rid].values())
        lid = lagu_of_rek[rid]
        sengketa_baru("cover_tanpa_lisensi", pelapor_lagu(lid), bulatkan(total * TARIF_PER_PUTAR * rng.uniform(1, 3)),
                      [(rid, "Rekaman"), (tempat, "Pengguna")],
                      lagu=lagu_by_id[lid]["judul"], rekaman=rek_by_id[rid]["judul"], penampil=nama_pemain(rid),
                      gaya=rek_by_id[rid]["gaya"], tempat=peng_by_id[tempat]["nama"], jumlah=jumlah, total=total,
                      status_lisensi=ket_lisensi(rid))
        terpakai.add(rid)
    # B. pengguna tanpa lisensi / lisensi kedaluwarsa yang tetap memutar musik
    kandidat_b = sorted((pid for pid, s in status_lis.items() if pid.startswith("PG") and s != "aktif" and putar_peng[pid]),
                        key=lambda x: -putar_peng[x])
    for pid in kandidat_b[:7]:
        p = peng_by_id[pid]
        sengketa_baru("pengguna_tanpa_lisensi", "LMK-01", p["kapasitas"] * tarif[p["jenis"]], [(pid, "Pengguna")],
                      tempat=p["nama"], jenis=p["jenis"].replace("_", " "), kecamatan=p["kecamatan"],
                      jumlah=putar_peng[pid], status_lisensi=ket_lisensi(pid))
    # C. sampling tanpa lisensi aktif
    for rid in sampling:
        if status_lis[rid] == "aktif":
            continue
        asal = asal_sampling[rid]
        detik = next(s["detik"] for s in sampling_dari if s["rekaman_id"] == rid)
        sengketa_baru("sampling_tanpa_izin", rng.choice(["LMK-05", pelapor_lagu(lagu_of_rek[asal])]),
                      bulatkan(rng.uniform(5, 40) * 1_000_000), [(rid, "Rekaman"), (asal, "Rekaman")],
                      lagu_baru=rek_by_id[rid]["judul"], penampil=nama_pemain(rid), detik=detik,
                      asal=rek_by_id[asal]["judul"], status_lisensi=ket_lisensi(rid))
    # D. cover fiktif berlisensi tetapi kredit pencipta tidak dicantumkan
    kandidat_d = [rid for rid in cover_fiktif if status_lis[rid] == "aktif" and putar_rek[rid] and rid not in terpakai]
    for rid in rng.sample(kandidat_d, min(4, len(kandidat_d))):
        lid = lagu_of_rek[rid]
        sengketa_baru("kredit_tidak_dicantumkan", pelapor_lagu(lid), bulatkan(rng.uniform(1, 5) * 1_000_000),
                      [(rid, "Rekaman")], lagu=lagu_by_id[lid]["judul"], rekaman=rek_by_id[rid]["judul"],
                      penampil=nama_pemain(rid))
        terpakai.add(rid)
    # E. adaptasi lirik tanpa izin
    kandidat_e = [rid for rid in cover_fiktif if rek_by_id[rid]["gaya"] in GAYA_ADAPTASI and rid not in terpakai
                  and status_lis[rid] != "tidak_diperlukan"]
    for rid in rng.sample(kandidat_e, min(3, len(kandidat_e))):
        lid = lagu_of_rek[rid]
        sengketa_baru("lirik_diubah", pelapor_lagu(lid), bulatkan(rng.uniform(2, 10) * 1_000_000),
                      [(rid, "Rekaman")], lagu=lagu_by_id[lid]["judul"], rekaman=rek_by_id[rid]["judul"],
                      penampil=nama_pemain(rid), gaya=rek_by_id[rid]["gaya"])
        terpakai.add(rid)
    # F. versi lagu daerah (ekspresi budaya tradisional) yang tidak menyebut asal daerah
    nama_daerah_lagu = {b["lagu_id"]: daerah[b["daerah_id"]]["nama"] for b in berasal_dari}
    kandidat_f = [rid for rid in cover_fiktif if status_lis[rid] == "tidak_diperlukan" and putar_rek[rid]
                  and rid not in terpakai]
    for rid in rng.sample(kandidat_f, min(3, len(kandidat_f))):
        lid = lagu_of_rek[rid]
        sengketa_baru("asal_daerah_tidak_dicantumkan", "LMK-01", bulatkan(rng.uniform(1, 4) * 1_000_000),
                      [(rid, "Rekaman")], lagu=lagu_by_id[lid]["judul"], rekaman=rek_by_id[rid]["judul"],
                      penampil=nama_pemain(rid), daerah=nama_daerah_lagu.get(lid, "-"),
                      total=sum(putar_rek[rid].values()))

    # ------------------------------------------------------------------ tulis data/final
    n = {
        "lagu": tulis("lagu.csv", ["lagu_id", "judul", "genre", "bahasa", "tahun", "kategori", "status_hak", "sumber"], lagu),
        "daerah": tulis("daerah.csv", ["daerah_id", "nama"], sorted(daerah.values(), key=lambda d: d["nama"])),
        "rel_berasal_dari": tulis("rel_berasal_dari.csv", ["lagu_id", "daerah_id"], berasal_dari),
        "musisi": tulis("musisi.csv", ["musisi_id", "nama", "tipe", "negara", "sumber"], musisi),
        "rekaman": tulis("rekaman.csv", ["rekaman_id", "judul", "jenis", "gaya", "tahun", "sumber"], rekaman),
        "label": tulis("label.csv", ["label_id", "nama", "sumber"], label),
        "penerbit": tulis("penerbit.csv", ["penerbit_id", "nama", "sumber"], penerbit),
        "lmk": tulis("lmk.csv", ["lmk_id", "nama", "jenis"], LMK),
        "pengguna": tulis("pengguna.csv", ["pengguna_id", "nama", "jenis", "kecamatan", "kota", "kapasitas",
                                           "satuan_kapasitas", "sumber"], pengguna),
        "lisensi": tulis("lisensi.csv", ["lisensi_id", "no_lisensi", "jenis", "berlaku_dari", "berlaku_hingga",
                                         "status", "nilai_rp", "sumber"], lisensi),
        "sengketa": tulis("sengketa.csv", ["sengketa_id", "tanggal", "kategori", "status", "nilai_klaim_rp",
                                           "deskripsi", "sumber"], sengketa),
        "rel_menciptakan": tulis("rel_menciptakan.csv", ["musisi_id", "lagu_id", "peran", "porsi"], menciptakan),
        "rel_membawakan": tulis("rel_membawakan.csv", ["musisi_id", "rekaman_id"], membawakan),
        "rel_merekam": tulis("rel_merekam.csv", ["rekaman_id", "lagu_id"], merekam),
        "rel_merilis": tulis("rel_merilis.csv", ["label_id", "rekaman_id"], merilis),
        "rel_menerbitkan": tulis("rel_menerbitkan.csv", ["penerbit_id", "lagu_id"], menerbitkan),
        "rel_cover_dari": tulis("rel_cover_dari.csv", ["rekaman_id", "asal_id"], cover_dari),
        "rel_sampling_dari": tulis("rel_sampling_dari.csv", ["rekaman_id", "asal_id", "detik"], sampling_dari),
        "rel_anggota_band": tulis("rel_anggota_band.csv", ["musisi_id", "grup_id"], anggota_band),
        "rel_anggota_lmk": tulis("rel_anggota_lmk.csv", ["pihak_id", "pihak_tipe", "lmk_id"], anggota_lmk),
        "rel_memegang": tulis("rel_memegang.csv", ["pemegang_id", "pemegang_tipe", "lisensi_id"], memegang),
        "rel_mengizinkan": tulis("rel_mengizinkan.csv", ["lisensi_id", "rekaman_id"], mengizinkan),
        "rel_atas": tulis("rel_atas.csv", ["lisensi_id", "lagu_id"], atas),
        "rel_diterbitkan_oleh": tulis("rel_diterbitkan_oleh.csv", ["lisensi_id", "lmk_id"], diterbitkan),
        "rel_memutar": tulis("rel_memutar.csv", ["pengguna_id", "rekaman_id", "bulan", "jumlah"], memutar),
        "rel_melaporkan": tulis("rel_melaporkan.csv", ["lmk_id", "sengketa_id"], melaporkan),
        "rel_terkait": tulis("rel_terkait.csv", ["sengketa_id", "target_id", "target_tipe"], terkait),
    }
    print("Data final ditulis ke", FINAL)
    for k, v in n.items():
        print(f"  {k:<22} {v:>6}")


if __name__ == "__main__":
    main()
