"""Ubah node/relasi/path Neo4j menjadi `elements` untuk Cytoscape (lihat docs/KONTRAK_API.md)."""
from neo4j.graph import Node, Path, Relationship

KUNCI_ID = {
    "Lagu": "lagu_id",
    "Rekaman": "rekaman_id",
    "Musisi": "musisi_id",
    "Label": "label_id",
    "Penerbit": "penerbit_id",
    "LMK": "lmk_id",
    "Pengguna": "pengguna_id",
    "Lisensi": "lisensi_id",
    "Sengketa": "sengketa_id",
    "Daerah": "daerah_id",
}


def label_node(n: Node) -> str:
    return next((l for l in n.labels if l in KUNCI_ID), next(iter(n.labels), "Lainnya"))


def id_node(n: Node) -> str:
    lbl = label_node(n)
    return str(n.get(KUNCI_ID.get(lbl, ""), None) or n.element_id)


def nama_node(n: Node) -> str:
    for k in ("judul", "nama", "no_lisensi"):
        if n.get(k):
            return str(n.get(k))
    if n.get("kategori"):
        return f"{n.get('sengketa_id', 'Sengketa')} · {n.get('kategori')}"
    return id_node(n)


def info_node(n: Node) -> dict:
    """Ringkasan node untuk dikirim ke LLM (hemat token)."""
    d = {"label": label_node(n), "id": id_node(n), "nama": nama_node(n)}
    for k in ("jenis", "status", "status_hak", "tahun", "pagerank", "komunitas"):
        if n.get(k) is not None:
            d[k] = n.get(k)
    return d


class PengumpulGraf:
    """Kumpulkan node & relasi unik dari hasil query, lalu jadikan elements Cytoscape."""

    def __init__(self, maks_node: int = 150):
        self.maks = maks_node
        self.node: dict[str, dict] = {}
        self.eid_ke_id: dict[str, str] = {}
        self.relasi: dict[str, Relationship] = {}

    def tambah(self, nilai) -> None:
        if isinstance(nilai, Node):
            self._node(nilai)
        elif isinstance(nilai, Relationship):
            self.relasi[nilai.element_id] = nilai
            for n in (nilai.start_node, nilai.end_node):
                if n is not None and n.labels:
                    self._node(n)
        elif isinstance(nilai, Path):
            for n in nilai.nodes:
                self._node(n)
            for r in nilai.relationships:
                self.relasi[r.element_id] = r
        elif isinstance(nilai, dict):
            for v in nilai.values():
                self.tambah(v)
        elif isinstance(nilai, (list, tuple)):
            for v in nilai:
                self.tambah(v)

    def _node(self, n: Node) -> None:
        if n.element_id in self.eid_ke_id or len(self.node) >= self.maks:
            return
        nid = id_node(n)
        self.eid_ke_id[n.element_id] = nid
        el = {"id": nid, "label": label_node(n), "nama": nama_node(n)}
        if n.get("jenis") and label_node(n) == "Rekaman":
            el["jenis"] = n.get("jenis")
        self.node[nid] = el

    def elements(self) -> dict | None:
        if not self.node:
            return None
        edges = []
        for r in self.relasi.values():
            a = self.eid_ke_id.get(r.start_node.element_id) if r.start_node is not None else None
            b = self.eid_ke_id.get(r.end_node.element_id) if r.end_node is not None else None
            if a and b:
                edges.append({"source": a, "target": b, "tipe": r.type})
        return {"nodes": list(self.node.values()), "edges": edges}
