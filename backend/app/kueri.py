"""Query kecil yang dipakai ulang oleh beberapa endpoint.

Gaya penulisan mengikuti materi praktikum: satu query = satu pola MATCH → WHERE → RETURN.
Daripada satu query besar dengan subquery, data tambahan diambil per bagian lalu digabung di Python:
    ids = daftar rekaman_id  →  penyanyi, label, lisensi, jumlah putar untuk ids itu.
"""
from collections import defaultdict

from .db import baca

Q_PENYANYI = """// Penyanyi (pelaku) tiap rekaman
MATCH (m:Musisi)-[:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, m.nama AS nama"""

Q_LABEL = """// Label yang merilis tiap rekaman
MATCH (lb:Label)-[:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, lb.nama AS nama"""

Q_LISENSI = """// Lisensi cover/sampling tiap rekaman (jenis lisensi harus sama dengan jenis rekaman)
MATCH (lis:Lisensi)-[:MENGIZINKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids AND lis.jenis = r.jenis
RETURN r.rekaman_id AS rekaman_id, lis.status AS status, lis.no_lisensi AS no_lisensi"""

Q_PUTAR_TOTAL = """// Jumlah putar semua bulan
MATCH (:Pengguna)-[m:MEMUTAR]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, sum(m.jumlah) AS jumlah"""

Q_PUTAR_BULAN = """// Jumlah putar pada bulan acuan saja
MATCH (:Pengguna)-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, sum(m.jumlah) AS jumlah"""

BERMASALAH = {"tanpa_lisensi", "kedaluwarsa", "dicabut"}


def kelompokkan(baris: list[dict], kunci: str = "rekaman_id") -> dict[str, list[dict]]:
    hasil = defaultdict(list)
    for b in baris:
        hasil[b[kunci]].append(b)
    return hasil


def info_rekaman(ids: list[str], bulan: str) -> dict:
    """Penyanyi, label, lisensi, dan jumlah putar untuk sekumpulan rekaman."""
    ids = list(dict.fromkeys(ids))
    if not ids:
        return {"penyanyi": {}, "label": {}, "lisensi": {}, "putar_total": {}, "putar_bulan": {}}
    return {
        "penyanyi": {k: [x["nama"] for x in v] for k, v in kelompokkan(baca(Q_PENYANYI, ids=ids)).items()},
        "label": {k: [x["nama"] for x in v] for k, v in kelompokkan(baca(Q_LABEL, ids=ids)).items()},
        "lisensi": kelompokkan(baca(Q_LISENSI, ids=ids)),
        "putar_total": {b["rekaman_id"]: b["jumlah"] for b in baca(Q_PUTAR_TOTAL, ids=ids)},
        "putar_bulan": {b["rekaman_id"]: b["jumlah"] for b in baca(Q_PUTAR_BULAN, ids=ids, bulan=bulan)},
    }


CYPHER_INFO_REKAMAN = [Q_PENYANYI, Q_LABEL, Q_LISENSI, Q_PUTAR_TOTAL, Q_PUTAR_BULAN]


def status_lisensi(jenis: str, status_hak: str | None, lisensi: list[dict]) -> tuple[str, str | None]:
    """Status lisensi sebuah rekaman (RANCANGAN §3).

    - Rekaman asli, atau lagu ekspresi budaya tradisional → 'tidak_perlu'.
    - Ada lisensi aktif → 'aktif'. Ada lisensi tapi tidak aktif → status lisensi itu. Tidak ada → 'tanpa_lisensi'.
    """
    if jenis == "asli" or status_hak == "ekspresi_budaya_tradisional":
        return "tidak_perlu", None
    aktif = next((l for l in lisensi if l["status"] == "aktif"), None)
    if aktif:
        return "aktif", aktif["no_lisensi"]
    if lisensi:
        return lisensi[-1]["status"], lisensi[-1]["no_lisensi"]
    return "tanpa_lisensi", None
