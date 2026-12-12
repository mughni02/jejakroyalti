"""Model estimasi royalti (SIMULASI) — implementasi RANCANGAN §7.

Semua porsi ada di konstanta di bawah ini. Perhitungan (fungsi murni `tentukan_dana` dan `bagi_royalti`)
dipisah dari pengambilan data (`estimasi`) supaya bisa dites tanpa Neo4j.

Ringkasan aturan:
1. Dana bulanan = nilai lisensi pengumuman ÷ 12 (tersalurkan / terutang / potensi tanpa lisensi).
2. Dana dibagi ke rekaman sebanding jumlah putar bulan itu.
3. Bagian rekaman: 50% hak cipta, 50% hak terkait.
4. Hak cipta → pencipta menurut porsi (cover tetap ke pencipta lagu asli). Sampling 70/30 (lagu baru/lagu disampling).
   Lagu ekspresi budaya tradisional → Negara (dikelola LMKN).
5. Hak terkait → 50% pelaku (dibagi rata, grup = 1 penerima) + 50% label. Tanpa label → 100% pelaku.
   Sampling 80/20 (rekaman baru / master yang disampling).
6. Penyaluran lewat LMK sesuai peran; bukan anggota → ditahan di LMKN.
7. Cover tanpa lisensi aktif / sampling tanpa izin tetap dihitung, tetapi ditandai pelanggaran.
8. Penerbit hanya dicatat sebagai pengelola hak cipta (tidak mendapat bagian terpisah).
"""
import calendar
import statistics
from collections import defaultdict

# ---------------------------------------------------------------- parameter (asumsi simulasi)
BULAN_PER_TAHUN = 12
PORSI_HAK_CIPTA = 0.5
PORSI_HAK_TERKAIT = 0.5
PORSI_SAMPLING_PENCIPTA_BARU = 0.7
PORSI_SAMPLING_PENCIPTA_SAMPEL = 0.3
PORSI_TERKAIT_PELAKU = 0.5
PORSI_TERKAIT_PRODUSER = 0.5
PORSI_SAMPLING_TERKAIT_BARU = 0.8
PORSI_SAMPLING_TERKAIT_MASTER = 0.2

EBT = "ekspresi_budaya_tradisional"
NAMA_LMKN_BAWAAN = "LMKN (simulasi)"
DITAHAN = "ditahan di LMKN (belum anggota LMK)"
NEGARA = {"pihak_id": "NEGARA", "nama": "Negara (ekspresi budaya tradisional)", "tipe": "Negara"}
PENCIPTA_TAK_TERCATAT = {"pihak_id": "TANPA-PENCIPTA", "nama": "Pencipta tidak tercatat", "tipe": "Musisi"}
PELAKU_TAK_TERCATAT = {"pihak_id": "TANPA-PELAKU", "nama": "Pemegang hak terkait tidak tercatat", "tipe": "Musisi"}


# ---------------------------------------------------------------- 1. dana bulanan
def batas_bulan(bulan: str) -> tuple[str, str]:
    tahun, b = (int(x) for x in bulan.split("-"))
    return f"{tahun:04d}-{b:02d}-01", f"{tahun:04d}-{b:02d}-{calendar.monthrange(tahun, b)[1]:02d}"


def _rp(n: float) -> str:
    return "Rp" + f"{round(n):,}".replace(",", ".")


def tentukan_dana(lisensi: list[dict], bulan: str, nilai_sejenis: list[int]) -> dict:
    """Pilih dasar dana bulanan dari lisensi pengumuman milik pengguna.

    lisensi: [{no_lisensi, status, nilai_rp, berlaku_dari 'YYYY-MM-DD', berlaku_hingga 'YYYY-MM-DD'}]
    nilai_sejenis: nilai_rp lisensi pengumuman milik pengguna sejenis (untuk median kalau tanpa lisensi).
    """
    awal, akhir = batas_bulan(bulan)

    def berlaku(l):
        return l.get("status") != "dicabut" and l["berlaku_dari"] <= akhir and l["berlaku_hingga"] >= awal

    aktif = [l for l in lisensi if berlaku(l)]
    if aktif:
        l = max(aktif, key=lambda x: x["berlaku_dari"])
        return {
            "dana_rp": l["nilai_rp"] / BULAN_PER_TAHUN,
            "status_dana": "tersalurkan",
            "dasar_dana": f"lisensi {l['no_lisensi']} berlaku ({_rp(l['nilai_rp'])}/tahun ÷ 12)",
        }
    if lisensi:
        l = max(lisensi, key=lambda x: x["berlaku_hingga"])
        return {
            "dana_rp": l["nilai_rp"] / BULAN_PER_TAHUN,
            "status_dana": "terutang",
            "dasar_dana": f"lisensi {l['no_lisensi']} tidak berlaku pada {bulan} (status {l.get('status')}); "
            f"dana dihitung dari nilainya {_rp(l['nilai_rp'])}/tahun ÷ 12",
        }
    median = statistics.median(nilai_sejenis) if nilai_sejenis else 0
    return {
        "dana_rp": median / BULAN_PER_TAHUN,
        "status_dana": "potensi",
        "dasar_dana": f"tanpa lisensi; median lisensi pengumuman tempat sejenis {_rp(median)}/tahun ÷ 12",
    }


# ---------------------------------------------------------------- 2–8. pembagian
class _Kumpulan:
    """Menjumlahkan nominal per (pihak, peran, jenis hak)."""

    def __init__(self, nama_lmkn: str):
        self.data: dict[tuple, dict] = {}
        self.nama_lmkn = nama_lmkn

    def tambah(self, pihak: dict, peran: str, jenis_hak: str, nominal: float, rekaman_id: str,
               lmk: str | None, catatan: str | None = None):
        if nominal <= 0:
            return
        k = (pihak["pihak_id"], peran, jenis_hak)
        e = self.data.get(k)
        if e is None:
            e = self.data[k] = {
                "pihak_id": pihak["pihak_id"],
                "nama": pihak.get("nama") or pihak["pihak_id"],
                "tipe": pihak.get("tipe", "Musisi"),
                "peran": peran,
                "jenis_hak": jenis_hak,
                "nominal": 0.0,
                "lmk": lmk or DITAHAN,
                "rekaman": set(),
                "catatan": set(),
            }
        e["nominal"] += nominal
        e["rekaman"].add(rekaman_id)
        if catatan:
            e["catatan"].add(catatan)


def _bagi_pencipta(kum: _Kumpulan, lagu: dict | None, nominal: float, rid: str, catatan: str | None):
    if nominal <= 0:
        return
    if not lagu:
        kum.tambah(PENCIPTA_TAK_TERCATAT, "pencipta", "hak_cipta", nominal, rid, None, catatan)
        return
    if lagu.get("status_hak") == EBT:
        kum.tambah(NEGARA, "pencipta", "hak_cipta", nominal, rid, kum.nama_lmkn,
                   _gabung(catatan, "UU 28/2014 Ps. 38, dikelola LMKN"))
        return
    pencipta = lagu.get("pencipta") or []
    if not pencipta:
        kum.tambah(PENCIPTA_TAK_TERCATAT, "pencipta", "hak_cipta", nominal, rid, None, catatan)
        return
    total_porsi = sum((p.get("porsi") or 0) for p in pencipta)
    pengelola = ", ".join(p["nama"] for p in lagu.get("penerbit") or [])
    for p in pencipta:
        bagian = ((p.get("porsi") or 0) / total_porsi) if total_porsi > 0 else 1 / len(pencipta)
        kum.tambah({**p, "tipe": "Musisi"}, "pencipta", "hak_cipta", nominal * bagian, rid, p.get("lmk"),
                   _gabung(catatan, f"dikelola penerbit {pengelola}" if pengelola else None))


def _bagi_terkait(kum: _Kumpulan, pelaku: list[dict], label: list[dict], nominal: float, rid: str,
                  catatan: str | None):
    if nominal <= 0:
        return
    if not pelaku and not label:
        kum.tambah(PELAKU_TAK_TERCATAT, "pelaku", "hak_terkait", nominal, rid, None, catatan)
        return
    porsi_pelaku = PORSI_TERKAIT_PELAKU if label else 1.0
    porsi_label = PORSI_TERKAIT_PRODUSER if pelaku else 1.0
    for x in pelaku:
        kum.tambah({**x, "tipe": x.get("tipe", "Musisi")}, "pelaku", "hak_terkait",
                   nominal * porsi_pelaku / len(pelaku), rid, x.get("lmk"), catatan)
    for x in label:
        kum.tambah({**x, "tipe": "Label"}, "produser", "hak_terkait",
                   nominal * porsi_label / len(label), rid, x.get("lmk"), catatan)


def _gabung(*teks):
    isi = [t for t in teks if t]
    return "; ".join(isi) if isi else None


def bagi_royalti(dana_rp: float, rekaman: list[dict], nama_lmkn: str = NAMA_LMKN_BAWAAN) -> dict:
    """Bagi dana bulanan ke penerima.

    rekaman: [{rekaman_id, judul, jenis, jumlah, lisensi_aktif,
               lagu: {lagu_id, judul, status_hak, pencipta: [{pihak_id, nama, porsi, lmk}], penerbit: [{nama}]},
               pelaku: [{pihak_id, nama, tipe, lmk}], label: [{pihak_id, nama, lmk}],
               sampel: None | {lagu: {...}, pelaku: [...], label: [...]}}]
    """
    total_putar = sum(r["jumlah"] for r in rekaman)
    kum = _Kumpulan(nama_lmkn)
    pelanggaran = []
    if total_putar > 0 and dana_rp > 0:
        for r in rekaman:
            bagian = dana_rp * r["jumlah"] / total_putar
            hc, ht = bagian * PORSI_HAK_CIPTA, bagian * PORSI_HAK_TERKAIT
            rid = r["rekaman_id"]
            sampel = r.get("sampel") if r["jenis"] == "sampling" else None
            lagu_dilindungi = (sampel or {}).get("lagu") if sampel else r.get("lagu")
            catatan = None
            if r["jenis"] in ("cover", "sampling") and not r.get("lisensi_aktif") \
                    and (lagu_dilindungi or {}).get("status_hak") == "berpencipta":
                masalah = "cover tanpa lisensi aktif" if r["jenis"] == "cover" else "sampling tanpa izin"
                # "dari …" = sumber dananya; pelanggaran dilakukan pembuat rekaman, bukan pencipta lagu.
                catatan = f"dari {masalah}"
                pelanggaran.append({"rekaman_id": rid, "judul": r["judul"], "jenis": r["jenis"],
                                    "jumlah": r["jumlah"], "masalah": masalah})
            if sampel:
                _bagi_pencipta(kum, r.get("lagu"), hc * PORSI_SAMPLING_PENCIPTA_BARU, rid, catatan)
                _bagi_pencipta(kum, sampel.get("lagu"), hc * PORSI_SAMPLING_PENCIPTA_SAMPEL, rid,
                               _gabung(catatan, "pencipta lagu yang disampling"))
                _bagi_terkait(kum, r.get("pelaku") or [], r.get("label") or [], ht * PORSI_SAMPLING_TERKAIT_BARU,
                              rid, catatan)
                _bagi_terkait(kum, sampel.get("pelaku") or [], sampel.get("label") or [],
                              ht * PORSI_SAMPLING_TERKAIT_MASTER, rid, _gabung(catatan, "pemilik master yang disampling"))
            else:
                _bagi_pencipta(kum, r.get("lagu"), hc, rid, catatan)
                _bagi_terkait(kum, r.get("pelaku") or [], r.get("label") or [], ht, rid, catatan)

    penerima = sorted(kum.data.values(), key=lambda e: (-e["nominal"], e["nama"]))
    bulat = _bulatkan_sisa_terbesar([e["nominal"] for e in penerima])
    per_lmk = defaultdict(int)
    for e, n in zip(penerima, bulat):
        per_lmk[e["lmk"]] += n
    hasil_penerima = [
        {
            "pihak_id": e["pihak_id"],
            "nama": e["nama"],
            "tipe": e["tipe"],
            "peran": e["peran"],
            "jenis_hak": e["jenis_hak"],
            "nominal_rp": n,
            "jumlah_rekaman": len(e["rekaman"]),
            "lmk": e["lmk"],
            "catatan": "; ".join(sorted(e["catatan"])) or None,
        }
        for e, n in zip(penerima, bulat)
    ]
    return {
        "penerima": hasil_penerima,
        "per_lmk": [{"lmk": k, "nominal_rp": v} for k, v in sorted(per_lmk.items(), key=lambda x: -x[1])],
        "total_putar": total_putar,
        "jumlah_rekaman": len(rekaman),
        # total per jenis hak dari nilai sebelum dibulatkan → tepat 50:50
        "hak_cipta_rp": round(sum(e["nominal"] for e in penerima if e["jenis_hak"] == "hak_cipta")),
        "hak_terkait_rp": round(sum(e["nominal"] for e in penerima if e["jenis_hak"] == "hak_terkait")),
        "pelanggaran": pelanggaran,
    }


def _bulatkan_sisa_terbesar(nilai: list[float]) -> list[int]:
    """Bulatkan ke rupiah utuh sehingga jumlahnya tetap sama dengan total yang dibulatkan (metode sisa terbesar)."""
    target = round(sum(nilai))
    dasar = [int(v) for v in nilai]
    sisa = target - sum(dasar)
    urutan = sorted(range(len(nilai)), key=lambda i: -(nilai[i] - dasar[i]))
    for i in urutan[:max(0, sisa)]:
        dasar[i] += 1
    return dasar


# ---------------------------------------------------------------- pengambilan data (Neo4j)
# Setiap query satu pola sederhana; hasilnya dirangkai di Python menjadi struktur untuk bagi_royalti().
Q_PENGGUNA = """// Tempat usaha
MATCH (p:Pengguna {pengguna_id: $pengguna_id})
RETURN p.pengguna_id AS pengguna_id, p.nama AS nama, p.jenis AS jenis, p.kecamatan AS kecamatan"""

Q_LISENSI_PENGUMUMAN = """// Lisensi pengumuman milik tempat itu (dasar dana royalti)
MATCH (p:Pengguna {pengguna_id: $pengguna_id})-[:MEMEGANG]->(lis:Lisensi {jenis: 'pengumuman'})
RETURN lis.no_lisensi AS no_lisensi, lis.status AS status, lis.nilai_rp AS nilai_rp,
       lis.berlaku_dari AS berlaku_dari, lis.berlaku_hingga AS berlaku_hingga"""

Q_NILAI_SEJENIS = """// Nilai lisensi pengumuman tempat sejenis (untuk median kalau tempat ini tanpa lisensi)
MATCH (:Pengguna {jenis: $jenis})-[:MEMEGANG]->(lis:Lisensi {jenis: 'pengumuman'})
WHERE lis.status <> 'dicabut'
RETURN lis.nilai_rp AS nilai"""

Q_DIPUTAR = """// 1) Rekaman yang diputar tempat itu pada bulan tersebut
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, r.jenis AS jenis, sum(m.jumlah) AS jumlah
ORDER BY jumlah DESC, judul"""

Q_SAMPEL = """// 2) Rekaman yang disampling (untuk rekaman jenis sampling)
MATCH (r:Rekaman)-[:SAMPLING_DARI]->(asal:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, asal.rekaman_id AS asal_id"""

Q_LAGU = """// 3) Lagu yang direkam tiap rekaman
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, l.lagu_id AS lagu_id, l.judul AS judul, l.status_hak AS status_hak"""

Q_PENCIPTA = """// 4) Pencipta tiap lagu + LMK hak ciptanya
MATCH (c:Musisi)-[k:MENCIPTAKAN]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids
OPTIONAL MATCH (c)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_cipta'})
RETURN l.lagu_id AS lagu_id, c.musisi_id AS pihak_id, c.nama AS nama, k.porsi AS porsi, lmk.nama AS lmk"""

Q_PENERBIT = """// 5) Penerbit tiap lagu (hanya dicatat sebagai pengelola)
MATCH (p:Penerbit)-[:MENERBITKAN]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids
RETURN l.lagu_id AS lagu_id, p.nama AS nama"""

Q_PELAKU = """// 6) Pelaku tiap rekaman + LMK pelaku
MATCH (x:Musisi)-[:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (x)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_terkait_pelaku'})
RETURN r.rekaman_id AS rekaman_id, x.musisi_id AS pihak_id, x.nama AS nama, x.tipe AS tipe, lmk.nama AS lmk"""

Q_PRODUSER = """// 7) Label tiap rekaman + LMK produser
MATCH (lb:Label)-[:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (lb)-[:ANGGOTA]->(lmk:LMK {jenis: 'hak_terkait_produser'})
RETURN r.rekaman_id AS rekaman_id, lb.label_id AS pihak_id, lb.nama AS nama, lmk.nama AS lmk"""

Q_LISENSI_AKTIF = """// 8) Rekaman cover/sampling yang punya lisensi aktif dengan jenis yang sama
MATCH (lis:Lisensi {status: 'aktif'})-[:MENGIZINKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids AND lis.jenis = r.jenis
RETURN DISTINCT r.rekaman_id AS rekaman_id"""

CYPHER_ESTIMASI = [Q_LISENSI_PENGUMUMAN, Q_DIPUTAR, Q_SAMPEL, Q_LAGU, Q_PENCIPTA, Q_PENERBIT, Q_PELAKU, Q_PRODUSER,
                   Q_LISENSI_AKTIF]


def _ambil_rekaman(pengguna_id: str, bulan: str) -> list[dict]:
    """Rangkai hasil query-query kecil menjadi daftar rekaman untuk bagi_royalti()."""
    from .db import baca
    from .kueri import kelompokkan

    diputar = baca(Q_DIPUTAR, pengguna_id=pengguna_id, bulan=bulan)
    ids = [r["rekaman_id"] for r in diputar]
    sampel = {b["rekaman_id"]: b["asal_id"] for b in baca(Q_SAMPEL, ids=ids)}
    semua_ids = list(dict.fromkeys(ids + list(sampel.values())))      # rekaman diputar + master yang disampling

    lagu_rek = {b["rekaman_id"]: b for b in baca(Q_LAGU, ids=semua_ids)}
    lagu_ids = list({b["lagu_id"] for b in lagu_rek.values()})
    pencipta = kelompokkan(baca(Q_PENCIPTA, lagu_ids=lagu_ids), "lagu_id")
    penerbit = kelompokkan(baca(Q_PENERBIT, lagu_ids=lagu_ids), "lagu_id")
    pelaku = kelompokkan(baca(Q_PELAKU, ids=semua_ids))
    produser = kelompokkan(baca(Q_PRODUSER, ids=semua_ids))
    berlisensi = {b["rekaman_id"] for b in baca(Q_LISENSI_AKTIF, ids=ids)}

    def lagu_dari(rid):
        b = lagu_rek.get(rid)
        if not b:
            return None
        return {"lagu_id": b["lagu_id"], "judul": b["judul"], "status_hak": b["status_hak"],
                "pencipta": [{k: x[k] for k in ("pihak_id", "nama", "porsi", "lmk")} for x in pencipta.get(b["lagu_id"], [])],
                "penerbit": [{"nama": x["nama"]} for x in penerbit.get(b["lagu_id"], [])]}

    def pelaku_dari(rid):
        return [{"pihak_id": x["pihak_id"], "nama": x["nama"], "tipe": x["tipe"] or "Person", "lmk": x["lmk"]}
                for x in pelaku.get(rid, [])]

    def label_dari(rid):
        return [{"pihak_id": x["pihak_id"], "nama": x["nama"], "lmk": x["lmk"]} for x in produser.get(rid, [])]

    hasil = []
    for r in diputar:
        rid = r["rekaman_id"]
        asal = sampel.get(rid)
        hasil.append({
            **r,
            "lisensi_aktif": rid in berlisensi,
            "lagu": lagu_dari(rid),
            "pelaku": pelaku_dari(rid),
            "label": label_dari(rid),
            "sampel": {"rekaman_id": asal, "lagu": lagu_dari(asal), "pelaku": pelaku_dari(asal),
                       "label": label_dari(asal)} if asal else None,
        })
    return hasil


def estimasi(pengguna_id: str, bulan: str) -> dict | None:
    """Estimasi royalti satu tempat usaha untuk satu bulan (YYYY-MM). None kalau pengguna tidak ada."""
    from .db import baca, satu

    pengguna = satu(Q_PENGGUNA, pengguna_id=pengguna_id)
    if not pengguna:
        return None
    lisensi = baca(Q_LISENSI_PENGUMUMAN, pengguna_id=pengguna_id)
    nilai = [b["nilai"] for b in baca(Q_NILAI_SEJENIS, jenis=pengguna["jenis"])]
    dana = tentukan_dana(lisensi, bulan, nilai)
    rekaman = _ambil_rekaman(pengguna_id, bulan)
    lmkn = satu("MATCH (k:LMK {jenis: 'nasional'}) RETURN k.nama AS nama")
    hasil = bagi_royalti(dana["dana_rp"], rekaman, (lmkn or {}).get("nama") or NAMA_LMKN_BAWAAN)
    rinci_jenis = defaultdict(int)
    for r in rekaman:
        rinci_jenis[r["jenis"]] += 1
    return {
        "pengguna": pengguna,
        "bulan": bulan,
        "ringkasan": {
            "dana_rp": round(dana["dana_rp"]),
            "status_dana": dana["status_dana"],
            "dasar_dana": dana["dasar_dana"],
            "total_putar": hasil["total_putar"],
            "jumlah_rekaman": hasil["jumlah_rekaman"],
            "rekaman_per_jenis": dict(rinci_jenis),
            "rekaman_lagu_ebt": sum(1 for r in rekaman if (r.get("lagu") or {}).get("status_hak") == EBT),
            "hak_cipta_rp": hasil["hak_cipta_rp"],
            "hak_terkait_rp": hasil["hak_terkait_rp"],
            "jumlah_pelanggaran": len(hasil["pelanggaran"]),
        },
        "per_lmk": hasil["per_lmk"],
        "penerima": hasil["penerima"],
        "pelanggaran": hasil["pelanggaran"],
        "cypher": CYPHER_ESTIMASI,
    }
