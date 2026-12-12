"""Semua query di neo4j/cypher/05_contoh_operasi.cypher harus berjalan tanpa error,
dan Cypher acuan Q1 harus memberi angka sesuai RANCANGAN §13."""
import ast
import re

from app.config import pengaturan
from app.db import driver
from app.seed import pecah_pernyataan
from tests.conftest import butuh_neo4j


def muat_contoh():
    teks = (pengaturan.cypher_dir / "05_contoh_operasi.cypher").read_text(encoding="utf-8")
    params = {}
    sisa = []
    for baris in teks.splitlines():
        m = re.match(r"\s*:param\s+(\w+)\s*=>\s*(.+?);?\s*$", baris)
        if m:
            params[m.group(1)] = ast.literal_eval(m.group(2))
        else:
            sisa.append(baris)
    return params, pecah_pernyataan("\n".join(sisa))


@butuh_neo4j
def test_semua_query_contoh_berjalan():
    params, daftar = muat_contoh()
    assert len(daftar) >= 20
    hasil = []
    with driver().session() as s:
        for q in daftar:
            hasil.append(s.run(q, params).data())
    # 2e menghapus 2 node contoh → tidak ada sisa data contoh
    with driver().session() as s:
        sisa = s.run("MATCH (n) WHERE n.rekaman_id = 'UI-CONTOH-1' OR n.lisensi_id = 'UI-CONTOH-L1' RETURN count(n) AS n").single()["n"]
    assert sisa == 0


@butuh_neo4j
def test_acuan_q1_sesuai_rancangan():
    params, daftar = muat_contoh()
    q1a = next(q for q in daftar if "generasi_terdalam" in q and "jumlah_cover" in q)
    q1b = next(q for q in daftar if "putar_bulan" in q and "Pekanbaru" in q)
    with driver().session() as s:
        ringkas = s.run(q1a, params).single()
        tanpa = s.run(q1b, params).data()
    assert ringkas["jumlah_cover"] == 9
    assert ringkas["generasi_terdalam"] == 3
    assert len(tanpa) == 1
    assert tanpa[0]["putar_bulan"] == 19
