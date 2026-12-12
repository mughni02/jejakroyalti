"""Smoke test semua endpoint + uji bolak-balik tulis → baca → hapus (butuh Neo4j, tanpa LLM)."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import butuh_neo4j

pytestmark = butuh_neo4j


@pytest.fixture(scope="module")
def k():
    with TestClient(app) as c:
        yield c


def _id_lagu(k, judul):
    return next(l["lagu_id"] for l in k.get("/api/lagu", params={"cari": judul, "limit": 50}).json() if l["judul"] == judul)


def test_kesehatan(k):
    h = k.get("/api/kesehatan").json()
    assert h["status"] == "ok" and h["neo4j"]["terhubung"] and h["neo4j"]["gds_versi"]
    assert h["jumlah_node"]["Lagu"] >= 94


@pytest.mark.parametrize("jalur", [
    "/api/lagu", "/api/musisi?cari=dewa", "/api/label", "/api/lmk", "/api/rekaman?cari=bengawan", "/api/pengguna",
    "/api/lisensi?cari=LP", "/api/statistik/ringkasan", "/api/statistik/cover-terbanyak", "/api/statistik/pemutaran",
    "/api/statistik/lisensi-bermasalah", "/api/analitik/pagerank", "/api/analitik/betweenness", "/api/analitik/komunitas",
    "/api/pengguna/PG-005", "/api/pengguna/PG-005/royalti?bulan=2026-11",
])
def test_get_ok(k, jalur):
    r = k.get(jalur)
    assert r.status_code == 200, r.text
    assert r.json()


def test_lagu_bengawan_solo(k):
    lid = _id_lagu(k, "Bengawan Solo")
    t = k.get(f"/api/lagu/{lid}/turunan").json()
    assert t["ringkasan"] == {"jumlah_rekaman": 10, "asli": 1, "cover": 9, "sampling": 0, "generasi_terdalam": 3,
                              "tanpa_lisensi_aktif": 1}
    assert len(t["elements"]["nodes"]) == 11
    hak = k.get(f"/api/lagu/{lid}/pemegang-hak").json()["pemegang"]
    gesang = next(p for p in hak if p["nama"] == "Gesang Martohartono" and p["peran"] == "pencipta")
    assert gesang["jenis_hak"] == "hak_cipta"
    assert k.get(f"/api/lagu/{lid}").json()["pencipta"][0]["nama"] == "Gesang Martohartono"


def test_royalti_q2_sesuai_rancangan(k):
    h = k.get("/api/pengguna/PG-005/royalti", params={"bulan": "2026-11"}).json()
    r = h["ringkasan"]
    assert (r["dana_rp"], r["status_dana"], r["total_putar"], r["jumlah_rekaman"]) == (275000, "tersalurkan", 489, 41)
    assert r["rekaman_per_jenis"] == {"cover": 33, "asli": 5, "sampling": 3} and r["rekaman_lagu_ebt"] == 4


def test_jalur(k):
    label = next(l for l in k.get("/api/label").json() if l["nama"] == "Rekam Teduh Records")
    dhani = next(m for m in k.get("/api/musisi", params={"cari": "Ahmad Dhani"}).json() if m["nama"] == "Ahmad Dhani")
    h = k.get("/api/jalur", params={"dari": label["label_id"], "ke": dhani["musisi_id"]}).json()
    assert h["ditemukan"] and h["panjang"] == 5
    assert h["elements"]["nodes"][0]["tanda"] == "asal" and h["elements"]["nodes"][-1]["tanda"] == "tujuan"


def test_galat_umum(k):
    assert k.get("/api/lagu/tidak-ada").status_code == 404
    assert k.get("/api/pengguna/PG-005/royalti", params={"bulan": "2026-13"}).status_code == 422
    assert k.post("/api/tanya", json={"pertanyaan": "halo apa kabar", "model": "model/lain"}).status_code == 422


def test_tulis_baca_hapus(k):
    lid = _id_lagu(k, "Bengawan Solo")
    asal = next(r for r in k.get(f"/api/lagu/{lid}/turunan").json()["rekaman"] if r["jenis"] == "asli")
    musisi = k.get("/api/musisi", params={"cari": "Fikri Harahap"}).json()[0]

    # 1) tambah cover → muncul di turunan sebagai pelanggaran (belum berlisensi)
    r = k.post("/api/rekaman", json={"judul": "Bengawan Solo (Uji Otomatis)", "lagu_id": lid,
                                     "asal_rekaman_id": asal["rekaman_id"], "pelaku_ids": [musisi["musisi_id"]]})
    assert r.status_code == 201, r.text
    rid = r.json()["data"]["rekaman_id"]
    lis = None
    try:
        assert rid.startswith("UI-REK-") and "CREATE" in " ".join(r.json()["cypher"])
        baru = next(x for x in k.get(f"/api/lagu/{lid}/turunan").json()["rekaman"] if x["rekaman_id"] == rid)
        assert baru["generasi"] == 1 and baru["status_lisensi"] == "tanpa_lisensi"

        # 2) catat pemutaran (MERGE dua kali → dijumlahkan)
        for _ in range(2):
            p = k.post("/api/pemutaran", json={"pengguna_id": "PG-005", "rekaman_id": rid, "bulan": "2026-11", "jumlah": 4})
            assert p.status_code == 201
        assert p.json()["data"]["jumlah"] == 8

        # 3) lisensi cover → status aktif; lalu ubah jadi dicabut
        l = k.post("/api/lisensi", json={"jenis": "cover", "pemegang_tipe": "Musisi", "pemegang_id": musisi["musisi_id"],
                                         "rekaman_id": rid, "lmk_id": "LMK-01", "berlaku_dari": "2026-12-01",
                                         "berlaku_hingga": "2027-11-30", "nilai_rp": 1500000})
        assert l.status_code == 201, l.text
        lis = l.json()["data"]
        assert next(x for x in k.get(f"/api/lagu/{lid}/turunan").json()["rekaman"] if x["rekaman_id"] == rid)["status_lisensi"] == "aktif"
        assert k.patch(f"/api/lisensi/{lis['lisensi_id']}", json={"status": "dicabut"}).json()["data"]["status"] == "dicabut"

        # 4) daftar input UI lalu hapus semuanya
        ui = k.get("/api/kelola/input-ui").json()
        assert any(x["rekaman_id"] == rid for x in ui["rekaman"]) and any(x["rekaman_id"] == rid for x in ui["pemutaran"])
        assert k.delete("/api/pemutaran", params={"pengguna_id": "PG-005", "rekaman_id": rid, "bulan": "2026-11"}).status_code == 200
        assert k.delete(f"/api/lisensi/{lis['lisensi_id']}").status_code == 200
        assert k.delete(f"/api/rekaman/{rid}").status_code == 200
        assert all(x["rekaman_id"] != rid for x in k.get(f"/api/lagu/{lid}/turunan").json()["rekaman"])

        # data asli tidak boleh dihapus
        assert k.delete(f"/api/rekaman/{asal['rekaman_id']}").status_code == 403
    finally:
        # bersihkan data uji walaupun ada assert yang gagal di tengah (supaya tidak mengotori database)
        if lis:
            k.delete(f"/api/lisensi/{lis['lisensi_id']}")
        k.delete(f"/api/rekaman/{rid}")
