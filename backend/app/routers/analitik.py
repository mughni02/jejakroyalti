"""Hasil GDS (dibaca dari properti node) dan hitung ulang GDS."""
import time

from fastapi import APIRouter, Query

from .. import seed
from ..config import pengaturan
from ..db import baca

router = APIRouter(prefix="/analitik", tags=["analitik"])

_PERINGKAT = """MATCH (m:Musisi)
RETURN m.musisi_id AS musisi_id, m.nama AS nama, m.tipe AS tipe, m.{prop} AS nilai,
       CASE WHEN m.komunitas > 0 THEN m.komunitas END AS komunitas, m.komunitas_genre AS komunitas_genre
ORDER BY nilai DESC, nama LIMIT $limit"""


@router.get("/pagerank")
def pagerank(limit: int = Query(20, ge=1, le=500)):
    return baca(_PERINGKAT.replace("{prop}", "pagerank"), limit=limit)


@router.get("/betweenness")
def betweenness(limit: int = Query(20, ge=1, le=500)):
    return baca(_PERINGKAT.replace("{prop}", "betweenness"), limit=limit)


@router.get("/komunitas")
def komunitas():
    return baca(
        """MATCH (m:Musisi) WHERE m.komunitas > 0
WITH m.komunitas AS komunitas, m.komunitas_genre AS genre, m
ORDER BY m.pagerank DESC
WITH komunitas, genre, count(m) AS jumlah_anggota, collect(m {.musisi_id, .nama, .pagerank}) AS semua
RETURN komunitas, genre, jumlah_anggota, semua[0..8] AS anggota
ORDER BY jumlah_anggota DESC, komunitas"""
    )


@router.post("/hitung-ulang")
def hitung_ulang():
    mulai = time.time()
    seed.hitung_gds()
    teks = (pengaturan.cypher_dir / seed.FILE_GDS).read_text(encoding="utf-8")
    return {
        "pesan": "PageRank, Louvain, dan Betweenness dihitung ulang dan ditulis ke node Musisi.",
        "durasi_detik": round(time.time() - mulai, 2),
        "cypher": teks,
    }
