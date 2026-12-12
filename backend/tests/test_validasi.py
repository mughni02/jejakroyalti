"""Validator Cypher: query tulis/berbahaya ditolak, query baca lolos."""
import pytest

from app.llm.validasi import GalatCypher, jalankan_aman, periksa_statis
from tests.conftest import butuh_neo4j

DITOLAK = [
    "CREATE (n:Lagu {judul: 'x'})",
    "MATCH (l:Lagu) MERGE (l)-[:X]->(l)",
    "MATCH (l:Lagu) SET l.judul = 'x' RETURN l",
    "MATCH (l:Lagu) DELETE l",
    "MATCH (l:Lagu) DETACH DELETE l",
    "MATCH (l:Lagu) REMOVE l.judul",
    "LOAD CSV FROM 'file:///lagu.csv' AS r RETURN r",
    "load csv with headers from 'https://contoh.com/x.csv' as r return r",
    "RETURN apoc.version()",
    "CALL apoc.load.json('https://contoh.com') YIELD value RETURN value",
    "CALL gds.pageRank.stream('kolaborasi') YIELD nodeId RETURN nodeId",
    "CALL dbms.components()",
    "CALL db.createLabel('X')",
    "SHOW USERS",
    "MATCH (n) RETURN n; MATCH (m) DETACH DELETE m",
    "MATCH (l:Lagu) FOREACH (x IN [1] | SET l.a = 1)",
    "",
]

LOLOS = [
    "MATCH (l:Lagu) RETURN l.judul LIMIT 5",
    "MATCH (l:Lagu) WHERE l.judul = 'Set Me Free; Create' RETURN l",       # kata kunci di dalam string boleh
    "CALL db.index.fulltext.queryNodes('cari_nama', 'kangen~') YIELD node RETURN node LIMIT 3",
    "MATCH (l:Lagu) CALL (l) { MATCH (r:Rekaman)-[:MEREKAM]->(l) RETURN count(r) AS n } RETURN l.judul, n LIMIT 3",
    "MATCH (l:Lagu) RETURN l.judul LIMIT 5;",
]


@pytest.mark.parametrize("q", DITOLAK)
def test_ditolak_statis(q):
    with pytest.raises(GalatCypher):
        periksa_statis(q)


@pytest.mark.parametrize("q", LOLOS)
def test_lolos_statis(q):
    assert periksa_statis(q)


@butuh_neo4j
def test_query_baca_berjalan_dan_dipotong_200():
    kolom, baris, terpotong = jalankan_aman("UNWIND range(1, 500) AS x RETURN x")
    assert kolom == ["x"] and len(baris) == 200 and terpotong


@butuh_neo4j
def test_parameter_dan_hasil():
    kolom, baris, terpotong = jalankan_aman("MATCH (l:Lagu {judul: $j}) RETURN l.status_hak AS s", {"j": "Bengawan Solo"})
    assert baris == [["berpencipta"]] and not terpotong


@butuh_neo4j
def test_sintaks_salah_dikembalikan_sebagai_galat():
    with pytest.raises(GalatCypher):
        jalankan_aman("MATCH (l:Lagu RETURN l")
