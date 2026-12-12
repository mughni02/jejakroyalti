"""Jalur kolaborasi terpendek (shortestPath) dari Label/Musisi ke Musisi."""
from fastapi import APIRouter, HTTPException
from neo4j import RoutingControl

from ..db import driver
from ..graf import id_node, label_node, nama_node

router = APIRouter(tags=["jalur"])

CYPHER_JALUR = """// Jalur kenalan terpendek (shortest path), maksimal 10 hop, tanpa memedulikan arah.
// Hanya lewat 5 hubungan kerja: rilis, membawakan, merekam, mencipta, satu band.
MATCH (a) WHERE a.label_id = $dari OR a.musisi_id = $dari
MATCH (b:Musisi {musisi_id: $ke})
MATCH path = shortestPath((a)-[:MERILIS|MEMBAWAKAN|MEREKAM|MENCIPTAKAN|ANGGOTA_DARI*..10]-(b))
RETURN path"""


@router.get("/jalur")
def jalur(dari: str, ke: str):
    kosong = {"ditemukan": False, "panjang": 0, "langkah": [], "elements": {"nodes": [], "edges": []}, "cypher": CYPHER_JALUR}
    if dari == ke:
        return kosong
    ada, _, _ = driver().execute_query(
        """OPTIONAL MATCH (a) WHERE a.label_id = $dari OR a.musisi_id = $dari
OPTIONAL MATCH (b:Musisi {musisi_id: $ke})
RETURN a IS NOT NULL AS ada_asal, b IS NOT NULL AS ada_tujuan""",
        {"dari": dari, "ke": ke}, routing_=RoutingControl.READ,
    )
    if not ada[0]["ada_asal"]:
        raise HTTPException(404, "Label/musisi asal tidak ditemukan.")
    if not ada[0]["ada_tujuan"]:
        raise HTTPException(404, "Musisi tujuan tidak ditemukan.")
    rek, _, _ = driver().execute_query(CYPHER_JALUR, {"dari": dari, "ke": ke}, routing_=RoutingControl.READ)
    if not rek:
        return kosong
    p = rek[0]["path"]
    info = lambda n: {"id": id_node(n), "label": label_node(n), "nama": nama_node(n)}  # noqa: E731
    langkah, edges = [], []
    for i, r in enumerate(p.relationships):
        a, b = p.nodes[i], p.nodes[i + 1]
        maju = r.start_node.element_id == a.element_id
        langkah.append({"dari": info(a), "tipe": r.type, "arah": "maju" if maju else "mundur", "ke": info(b)})
        s, t = (a, b) if maju else (b, a)
        edges.append({"source": id_node(s), "target": id_node(t), "tipe": r.type})
    nodes = []
    for i, n in enumerate(p.nodes):
        el = info(n)
        if i == 0:
            el["tanda"] = "asal"
        elif i == len(p.nodes) - 1:
            el["tanda"] = "tujuan"
        nodes.append(el)
    return {"ditemukan": True, "panjang": len(langkah), "langkah": langkah,
            "elements": {"nodes": nodes, "edges": edges}, "cypher": CYPHER_JALUR}
