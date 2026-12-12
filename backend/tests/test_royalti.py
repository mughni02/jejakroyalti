"""Tes model royalti dengan contoh kecil yang dihitung manual (tanpa Neo4j)."""
import pytest

from app.royalti import DITAHAN, bagi_royalti, tentukan_dana

P = {"pihak_id": "P", "nama": "Pencipta P", "porsi": 1.0, "lmk": "LMK Cipta"}
Q = {"pihak_id": "Q", "nama": "Pencipta Q", "porsi": 0.5, "lmk": "LMK Cipta"}
R = {"pihak_id": "R", "nama": "Pencipta R", "porsi": 0.5, "lmk": None}
M1 = {"pihak_id": "M1", "nama": "Penyanyi M1", "tipe": "Person", "lmk": "LMK Pelaku"}
M2 = {"pihak_id": "M2", "nama": "Penyanyi M2", "tipe": "Person", "lmk": None}
M3 = {"pihak_id": "M3", "nama": "Grup M3", "tipe": "Group", "lmk": "LMK Pelaku"}
LB1 = {"pihak_id": "LB1", "nama": "Label 1", "lmk": "LMK Produser"}
LB2 = {"pihak_id": "LB2", "nama": "Label 2", "lmk": "LMK Produser"}
LAGU_L = {"lagu_id": "L", "judul": "Lagu L", "status_hak": "berpencipta", "pencipta": [P], "penerbit": []}
LAGU_L2 = {"lagu_id": "L2", "judul": "Lagu L2", "status_hak": "berpencipta", "pencipta": [Q, R], "penerbit": []}
LAGU_EBT = {"lagu_id": "D", "judul": "Lagu Daerah", "status_hak": "ekspresi_budaya_tradisional", "pencipta": [], "penerbit": []}


def nominal(hasil, pihak_id, peran):
    return next(p["nominal_rp"] for p in hasil["penerima"] if p["pihak_id"] == pihak_id and p["peran"] == peran)


def baris(hasil, pihak_id, peran):
    return next(p for p in hasil["penerima"] if p["pihak_id"] == pihak_id and p["peran"] == peran)


def test_asli_dan_cover_tanpa_label_dan_bukan_anggota():
    # dana 120.000: asli A diputar 3x (90.000), cover C 1x (30.000) tanpa lisensi
    rek = [
        {"rekaman_id": "A", "judul": "A", "jenis": "asli", "jumlah": 3, "lisensi_aktif": False,
         "lagu": LAGU_L, "pelaku": [M1], "label": [LB1], "sampel": None},
        {"rekaman_id": "C", "judul": "C", "jenis": "cover", "jumlah": 1, "lisensi_aktif": False,
         "lagu": LAGU_L, "pelaku": [M2], "label": [], "sampel": None},
    ]
    h = bagi_royalti(120_000, rek)
    assert nominal(h, "P", "pencipta") == 60_000          # 50% dari semua, cover tetap ke pencipta asli
    assert nominal(h, "M1", "pelaku") == 22_500          # 45.000 × 50%
    assert nominal(h, "LB1", "produser") == 22_500
    assert nominal(h, "M2", "pelaku") == 15_000          # tanpa label → 100% hak terkait ke pelaku
    assert baris(h, "M2", "pelaku")["lmk"] == DITAHAN    # bukan anggota LMK
    assert len(h["pelanggaran"]) == 1 and h["pelanggaran"][0]["masalah"] == "cover tanpa lisensi aktif"
    assert h["hak_cipta_rp"] == 60_000 and h["hak_terkait_rp"] == 60_000


def test_sampling_70_30_dan_80_20():
    rek = [{
        "rekaman_id": "S", "judul": "S", "jenis": "sampling", "jumlah": 10, "lisensi_aktif": True,
        "lagu": LAGU_L2, "pelaku": [M3], "label": [LB2],
        "sampel": {"lagu": LAGU_L, "pelaku": [M1], "label": [LB1]},
    }]
    h = bagi_royalti(100_000, rek)
    assert nominal(h, "Q", "pencipta") == 17_500         # 50.000 × 70% × 50%
    assert nominal(h, "R", "pencipta") == 17_500
    assert baris(h, "R", "pencipta")["lmk"] == DITAHAN
    assert nominal(h, "P", "pencipta") == 15_000         # 50.000 × 30%
    assert nominal(h, "M3", "pelaku") == 20_000          # 50.000 × 80% × 50% (grup = 1 penerima)
    assert nominal(h, "LB2", "produser") == 20_000
    assert nominal(h, "M1", "pelaku") == 5_000           # 50.000 × 20% × 50%
    assert nominal(h, "LB1", "produser") == 5_000
    assert h["pelanggaran"] == []


def test_lagu_daerah_ebt_ke_negara_tanpa_pelanggaran():
    rek = [{"rekaman_id": "V", "judul": "V", "jenis": "cover", "jumlah": 1, "lisensi_aktif": False,
            "lagu": LAGU_EBT, "pelaku": [M1], "label": [LB1], "sampel": None}]
    h = bagi_royalti(12_000, rek, nama_lmkn="LMKN (simulasi)")
    negara = baris(h, "NEGARA", "pencipta")
    assert negara["nominal_rp"] == 6_000 and negara["lmk"] == "LMKN (simulasi)"
    assert nominal(h, "M1", "pelaku") == 3_000
    assert nominal(h, "LB1", "produser") == 3_000
    assert h["pelanggaran"] == []                        # cover lagu EBT tidak butuh lisensi pencipta


def test_tanpa_pemutaran_tidak_ada_penerima():
    assert bagi_royalti(100_000, [])["penerima"] == []


LIS = {"no_lisensi": "LP/1", "status": "aktif", "nilai_rp": 3_600_000,
       "berlaku_dari": "2026-01-01", "berlaku_hingga": "2026-12-31"}


def test_dana_lisensi_berlaku_tersalurkan():
    d = tentukan_dana([LIS], "2026-11", [])
    assert d["status_dana"] == "tersalurkan" and d["dana_rp"] == pytest.approx(300_000)


def test_dana_lisensi_kedaluwarsa_terutang():
    lama = {**LIS, "status": "kedaluwarsa", "berlaku_hingga": "2026-09-30"}
    d = tentukan_dana([lama], "2026-11", [])
    assert d["status_dana"] == "terutang" and d["dana_rp"] == pytest.approx(300_000)


def test_dana_lisensi_dicabut_terutang():
    d = tentukan_dana([{**LIS, "status": "dicabut"}], "2026-11", [])
    assert d["status_dana"] == "terutang"


def test_dana_tanpa_lisensi_pakai_median_sejenis():
    d = tentukan_dana([], "2026-11", [2_400_000, 3_600_000, 6_000_000])
    assert d["status_dana"] == "potensi" and d["dana_rp"] == pytest.approx(300_000)
