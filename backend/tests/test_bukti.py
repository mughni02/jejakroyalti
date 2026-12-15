"""Graf bukti: node & relasi yang mendasari jawaban (tanpa LLM, butuh Neo4j)."""
from app.db import baca, satu
from app.graf import PengumpulGraf
from app.llm import bukti
from app.llm.alat import jalankan_cypher
from tests.conftest import butuh_neo4j

pytestmark = butuh_neo4j


def _graf(baris):
    g = PengumpulGraf()
    g.tambah(baris)
    return g.elements()


def _tipe(el):
    return {e["tipe"] for e in el["edges"]}


def _nama(el, label):
    return {n["nama"] for n in el["nodes"] if n["label"] == label}


def test_otomatis_dari_id_dan_nama_hasil():
    """Query hanya mengembalikan teks (pencipta + LMK); graf dicari dari ID lagu dan nama di hasil."""
    sephia = satu("MATCH (l:Lagu {judul: 'Sephia'}) RETURN l.lagu_id AS id")["id"]
    _, ui = jalankan_cypher(
        """MATCH (m:Musisi)-[c:MENCIPTAKAN]->(l:Lagu {lagu_id: $lagu_id})
OPTIONAL MATCH (m)-[:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN m.nama AS pencipta, k.nama AS lmk""",
        {"lagu_id": sephia},
    )
    assert ui["nilai_graf"] and not _graf(ui["nilai_graf"])        # query tanpa node → belum ada graf
    el = _graf(bukti.baris_dari_hasil(ui["bukti_ids"], ui["bukti_teks"]))
    assert "Sephia" in _nama(el, "Lagu") and "Eross Candra" in _nama(el, "Musisi") and "LMK Nada Pertiwi" in _nama(el, "LMK")
    assert {"MENCIPTAKAN", "ANGGOTA"} <= _tipe(el)


def test_nama_kembar_tanpa_relasi_tidak_ikut_kalau_ada_yang_terhubung():
    """Kalau sebagian node saling terhubung, nama yang cocok tetapi tidak berhubungan tidak ditampilkan sendirian."""
    el = _graf(bukti.baris_dari_hasil([], ["Eross Candra", "Sephia", "Dewa 19"]))
    nama = {n["nama"] for n in el["nodes"]}
    assert {"Eross Candra", "Sephia"} <= nama and "Dewa 19" not in nama


def test_daftar_entitas_tanpa_relasi_tetap_tampil():
    """Jawaban berupa daftar tempat usaha: nodenya tampil apa adanya (seperti Neo4j Browser)."""
    _, ui = jalankan_cypher(
        """MATCH (p:Pengguna)-[m:MEMUTAR {bulan: '2026-10'}]->(:Rekaman)
RETURN p.nama AS tempat, sum(m.jumlah) AS total_putar
ORDER BY total_putar DESC LIMIT 5"""
    )
    el = _graf(bukti.baris_dari_hasil(ui["bukti_ids"], ui["bukti_teks"]))
    assert len(el["nodes"]) == 5 and {n["label"] for n in el["nodes"]} == {"Pengguna"} and el["edges"] == []


def test_query_yang_mengembalikan_node_dipakai_langsung_dan_kolom_node_tidak_diulang():
    untuk_llm, ui = jalankan_cypher(
        """MATCH (m:Musisi)-[c:MENCIPTAKAN]->(l:Lagu {judul: 'Sephia'})
RETURN m.nama AS pencipta, m, c, l"""
    )
    assert untuk_llm["kolom"] == ["pencipta"]                       # m, c, l hanya untuk graf
    assert ui["tabel"]["kolom"] == ["pencipta"]
    el = _graf(ui["nilai_graf"])
    assert {"Sephia", "Eross Candra"} <= {n["nama"] for n in el["nodes"]} and "MENCIPTAKAN" in _tipe(el)


def test_path_tetap_tampil_untuk_llm():
    untuk_llm, ui = jalankan_cypher(
        """MATCH (a:Label {nama: 'Rekam Teduh Records'}), (b:Musisi {nama: 'Ahmad Dhani'})
MATCH path = shortestPath((a)-[:MERILIS|MEMBAWAKAN|MEREKAM|MENCIPTAKAN|ANGGOTA_DARI*..10]-(b))
RETURN path, length(path) AS hops"""
    )
    assert untuk_llm["kolom"] == ["path", "hops"] and untuk_llm["baris"][0]["hops"] == 5
    assert len(_graf(ui["nilai_graf"])["nodes"]) == 6


def test_graf_royalti_tempat_usaha():
    pengguna = satu("MATCH (p:Pengguna {nama: 'Kopi Kampus Tuah Madani'}) RETURN p.pengguna_id AS id")["id"]
    el = _graf(bukti.baris_estimasi(pengguna, "2026-11"))
    label = {n["label"] for n in el["nodes"]}
    assert {"Pengguna", "Rekaman", "Lagu", "Musisi", "LMK"} <= label
    assert {"MEMUTAR", "MEREKAM", "MENCIPTAKAN", "MEMBAWAKAN", "ANGGOTA"} <= _tipe(el)
    assert len(el["nodes"]) <= 80
    assert [n for n in el["nodes"] if n["label"] == "Pengguna"][0]["nama"] == "Kopi Kampus Tuah Madani"


def test_graf_royalti_tanpa_pemutaran_kosong():
    assert bukti.baris_estimasi("PG-005", "2020-01") == []


def test_relasi_antar_node_dilengkapi():
    """Query hanya mengembalikan node (tanpa relasi) → relasi di antara node itu diambil dari Neo4j."""
    _, ui = jalankan_cypher(
        """MATCH (m:Musisi)-[:MENCIPTAKAN]->(l:Lagu {judul: 'Sephia'})
OPTIONAL MATCH (m)-[:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN m.nama AS pencipta, m, l, k"""
    )
    g = PengumpulGraf()
    g.tambah(ui["nilai_graf"])
    assert g.elements()["edges"] == []                               # query tidak mengembalikan relasi
    g.tambah(bukti.relasi_antar(list(g.eid_ke_id)))
    assert {"MENCIPTAKAN", "ANGGOTA"} <= _tipe(g.elements())
