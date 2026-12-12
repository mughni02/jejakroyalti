"""Statistik (agregasi): ringkasan, cover terbanyak, pemutaran per jenis tempat, lisensi bermasalah."""
from fastapi import APIRouter, Query

from ..config import pengaturan
from ..db import baca, satu
from ..kueri import info_rekaman

router = APIRouter(prefix="/statistik", tags=["statistik"])

CYPHER_RINGKASAN = [
    """// Jumlah node per label
MATCH (n)
RETURN labels(n)[0] AS label, count(n) AS jumlah""",
    """// Total putar per bulan
MATCH ()-[m:MEMUTAR]->()
RETURN m.bulan AS bulan, sum(m.jumlah) AS jumlah
ORDER BY bulan""",
    """// Jumlah lisensi per jenis dan status
MATCH (lis:Lisensi)
RETURN lis.jenis AS jenis, lis.status AS status, count(lis) AS jumlah
ORDER BY jenis, status""",
]


@router.get("/ringkasan")
def ringkasan():
    node = {b["label"]: b["jumlah"] for b in baca(CYPHER_RINGKASAN[0])}
    per_bulan = baca(CYPHER_RINGKASAN[1])
    return {
        "node": node,
        "total_relasi": satu("MATCH ()-[r]->() RETURN count(r) AS n")["n"],
        "total_putar": sum(b["jumlah"] for b in per_bulan),
        "putar_per_bulan": per_bulan,
        "lisensi_per_status": baca(CYPHER_RINGKASAN[2]),
        "sengketa_per_status": baca("""MATCH (s:Sengketa)
RETURN s.status AS status, count(s) AS jumlah
ORDER BY jumlah DESC"""),
        "cypher": CYPHER_RINGKASAN,
    }


Q_COVER_TERBANYAK = """// Lagu dengan cover terbanyak (agregasi)
MATCH (r:Rekaman {jenis: 'cover'})-[:MEREKAM]->(l:Lagu)
RETURN l.lagu_id AS lagu_id, l.judul AS judul, l.status_hak AS status_hak, count(r) AS jumlah_cover
ORDER BY jumlah_cover DESC, judul
LIMIT $limit"""

Q_GENERASI = """// Generasi terdalam: panjang rantai COVER_DARI dari cover ke rekaman akar (variable-length)
MATCH (akar:Rekaman)-[:MEREKAM]->(l:Lagu)
WHERE l.lagu_id IN $lagu_ids AND NOT (akar)-[:COVER_DARI]->()
MATCH path = (c:Rekaman)-[:COVER_DARI*0..5]->(akar)
RETURN l.lagu_id AS lagu_id, akar.jenis AS jenis_akar, max(length(path)) AS hop"""


@router.get("/cover-terbanyak")
def cover_terbanyak(limit: int = Query(10, ge=1, le=100)):
    lagu = baca(Q_COVER_TERBANYAK, limit=limit)
    generasi = {}
    for b in baca(Q_GENERASI, lagu_ids=[l["lagu_id"] for l in lagu]):
        g = b["hop"] + (0 if b["jenis_akar"] == "asli" else 1)   # akar berupa cover (lagu daerah) = generasi 1
        generasi[b["lagu_id"]] = max(g, generasi.get(b["lagu_id"], 0))
    return [{**l, "generasi_terdalam": generasi.get(l["lagu_id"], 0)} for l in lagu]


@router.get("/pemutaran")
def pemutaran():
    return baca(
        """MATCH (p:Pengguna)-[m:MEMUTAR]->(:Rekaman)
RETURN m.bulan AS bulan, p.jenis AS jenis, sum(m.jumlah) AS jumlah
ORDER BY bulan, jumlah DESC"""
    )


Q_COVER_TANPA_LISENSI = """// Cover lagu berpencipta yang TIDAK punya lisensi cover aktif
MATCH (r:Rekaman {jenis: 'cover'})-[:MEREKAM]->(l:Lagu {status_hak: 'berpencipta'})
WHERE NOT (:Lisensi {jenis: 'cover', status: 'aktif'})-[:MENGIZINKAN]->(r)
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, r.jenis AS jenis, l.judul AS lagu_judul"""

Q_SAMPLING_TANPA_IZIN = """// Sampling dari lagu berpencipta yang TIDAK punya lisensi sampling aktif
MATCH (r:Rekaman {jenis: 'sampling'})-[:SAMPLING_DARI]->(:Rekaman)-[:MEREKAM]->(l:Lagu {status_hak: 'berpencipta'})
WHERE NOT (:Lisensi {jenis: 'sampling', status: 'aktif'})-[:MENGIZINKAN]->(r)
MATCH (r)-[:MEREKAM]->(lagu_baru:Lagu)
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, r.jenis AS jenis, lagu_baru.judul AS lagu_judul"""


@router.get("/lisensi-bermasalah")
def lisensi_bermasalah(limit: int = Query(50, ge=1, le=500)):
    rekaman = baca(Q_COVER_TANPA_LISENSI) + baca(Q_SAMPLING_TANPA_IZIN)
    info = info_rekaman([r["rekaman_id"] for r in rekaman], pengaturan.bulan_acuan)
    hasil = []
    for r in rekaman:
        rid = r["rekaman_id"]
        lisensi = info["lisensi"].get(rid, [])
        hasil.append({
            **r,
            "pelaku": info["penyanyi"].get(rid, []),
            "masalah": lisensi[-1]["status"] if lisensi else "tanpa_lisensi",
            "putar_total": info["putar_total"].get(rid, 0),
            "putar_bulan_ini": info["putar_bulan"].get(rid, 0),
        })
    hasil.sort(key=lambda r: (-r["putar_bulan_ini"], -r["putar_total"], r["judul"]))
    return hasil[:limit]
