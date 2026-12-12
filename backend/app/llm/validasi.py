"""Pengaman Cypher dari LLM: hanya boleh MEMBACA.

Lapisan pengaman:
1. Cek statis: tolak LOAD CSV, apoc.*, gds.*, dbms.*, perintah admin, klausa tulis, prosedur di luar daftar izin,
   dan lebih dari satu pernyataan.
2. EXPLAIN: Neo4j harus melaporkan query_type == 'r' (read-only).
3. Eksekusi di transaksi READ (Neo4j menolak tulis di mode baca), timeout 10 detik, maksimal 200 baris.
"""
import re

from neo4j import READ_ACCESS, unit_of_work
from neo4j.exceptions import ClientError, CypherSyntaxError, Neo4jError

from ..db import driver

TIMEOUT_DETIK = 10
MAKS_BARIS = 200

PROSEDUR_DIIZINKAN = {
    "db.index.fulltext.querynodes",
    "db.labels",
    "db.relationshiptypes",
    "db.propertykeys",
}

_POLA_TERLARANG = [
    (r"\bLOAD\s+CSV\b", "LOAD CSV tidak diizinkan."),
    (r"\bapoc\s*\.", "Fungsi/prosedur APOC tidak diizinkan."),
    (r"\bgds\s*\.", "GDS tidak diizinkan; pakai properti m.pagerank, m.komunitas, m.betweenness yang sudah ada."),
    (r"\bdbms\s*\.", "Prosedur dbms.* tidak diizinkan."),
    (r"^\s*(USE|SHOW|ALTER|GRANT|DENY|REVOKE|START|STOP|TERMINATE|DROP)\b", "Perintah administrasi tidak diizinkan."),
    (r"\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|FOREACH|DROP)\b",
     "Hanya query baca yang diizinkan (CREATE/MERGE/SET/DELETE/REMOVE ditolak). Operasi tulis hanya lewat form Kelola Data."),
]


class GalatCypher(Exception):
    """Query ditolak atau gagal; pesannya dikirim balik ke LLM agar diperbaiki."""


def _buang_string_dan_komentar(q: str) -> str:
    q = re.sub(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|`[^`]*`", "''", q)
    q = re.sub(r"//[^\n]*", "", q)
    return re.sub(r"/\*.*?\*/", "", q, flags=re.S)


def periksa_statis(query: str) -> str:
    if not query or not query.strip():
        raise GalatCypher("Query kosong.")
    q = query.strip().rstrip(";").strip()
    bersih = _buang_string_dan_komentar(q)
    if ";" in bersih:
        raise GalatCypher("Hanya satu pernyataan per panggilan (hapus tanda ';' di tengah query).")
    for pola, pesan in _POLA_TERLARANG:
        if re.search(pola, bersih, flags=re.I | re.M):
            raise GalatCypher(pesan)
    for m in re.finditer(r"\bCALL\s+([A-Za-z_][\w.]*)\s*\(", bersih, flags=re.I):
        if m.group(1).lower() not in PROSEDUR_DIIZINKAN:
            raise GalatCypher(f"Prosedur {m.group(1)} tidak diizinkan. Yang boleh: db.index.fulltext.queryNodes.")
    return q


def periksa_explain(query: str, params: dict) -> None:
    try:
        with driver().session(default_access_mode=READ_ACCESS) as s:
            ringkasan = s.run("EXPLAIN " + query, params).consume()
    except Neo4jError as e:
        raise GalatCypher(f"Query tidak valid: {e.message}") from e
    if ringkasan.query_type != "r":
        raise GalatCypher(f"Query bukan read-only (query_type = '{ringkasan.query_type}'). Hanya query baca yang diizinkan.")


@unit_of_work(timeout=TIMEOUT_DETIK)
def _jalankan_tx(tx, query: str, params: dict, batas: int):
    hasil = tx.run(query, params)
    kolom = list(hasil.keys())
    baris, terpotong = [], False
    for i, rec in enumerate(hasil):
        if i >= batas:
            terpotong = True
            break
        baris.append(list(rec.values()))
    return kolom, baris, terpotong


def jalankan_aman(query: str, params: dict | None = None) -> tuple[list[str], list[list], bool]:
    """Validasi lalu jalankan query baca. Kembalikan (kolom, baris nilai mentah, terpotong?)."""
    params = params or {}
    q = periksa_statis(query)
    periksa_explain(q, params)
    try:
        with driver().session(default_access_mode=READ_ACCESS) as s:
            return s.execute_read(_jalankan_tx, q, params, MAKS_BARIS)
    except CypherSyntaxError as e:
        raise GalatCypher(f"Sintaks Cypher salah: {e.message}") from e
    except ClientError as e:
        if "Timeout" in (e.code or "") or "timed out" in (e.message or "").lower():
            raise GalatCypher(f"Query melebihi batas waktu {TIMEOUT_DETIK} detik. Persempit pola atau tambah LIMIT.") from e
        raise GalatCypher(f"Query gagal: {e.message}") from e
    except Neo4jError as e:
        raise GalatCypher(f"Query gagal: {e.message}") from e
