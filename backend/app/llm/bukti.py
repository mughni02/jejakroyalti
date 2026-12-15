"""Graf bukti: node dan relasi di Neo4j yang mendasari jawaban LLM.

Tiga sumber (dari yang paling akurat):
1. 'query'    — query LLM sendiri mengembalikan node/relationship/path (dikumpulkan di agen.py).
2. 'royalti'  — estimasi_royalti: tempat usaha → rekaman yang diputar → lagu → pencipta, pelaku, label → LMK.
3. 'otomatis' — hasil query hanya teks/angka: node dicari dari ID parameter dan dari nama/judul yang muncul di hasil,
                lalu relationship di antara node itu diambil dari Neo4j.

Semua fungsi mengembalikan "baris mentah" (list nilai driver Neo4j) yang diterima PengumpulGraf.tambah().
Query-nya sederhana (satu pola MATCH → RETURN) dan hanya membaca.
"""
from ..db import baca_mentah

Q_REKAMAN_TERATAS = """// Rekaman yang paling sering diputar tempat itu pada bulan tersebut
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)
RETURN r.rekaman_id AS id, sum(m.jumlah) AS jumlah
ORDER BY jumlah DESC
LIMIT $maks"""

Q_PUTAR = """// Tempat usaha → rekaman yang diputar → lagu
MATCH (p:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan}]->(r:Rekaman)-[mr:MEREKAM]->(l:Lagu)
WHERE r.rekaman_id IN $ids
RETURN p, m, r, mr, l"""

Q_PENCIPTA = """// Pencipta lagu (hak cipta) → LMK hak cipta
MATCH (r:Rekaman)-[:MEREKAM]->(l:Lagu)<-[mc:MENCIPTAKAN]-(c:Musisi)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (c)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_cipta'})
RETURN l, mc, c, a, k"""

Q_PELAKU = """// Pelaku/penyanyi rekaman (hak terkait) → LMK pelaku
MATCH (x:Musisi)-[b:MEMBAWAKAN]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (x)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_pelaku'})
RETURN x, b, r, a, k"""

Q_PRODUSER = """// Label perilis rekaman (hak terkait) → LMK produser
MATCH (lb:Label)-[mr:MERILIS]->(r:Rekaman)
WHERE r.rekaman_id IN $ids
OPTIONAL MATCH (lb)-[a:ANGGOTA]->(k:LMK {jenis: 'hak_terkait_produser'})
RETURN lb, mr, r, a, k"""

CYPHER_BUKTI_ROYALTI = [Q_REKAMAN_TERATAS, Q_PUTAR, Q_PENCIPTA, Q_PELAKU, Q_PRODUSER]


def baris_estimasi(pengguna_id: str, bulan: str, maks_rekaman: int = 5) -> list[list]:
    """Graf bukti royalti: hanya rekaman yang paling sering diputar supaya graf tetap terbaca."""
    ids = [b[0] for b in baca_mentah(Q_REKAMAN_TERATAS, pengguna_id=pengguna_id, bulan=bulan, maks=maks_rekaman)]
    if not ids:
        return []
    baris = baca_mentah(Q_PUTAR, pengguna_id=pengguna_id, bulan=bulan, ids=ids)
    for q in (Q_PENCIPTA, Q_PELAKU, Q_PRODUSER):
        baris += baca_mentah(q, ids=ids)
    return baris


Q_SIMPUL = """// Node yang ID-nya dipakai sebagai parameter, atau namanya muncul di hasil
MATCH (n)
WHERE n.lagu_id IN $ids OR n.rekaman_id IN $ids OR n.musisi_id IN $ids OR n.pengguna_id IN $ids
   OR n.label_id IN $ids OR n.penerbit_id IN $ids OR n.lmk_id IN $ids OR n.daerah_id IN $ids
   OR n.nama IN $teks OR n.judul IN $teks
RETURN n
LIMIT 80"""

Q_RELASI = """// Relationship di antara node-node tadi
MATCH (a)-[r]->(b)
WHERE elementId(a) IN $eids AND elementId(b) IN $eids
RETURN a, r, b
LIMIT 150"""

def relasi_antar(eids: list[str]) -> list[list]:
    """Relationship di antara node yang sudah tampil (dipakai kalau query hanya mengembalikan node, bukan relasinya)."""
    return baca_mentah(Q_RELASI, eids=eids[:150]) if eids else []


KUNCI_ID = ("lagu_id", "rekaman_id", "musisi_id", "pengguna_id", "label_id", "penerbit_id", "lmk_id", "daerah_id")


def baris_dari_hasil(ids: list[str], teks: list[str]) -> list[list]:
    """Graf bukti otomatis dari ID parameter dan teks hasil.

    Node dari ID parameter selalu dipertahankan. Node yang hanya cocok lewat nama dipertahankan kalau punya relationship
    dengan node lain di hasil (supaya nama kembar yang tidak berhubungan tidak ikut tampil sebagai node sendirian).
    Kalau tidak ada satu pun yang berhubungan, semua node yang cocok ditampilkan (maks. 40) tanpa relasi.
    """
    ids = [i for i in dict.fromkeys(ids) if isinstance(i, str)][:40]
    teks = [t for t in dict.fromkeys(teks) if isinstance(t, str) and 3 <= len(t) <= 80][:200]
    if not ids and not teks:
        return []
    simpul = [b[0] for b in baca_mentah(Q_SIMPUL, ids=ids, teks=teks)]
    if not simpul:
        return []
    relasi = baca_mentah(Q_RELASI, eids=[n.element_id for n in simpul])
    terhubung = {x.element_id for baris in relasi for x in (baris[0], baris[2])}
    idset = set(ids)
    dari_id = {n.element_id for n in simpul if any(n.get(k) in idset for k in KUNCI_ID)}
    simpan = [n for n in simpul if n.element_id in terhubung or n.element_id in dari_id]
    if not simpan:
        # Jawaban berupa daftar entitas (mis. 5 tempat usaha) tanpa relasi di antaranya: tampilkan node-nodenya apa adanya,
        # seperti di Neo4j Browser, supaya terlihat entitas mana yang dibicarakan jawaban.
        simpan = simpul[:40]
    return [[n] for n in simpan] + relasi


def kumpulkan_teks(nilai, hasil: list[str] | None = None, batas: int = 400) -> list[str]:
    """Kumpulkan semua string dari nilai hasil query (termasuk di dalam list/dict)."""
    hasil = [] if hasil is None else hasil
    if len(hasil) >= batas:
        return hasil
    if isinstance(nilai, str):
        hasil.append(nilai.strip())
    elif isinstance(nilai, dict):
        for v in nilai.values():
            kumpulkan_teks(v, hasil, batas)
    elif isinstance(nilai, (list, tuple)):
        for v in nilai:
            kumpulkan_teks(v, hasil, batas)
    return hasil
