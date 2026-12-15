"""Tiga alat agen: cari_entitas, jalankan_cypher, estimasi_royalti.

Setiap alat mengembalikan (hasil_untuk_llm, tambahan_ui):
- hasil_untuk_llm: ringkas & hemat token, dikirim sebagai pesan role "tool".
- tambahan_ui: {"cypher", "tabel", "nilai_graf", "ringkasan"} untuk ditampilkan di UI.
"""
import re
from datetime import date

from neo4j.graph import Node, Path, Relationship
from neo4j.time import Date, DateTime

from .. import royalti
from ..config import pengaturan
from ..db import baca, satu
from ..graf import info_node, nama_node
from . import bukti
from .validasi import GalatCypher, jalankan_aman

LABEL_ENTITAS = ["Lagu", "Rekaman", "Musisi", "Pengguna", "Label", "Penerbit", "LMK", "Daerah"]
MAKS_BARIS_LLM = 60
MAKS_TEKS = 900

DEFINISI_ALAT = [
    {
        "type": "function",
        "function": {
            "name": "cari_entitas",
            "description": "Cari lagu, rekaman, musisi, tempat usaha (Pengguna), label, penerbit, LMK, atau daerah berdasarkan "
            "nama/judul (toleran salah ketik). Kembalikan 5 kandidat teratas beserta ID-nya. Pakai sebelum menulis Cypher.",
            "parameters": {
                "type": "object",
                "properties": {
                    "teks": {"type": "string", "description": "nama atau judul yang dicari, tanpa kata umum seperti 'lagu'/'kafe'"},
                    "label": {"type": "string", "enum": LABEL_ENTITAS, "description": "opsional: batasi ke satu jenis entitas"},
                },
                "required": ["teks"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "jalankan_cypher",
            "description": "Jalankan SATU query Cypher baca-saja ke Neo4j (timeout 10 detik, maks 200 baris). "
            "Pakai parameter $nama untuk nilai. Error dikembalikan agar query bisa diperbaiki.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "query Cypher read-only"},
                    "params": {"type": "object", "description": "parameter query, mis. {\"lagu_id\": \"...\"}"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "estimasi_royalti",
            "description": "Hitung estimasi royalti (simulasi) satu tempat usaha untuk satu bulan: dana bulanan, status dana, "
            "pembagian ke pencipta/pelaku/label, LMK penyalur, dan pelanggaran lisensi. Pakai untuk semua pertanyaan nominal royalti.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pengguna_id": {"type": "string", "description": "ID tempat usaha (mis. PG-005) dari cari_entitas"},
                    "bulan": {"type": "string", "description": "format YYYY-MM, mis. 2026-11"},
                },
                "required": ["pengguna_id"],
            },
        },
    },
]


class GalatAlat(Exception):
    pass


# ---------------------------------------------------------------- konversi nilai
def _ringkas_llm(v):
    """Nilai Neo4j → JSON ringkas untuk LLM."""
    if isinstance(v, Node):
        return info_node(v)
    if isinstance(v, Relationship):
        return {"relasi": v.type, "dari": nama_node(v.start_node) if v.start_node else None,
                "ke": nama_node(v.end_node) if v.end_node else None, **dict(v.items())}
    if isinstance(v, Path):
        return {"jalur": [nama_node(n) for n in v.nodes], "relasi": [r.type for r in v.relationships], "panjang": len(v)}
    if isinstance(v, (Date, DateTime)):
        return v.iso_format()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, float):
        return round(v, 4)
    if isinstance(v, str) and len(v) > MAKS_TEKS:
        return v[:MAKS_TEKS] + "…"
    if isinstance(v, dict):
        return {k: _ringkas_llm(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_ringkas_llm(x) for x in v]
    return v


def _sel_ui(v):
    """Nilai Neo4j → isi sel tabel UI (teks/angka sederhana)."""
    if isinstance(v, Node):
        return nama_node(v)
    if isinstance(v, Relationship):
        return v.type
    if isinstance(v, Path):
        return " → ".join(nama_node(n) for n in v.nodes)
    if isinstance(v, (Date, DateTime)):
        return v.iso_format()
    if isinstance(v, float):
        return round(v, 4)
    if isinstance(v, (list, tuple)):
        isi = [_sel_ui(x) for x in v]
        return ", ".join(str(x) for x in isi if x is not None) if all(not isinstance(x, (list, dict)) for x in isi) else str(isi)
    if isinstance(v, dict):
        return ", ".join(f"{k}: {_sel_ui(x)}" for k, x in v.items())
    return v


# ---------------------------------------------------------------- 1. cari_entitas
_KHUSUS_LUCENE = re.compile(r'([+\-&|!(){}\[\]^"~*?:\\/])')


def kueri_fuzzy(teks: str) -> str:
    kata = [w for w in re.split(r"\s+", teks.strip()) if w]
    bagian = []
    for w in kata:
        e = _KHUSUS_LUCENE.sub(r"\\\1", w)
        bagian.append(f"{e}^2")
        if len(w) >= 4:
            bagian.append(f"{e}~1")
    return " ".join(bagian)


CYPHER_CARI = """// Cari nama/judul dengan fulltext index 'cari_nama' (toleran salah ketik), ambil 5 teratas
CALL db.index.fulltext.queryNodes('cari_nama', $q) YIELD node, score
WHERE $label IS NULL OR $label IN labels(node)
RETURN labels(node)[0] AS label,
       coalesce(node.lagu_id, node.rekaman_id, node.musisi_id, node.pengguna_id, node.label_id,
                node.penerbit_id, node.lmk_id, node.daerah_id) AS id,
       coalesce(node.judul, node.nama) AS nama,
       node.jenis AS jenis, node.status_hak AS status_hak, round(score, 2) AS skor
ORDER BY skor DESC
LIMIT 5"""


def cari_entitas(teks: str, label: str | None = None):
    if not teks or not teks.strip():
        raise GalatAlat("Parameter 'teks' kosong.")
    if label and label not in LABEL_ENTITAS:
        raise GalatAlat(f"Label harus salah satu dari {LABEL_ENTITAS}.")
    q = kueri_fuzzy(teks)
    hasil = [{k: v for k, v in b.items() if v is not None} for b in baca(CYPHER_CARI, q=q, label=label)]
    ringkasan = f"{len(hasil)} kandidat" + (f", teratas: {hasil[0]['nama']} ({hasil[0]['label']})" if hasil else "")
    return {"kandidat": hasil} if hasil else {"kandidat": [], "pesan": "Tidak ada yang cocok; coba ejaan lain."}, {
        "ringkasan": ringkasan,
        "cypher": CYPHER_CARI.replace("$q", f"'{q}'"),
    }


# ---------------------------------------------------------------- 2. jalankan_cypher
def _kolom_graf(baris: list, i: int) -> bool:
    """Kolom yang isinya node/relationship saja (tidak ada nilai lain) → hanya dipakai untuk graf bukti."""
    nilai = [b[i] for b in baris if b[i] is not None]
    return bool(nilai) and all(isinstance(v, (Node, Relationship)) for v in nilai)


def jalankan_cypher(query: str, params: dict | None = None):
    if params is not None and not isinstance(params, dict):
        raise GalatAlat("'params' harus berupa objek JSON.")
    params = params or {}
    kolom, baris, terpotong = jalankan_aman(query, params)
    # Kolom berisi node/relationship dibuang dari tabel & data LLM (nama sudah ada di kolom lain, hemat token),
    # tetapi tetap dipakai untuk graf bukti. Kalau SEMUA kolom node, tampilkan apa adanya.
    tampil = [i for i in range(len(kolom)) if not _kolom_graf(baris, i)] or list(range(len(kolom)))
    kolom_tampil = [kolom[i] for i in tampil]
    data = [{kolom[i]: _ringkas_llm(b[i]) for i in tampil} for b in baris[:MAKS_BARIS_LLM]]
    untuk_llm = {"kolom": kolom_tampil, "jumlah_baris": len(baris), "baris": data}
    if terpotong:
        untuk_llm["catatan"] = "hasil dipotong pada 200 baris"
    elif len(baris) > MAKS_BARIS_LLM:
        untuk_llm["catatan"] = f"hanya {MAKS_BARIS_LLM} baris pertama yang ditampilkan ke LLM"
    tabel = {"kolom": kolom_tampil, "baris": [[_sel_ui(b[i]) for i in tampil] for b in baris], "terpotong": terpotong} if baris else None
    return untuk_llm, {
        "ringkasan": f"{len(baris)} baris" + (" (dipotong)" if terpotong else ""),
        "cypher": query.strip(),
        "tabel": tabel,
        "nilai_graf": baris,
        # bahan graf bukti otomatis kalau query tidak mengembalikan node
        "bukti_ids": [v for v in params.values() if isinstance(v, str)],
        "bukti_teks": bukti.kumpulkan_teks([[b[i] for i in tampil] for b in baris]),
    }


# ---------------------------------------------------------------- 3. estimasi_royalti
def estimasi_royalti(pengguna_id: str, bulan: str | None = None):
    bulan = bulan or pengaturan.bulan_acuan
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", bulan or ""):
        raise GalatAlat("Format bulan harus YYYY-MM, mis. 2026-11.")
    pid = pengguna_id
    if not satu("MATCH (p:Pengguna {pengguna_id: $id}) RETURN p.pengguna_id AS id", id=pid):
        # LLM kadang mengirim nama, bukan ID: coba cocokkan nama
        cocok = satu("MATCH (p:Pengguna) WHERE toLower(p.nama) = toLower($n) RETURN p.pengguna_id AS id", n=pengguna_id)
        if not cocok:
            raise GalatAlat(f"Tempat usaha '{pengguna_id}' tidak ditemukan. Cari dulu ID-nya dengan cari_entitas.")
        pid = cocok["id"]
    h = royalti.estimasi(pid, bulan)
    penerima = h["penerima"]
    untuk_llm = {
        "pengguna": h["pengguna"],
        "bulan": bulan,
        "ringkasan": h["ringkasan"],
        "per_lmk": h["per_lmk"],
        "jumlah_penerima": len(penerima),
        "penerima_teratas": [
            {k: p[k] for k in ("nama", "peran", "jenis_hak", "nominal_rp", "lmk", "catatan") if p.get(k) is not None}
            for p in penerima[:25]
        ],
        "pelanggaran": h["pelanggaran"][:15],
        "catatan_model": "Simulasi: dana = lisensi pengumuman ÷ 12; 50% hak cipta, 50% hak terkait; penerbit tidak mendapat bagian terpisah.",
    }
    tabel = {
        "kolom": ["penerima", "peran", "jenis_hak", "nominal_rp", "lmk", "catatan"],
        "baris": [[p["nama"], p["peran"], p["jenis_hak"], p["nominal_rp"], p["lmk"], p["catatan"]] for p in penerima],
        "terpotong": False,
    }
    return untuk_llm, {
        "ringkasan": f"dana Rp{h['ringkasan']['dana_rp']:,} ({h['ringkasan']['status_dana']}), {len(penerima)} penerima".replace(",", "."),
        "cypher": [*h["cypher"], *bukti.CYPHER_BUKTI_ROYALTI],
        "tabel": tabel,
        "nilai_graf": bukti.baris_estimasi(pid, bulan),
        "sumber_graf": "royalti",
    }


ALAT = {"cari_entitas": cari_entitas, "jalankan_cypher": jalankan_cypher, "estimasi_royalti": estimasi_royalti}


def jalankan(nama: str, argumen: dict):
    """Jalankan alat. Kembalikan (hasil_llm, tambahan_ui, pesan_galat|None)."""
    fungsi = ALAT.get(nama)
    if fungsi is None:
        pesan = f"Alat '{nama}' tidak dikenal. Alat yang ada: {', '.join(ALAT)}."
        return {"error": pesan}, {"ringkasan": "alat tidak dikenal"}, pesan
    try:
        hasil, ui = fungsi(**argumen)
        return hasil, ui, None
    except TypeError as e:
        pesan = f"Argumen tidak sesuai untuk {nama}: {e}"
    except (GalatCypher, GalatAlat) as e:
        pesan = str(e)
    except Exception as e:  # jangan sampai satu alat menjatuhkan agen
        pesan = f"Kesalahan saat menjalankan {nama}: {type(e).__name__}: {e}"
    ui = {"ringkasan": "gagal"}
    if nama == "jalankan_cypher" and isinstance(argumen.get("query"), str):
        ui["cypher"] = argumen["query"].strip()
    return {"error": pesan}, ui, pesan
