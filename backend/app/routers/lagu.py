"""Lagu: cari, detail, pohon turunan (variable-length), dan pemegang hak (multi-hop).

Setiap query ditulis sederhana (satu pola MATCH → RETURN). Data yang berbeda diambil dengan query terpisah,
lalu digabung di Python. Teks query ikut dikirim ke UI (kolom `cypher`) untuk edukasi.
"""
from fastapi import APIRouter, HTTPException, Query

from ..config import pengaturan
from ..db import baca, satu
from ..kueri import BERMASALAH, CYPHER_INFO_REKAMAN, info_rekaman, status_lisensi

router = APIRouter(tags=["lagu"])


@router.get("/lagu")
def daftar_lagu(cari: str = "", limit: int = Query(30, ge=1, le=500)):
    return baca(
        """MATCH (l:Lagu)
WHERE $cari = '' OR toLower(l.judul) CONTAINS toLower($cari)
OPTIONAL MATCH (r:Rekaman)-[:MEREKAM]->(l)
RETURN l.lagu_id AS lagu_id, l.judul AS judul, l.genre AS genre, l.tahun AS tahun, l.kategori AS kategori,
       l.status_hak AS status_hak, count(r) AS jumlah_rekaman,
       count(CASE WHEN r.jenis = 'cover' THEN r END) AS jumlah_cover
ORDER BY judul LIMIT $limit""",
        cari=cari.strip(), limit=limit,
    )


@router.get("/lagu/{lagu_id}")
def detail_lagu(lagu_id: str):
    lagu = satu("MATCH (l:Lagu {lagu_id: $lagu_id}) RETURN l {.*} AS lagu", lagu_id=lagu_id)
    if not lagu:
        raise HTTPException(404, "Lagu tidak ditemukan.")
    daerah = satu(
        """MATCH (l:Lagu {lagu_id: $lagu_id})-[:BERASAL_DARI]->(d:Daerah)
RETURN d.daerah_id AS daerah_id, d.nama AS nama""",
        lagu_id=lagu_id,
    )
    pencipta = baca(
        """MATCH (m:Musisi)-[c:MENCIPTAKAN]->(l:Lagu {lagu_id: $lagu_id})
RETURN m.musisi_id AS musisi_id, m.nama AS nama, c.peran AS peran, c.porsi AS porsi""",
        lagu_id=lagu_id,
    )
    penerbit = baca(
        """MATCH (p:Penerbit)-[:MENERBITKAN]->(l:Lagu {lagu_id: $lagu_id})
RETURN p.penerbit_id AS penerbit_id, p.nama AS nama""",
        lagu_id=lagu_id,
    )
    return {**lagu["lagu"], "daerah": daerah, "pencipta": pencipta, "penerbit": penerbit}


# ---------------------------------------------------------------- pohon turunan (variable-length)
Q_TURUNAN = """// Semua turunan rekaman akar lagu ini: cover, cover dari cover, sampling (variable-length, maks 5 hop).
// Akar = rekaman lagu ini yang tidak meng-cover rekaman lain (rekaman asli, atau versi lagu daerah).
// *0..5: 0 hop = rekaman akar itu sendiri.
MATCH (akar:Rekaman)-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
WHERE NOT (akar)-[:COVER_DARI]->()
MATCH path = (r:Rekaman)-[:COVER_DARI|SAMPLING_DARI*0..5]->(akar)
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, r.jenis AS jenis, r.gaya AS gaya, r.tahun AS tahun,
       akar.jenis AS jenis_akar, length(path) AS hop"""

Q_ASAL = """// Sumber langsung tiap rekaman (1 hop)
MATCH (r:Rekaman)-[:COVER_DARI|SAMPLING_DARI]->(asal:Rekaman)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, asal.rekaman_id AS asal_id, asal.judul AS asal_judul"""

Q_LAGU_REKAMAN = """// Lagu yang direkam tiap rekaman (untuk sampling = lagu baru)
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN r.rekaman_id AS rekaman_id, l.judul AS judul"""


@router.get("/lagu/{lagu_id}/turunan")
def turunan_lagu(lagu_id: str):
    lagu = satu("MATCH (l:Lagu {lagu_id: $lagu_id}) RETURN l.judul AS judul, l.status_hak AS status_hak", lagu_id=lagu_id)
    if not lagu:
        raise HTTPException(404, "Lagu tidak ditemukan.")

    # 1) rekaman + generasinya. Generasi = jumlah hop ke akar; akar yang bukan rekaman asli dihitung generasi 1.
    rekaman = {}
    for b in baca(Q_TURUNAN, lagu_id=lagu_id):
        generasi = b["hop"] + (0 if b["jenis_akar"] == "asli" else 1)
        lama = rekaman.get(b["rekaman_id"])
        if lama is None or generasi < lama["generasi"]:
            rekaman[b["rekaman_id"]] = {**b, "generasi": generasi}
    ids = list(rekaman)

    # 2) detail per rekaman
    asal = {b["rekaman_id"]: b for b in baca(Q_ASAL, ids=ids)}
    lagu_rekaman = {b["rekaman_id"]: b["judul"] for b in baca(Q_LAGU_REKAMAN, ids=ids)}
    info = info_rekaman(ids, pengaturan.bulan_acuan)

    hasil = []
    for rid, r in rekaman.items():
        a = asal.get(rid)
        a_ada = a is not None and a["asal_id"] in rekaman
        status, no = status_lisensi(r["jenis"], lagu["status_hak"], info["lisensi"].get(rid, []))
        hasil.append({
            "rekaman_id": rid, "judul": r["judul"], "jenis": r["jenis"], "gaya": r["gaya"], "tahun": r["tahun"],
            "generasi": r["generasi"],
            "asal_id": a["asal_id"] if a_ada else None,
            "asal_judul": a["asal_judul"] if a_ada else None,
            "lagu_judul": lagu_rekaman.get(rid),
            "pelaku": info["penyanyi"].get(rid, []),
            "label": info["label"].get(rid, []),
            "status_lisensi": status, "no_lisensi": no,
            "putar_total": info["putar_total"].get(rid, 0),
            "putar_bulan_ini": info["putar_bulan"].get(rid, 0),
        })
    hasil.sort(key=lambda r: (r["generasi"], r["judul"]))

    hitung = lambda j: sum(1 for r in hasil if r["jenis"] == j)  # noqa: E731
    ringkasan = {
        "jumlah_rekaman": len(hasil), "asli": hitung("asli"), "cover": hitung("cover"), "sampling": hitung("sampling"),
        "generasi_terdalam": max((r["generasi"] for r in hasil), default=0),
        "tanpa_lisensi_aktif": sum(1 for r in hasil if r["status_lisensi"] in BERMASALAH),
    }

    # 3) elements untuk graf pohon (lihat docs/KONTRAK_API.md)
    nodes = [{"id": lagu_id, "label": "Lagu", "nama": lagu["judul"], "tanda": "akar"}]
    edges = []
    for r in hasil:
        n = {"id": r["rekaman_id"], "label": "Rekaman", "nama": r["judul"], "sub": ", ".join(r["pelaku"]) or None,
             "jenis": r["jenis"], "generasi": r["generasi"], "lisensi": r["status_lisensi"]}
        if r["status_lisensi"] in BERMASALAH:
            n["tanda"] = "pelanggaran"
        nodes.append(n)
        if r["asal_id"]:
            tipe = "SAMPLING_DARI" if r["jenis"] == "sampling" else "COVER_DARI"
            edges.append({"source": r["rekaman_id"], "target": r["asal_id"], "tipe": tipe})
        else:
            edges.append({"source": r["rekaman_id"], "target": lagu_id, "tipe": "MEREKAM"})

    return {"ringkasan": ringkasan, "rekaman": hasil, "elements": {"nodes": nodes, "edges": edges},
            "cypher": [Q_TURUNAN, Q_ASAL, *CYPHER_INFO_REKAMAN]}


# ---------------------------------------------------------------- pemegang hak (multi-hop)
Q_PENCIPTA = """// Hak cipta: pencipta lagu + LMK hak ciptanya
MATCH (m:Musisi)-[c:MENCIPTAKAN]->(l:Lagu {lagu_id: $lagu_id})
OPTIONAL MATCH (m)-[:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN m.musisi_id AS pihak_id, m.nama AS nama, c.peran AS peran, c.porsi AS porsi,
       k.lmk_id AS lmk_id, k.nama AS lmk_nama"""

Q_PENERBIT = """// Penerbit (pengelola hak cipta) + LMK hak ciptanya
MATCH (p:Penerbit)-[:MENERBITKAN]->(l:Lagu {lagu_id: $lagu_id})
OPTIONAL MATCH (p)-[:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN p.penerbit_id AS pihak_id, p.nama AS nama, k.lmk_id AS lmk_id, k.nama AS lmk_nama"""

Q_PELAKU = """// Hak terkait pelaku: penyanyi semua rekaman lagu ini (2 hop) + LMK pelaku
MATCH (m:Musisi)-[:MEMBAWAKAN]->(r:Rekaman)-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
OPTIONAL MATCH (m)-[:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_pelaku'})
RETURN m.musisi_id AS pihak_id, m.nama AS nama, count(r) AS jumlah_rekaman,
       k.lmk_id AS lmk_id, k.nama AS lmk_nama
ORDER BY jumlah_rekaman DESC, nama"""

Q_PRODUSER = """// Hak terkait produser: label semua rekaman lagu ini (2 hop) + LMK produser
MATCH (lb:Label)-[:MERILIS]->(r:Rekaman)-[:MEREKAM]->(l:Lagu {lagu_id: $lagu_id})
OPTIONAL MATCH (lb)-[:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_produser'})
RETURN lb.label_id AS pihak_id, lb.nama AS nama, count(r) AS jumlah_rekaman,
       k.lmk_id AS lmk_id, k.nama AS lmk_nama
ORDER BY jumlah_rekaman DESC, nama"""


def _lmk(b: dict) -> dict | None:
    return {"lmk_id": b["lmk_id"], "nama": b["lmk_nama"]} if b.get("lmk_id") else None


@router.get("/lagu/{lagu_id}/pemegang-hak")
def pemegang_hak(lagu_id: str):
    lagu = satu("MATCH (l:Lagu {lagu_id: $lagu_id}) RETURN l.status_hak AS status_hak", lagu_id=lagu_id)
    if not lagu:
        raise HTTPException(404, "Lagu tidak ditemukan.")
    hasil = []
    if lagu["status_hak"] == "ekspresi_budaya_tradisional":
        lmkn = satu("MATCH (k:LMK {jenis: 'nasional'}) RETURN k.lmk_id AS lmk_id, k.nama AS lmk_nama")
        hasil.append({"pihak_id": "NEGARA", "nama": "Negara (ekspresi budaya tradisional)", "tipe": "Negara",
                      "peran": "pencipta", "jenis_hak": "hak_cipta", "keterangan": "UU 28/2014 Pasal 38 · dikelola LMKN",
                      "jumlah_rekaman": 0, "lmk": _lmk(lmkn or {})})
    for b in baca(Q_PENCIPTA, lagu_id=lagu_id):
        hasil.append({"pihak_id": b["pihak_id"], "nama": b["nama"], "tipe": "Musisi", "peran": "pencipta",
                      "jenis_hak": "hak_cipta", "keterangan": f"{b['peran']} · porsi {round((b['porsi'] or 0) * 100)}%",
                      "jumlah_rekaman": 0, "lmk": _lmk(b)})
    for b in baca(Q_PENERBIT, lagu_id=lagu_id):
        hasil.append({"pihak_id": b["pihak_id"], "nama": b["nama"], "tipe": "Penerbit", "peran": "penerbit",
                      "jenis_hak": "hak_cipta", "keterangan": "pengelola hak cipta", "jumlah_rekaman": 0, "lmk": _lmk(b)})
    for q, tipe, peran, kata in ((Q_PELAKU, "Musisi", "pelaku", "membawakan"), (Q_PRODUSER, "Label", "produser", "merilis")):
        for b in baca(q, lagu_id=lagu_id):
            hasil.append({"pihak_id": b["pihak_id"], "nama": b["nama"], "tipe": tipe, "peran": peran,
                          "jenis_hak": "hak_terkait", "keterangan": f"{kata} {b['jumlah_rekaman']} rekaman",
                          "jumlah_rekaman": b["jumlah_rekaman"], "lmk": _lmk(b)})
    return {"pemegang": hasil, "cypher": [Q_PENCIPTA, Q_PENERBIT, Q_PELAKU, Q_PRODUSER]}
