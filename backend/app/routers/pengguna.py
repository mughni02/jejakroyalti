"""Pengguna (tempat usaha): cari, detail, dan estimasi royalti per bulan."""
import re

from fastapi import APIRouter, HTTPException, Query

from .. import royalti
from ..config import pengaturan
from ..db import baca, satu

router = APIRouter(tags=["pengguna"])


@router.get("/pengguna")
def daftar_pengguna(cari: str = "", limit: int = Query(20, ge=1, le=500)):
    return baca(
        """MATCH (p:Pengguna) WHERE $cari = '' OR toLower(p.nama) CONTAINS toLower($cari)
RETURN p.pengguna_id AS pengguna_id, p.nama AS nama, p.jenis AS jenis, p.kecamatan AS kecamatan, p.kota AS kota
ORDER BY p.nama LIMIT $limit""",
        cari=cari.strip(), limit=limit,
    )


@router.get("/pengguna/{pengguna_id}")
def detail_pengguna(pengguna_id: str):
    h = satu(
        """MATCH (p:Pengguna {pengguna_id: $pengguna_id})
CALL (p) {
  OPTIONAL MATCH (p)-[:MEMEGANG]->(l:Lisensi)
  WITH l WHERE l IS NOT NULL
  RETURN collect(l {.lisensi_id, .no_lisensi, .jenis, .status, .berlaku_dari, .berlaku_hingga, .nilai_rp}) AS lisensi
}
CALL (p) {
  OPTIONAL MATCH (p)-[m:MEMUTAR]->(:Rekaman)
  WITH m.bulan AS bulan, sum(m.jumlah) AS jumlah WHERE bulan IS NOT NULL
  RETURN collect({bulan: bulan, jumlah: jumlah}) AS putar_per_bulan
}
RETURN p {.*} AS pengguna, lisensi, putar_per_bulan""",
        pengguna_id=pengguna_id,
    )
    if not h:
        raise HTTPException(404, "Tempat usaha tidak ditemukan.")
    return {**h["pengguna"], "lisensi": h["lisensi"], "putar_per_bulan": sorted(h["putar_per_bulan"], key=lambda x: x["bulan"])}


@router.get("/pengguna/{pengguna_id}/royalti")
def royalti_pengguna(pengguna_id: str, bulan: str | None = None):
    bulan = bulan or pengaturan.bulan_acuan
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", bulan):
        raise HTTPException(422, "Format bulan harus YYYY-MM, mis. 2026-11.")
    h = royalti.estimasi(pengguna_id, bulan)
    if h is None:
        raise HTTPException(404, "Tempat usaha tidak ditemukan.")
    return h
