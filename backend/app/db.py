"""Koneksi Neo4j (satu driver untuk seluruh aplikasi) dan pembantu query.

Semua query memakai parameter ($nama), tidak pernah merangkai string dari input pengguna.
"""
from neo4j import Driver, GraphDatabase, NotificationDisabledClassification, RoutingControl
from neo4j.graph import Node, Path, Relationship
from neo4j.time import Date, DateTime, Duration, Time

from .config import pengaturan

_driver: Driver | None = None


def driver() -> Driver:
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(
            pengaturan.neo4j_uri,
            auth=(pengaturan.neo4j_user, pengaturan.neo4j_password),
            connection_timeout=10,
            # Neo4j 2026 menandai db.index.fulltext.queryNodes sebagai "deprecated" (diganti klausa SEARCH).
            # Prosedurnya masih berfungsi; tanpa filter ini driver mencetak peringatan + seluruh query ke log
            # setiap kali pencarian entitas dipakai, sehingga log tampak penuh "error".
            notifications_disabled_classifications=[NotificationDisabledClassification.DEPRECATION],
        )
    return _driver


def tutup() -> None:
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None


def ke_json(v):
    """Ubah nilai dari driver Neo4j menjadi tipe yang bisa di-JSON-kan."""
    if isinstance(v, (Date, DateTime, Time)):
        return v.iso_format()
    if isinstance(v, Duration):
        return str(v)
    if isinstance(v, (Node, Relationship)):
        return {k: ke_json(x) for k, x in v.items()}
    if isinstance(v, Path):
        return [ke_json(n) for n in v.nodes]
    if isinstance(v, dict):
        return {k: ke_json(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [ke_json(x) for x in v]
    if isinstance(v, float) and v != v:  # NaN
        return None
    return v


def baca(query: str, **params) -> list[dict]:
    """Jalankan query baca, kembalikan daftar baris (dict)."""
    rekaman, _, _ = driver().execute_query(query, params, routing_=RoutingControl.READ)
    return [ke_json(r.data()) for r in rekaman]


def baca_mentah(query: str, **params) -> list[list]:
    """Query baca yang mengembalikan nilai asli driver (Node, Relationship, Path) per baris.

    Dipakai untuk membangun graf bukti, yang butuh objek node/relationship, bukan dict JSON."""
    rekaman, _, _ = driver().execute_query(query, params, routing_=RoutingControl.READ)
    return [list(r.values()) for r in rekaman]


def satu(query: str, **params) -> dict | None:
    baris = baca(query, **params)
    return baris[0] if baris else None


def tulis(query: str, **params) -> list[dict]:
    """Jalankan query tulis dalam satu transaksi."""
    rekaman, _, _ = driver().execute_query(query, params, routing_=RoutingControl.WRITE)
    return [ke_json(r.data()) for r in rekaman]


def tulis_bertahap(langkah: list[tuple[str, dict]]) -> list[list[dict]]:
    """Jalankan beberapa query tulis berurutan dalam SATU transaksi.

    Kalau salah satu gagal, semua dibatalkan (tidak ada data setengah jadi).
    Dipakai supaya tiap query bisa tetap pendek dan mudah dibaca.
    """
    def kerja(tx):
        return [[ke_json(r.data()) for r in tx.run(q, p)] for q, p in langkah]

    with driver().session() as s:
        return s.execute_write(kerja)
