"""Kesehatan sistem dan daftar untuk dropdown/autocomplete."""
from fastapi import APIRouter, Query

from ..config import pengaturan
from ..db import baca, driver

router = APIRouter(tags=["umum"])


@router.get("/kesehatan")
def kesehatan():
    hasil = {
        "status": "ok",
        "neo4j": {"terhubung": False, "versi": None, "gds_versi": None, "apoc_versi": None},
        "jumlah_node": {},
        "llm": {
            "siap": pengaturan.llm_siap,
            "model_utama": pengaturan.llm_model,
            "model_pembanding": pengaturan.llm_model_pembanding,
        },
        "mock": False,
    }
    try:
        driver().verify_connectivity()
        hasil["neo4j"]["terhubung"] = True
        hasil["neo4j"]["versi"] = baca("CALL dbms.components() YIELD versions RETURN versions[0] AS v")[0]["v"]
        for kunci, q in (("gds_versi", "RETURN gds.version() AS v"), ("apoc_versi", "RETURN apoc.version() AS v")):
            try:
                hasil["neo4j"][kunci] = baca(q)[0]["v"]
            except Exception:
                pass
        hasil["jumlah_node"] = {
            b["label"]: b["n"] for b in baca("MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label")
        }
    except Exception as e:
        hasil["status"] = "gangguan"
        hasil["pesan"] = f"Neo4j tidak bisa dihubungi: {type(e).__name__}"
    return hasil


@router.get("/musisi")
def daftar_musisi(cari: str = "", limit: int = Query(20, ge=1, le=500)):
    return baca(
        """MATCH (m:Musisi) WHERE $cari = '' OR toLower(m.nama) CONTAINS toLower($cari)
RETURN m.musisi_id AS musisi_id, m.nama AS nama, m.tipe AS tipe
ORDER BY CASE WHEN toLower(m.nama) STARTS WITH toLower($cari) THEN 0 ELSE 1 END, m.nama LIMIT $limit""",
        cari=cari.strip(), limit=limit,
    )


@router.get("/label")
def daftar_label():
    return baca("MATCH (l:Label) RETURN l.label_id AS label_id, l.nama AS nama ORDER BY l.nama")


@router.get("/lmk")
def daftar_lmk():
    return baca("MATCH (k:LMK) RETURN k.lmk_id AS lmk_id, k.nama AS nama, k.jenis AS jenis ORDER BY k.lmk_id")


@router.get("/rekaman")
def daftar_rekaman(cari: str = "", jenis: str = "", limit: int = Query(20, ge=1, le=500)):
    return baca(
        """MATCH (r:Rekaman)
WHERE ($jenis = '' OR r.jenis = $jenis)
  AND ($cari = '' OR toLower(r.judul) CONTAINS toLower($cari)
       OR EXISTS { MATCH (m:Musisi)-[:MEMBAWAKAN]->(r) WHERE toLower(m.nama) CONTAINS toLower($cari) })
OPTIONAL MATCH (r)-[:MEREKAM]->(l:Lagu)
CALL (r) { OPTIONAL MATCH (m:Musisi)-[:MEMBAWAKAN]->(r) RETURN collect(m.nama) AS pelaku }
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, r.jenis AS jenis, r.tahun AS tahun,
       l.lagu_id AS lagu_id, l.judul AS lagu_judul, pelaku
ORDER BY r.judul LIMIT $limit""",
        cari=cari.strip(), jenis=jenis, limit=limit,
    )


@router.get("/lisensi")
def daftar_lisensi(cari: str = "", jenis: str = "", status: str = "", limit: int = Query(30, ge=1, le=500)):
    return baca(
        """MATCH (lis:Lisensi)
WHERE ($jenis = '' OR lis.jenis = $jenis) AND ($status = '' OR lis.status = $status)
OPTIONAL MATCH (p)-[:MEMEGANG]->(lis)
OPTIONAL MATCH (lis)-[:MENGIZINKAN]->(r:Rekaman)
OPTIONAL MATCH (lis)-[:ATAS]->(l:Lagu)
WITH lis, head(collect(coalesce(p.nama, p.judul))) AS pemegang,
     coalesce(head(collect(r.judul)), head(collect(l.judul)),
              CASE WHEN lis.jenis = 'pengumuman' THEN 'Lisensi pengumuman (blanket)' END) AS objek
WHERE $cari = '' OR toLower(lis.no_lisensi) CONTAINS toLower($cari)
   OR toLower(coalesce(pemegang, '')) CONTAINS toLower($cari) OR toLower(coalesce(objek, '')) CONTAINS toLower($cari)
RETURN lis.lisensi_id AS lisensi_id, lis.no_lisensi AS no_lisensi, lis.jenis AS jenis, lis.status AS status,
       lis.berlaku_dari AS berlaku_dari, lis.berlaku_hingga AS berlaku_hingga, lis.nilai_rp AS nilai_rp,
       pemegang, objek, lis.sumber AS sumber
ORDER BY lis.no_lisensi LIMIT $limit""",
        cari=cari.strip(), jenis=jenis, status=status, limit=limit,
    )
