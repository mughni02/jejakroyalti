"""Pemuat data JejakRoyalti ke Neo4j.

Pemakaian (dari folder backend):
    python -m app.seed              # muat data + GDS (aman diulang, memakai MERGE)
    python -m app.seed --reset      # kosongkan database dulu, lalu muat ulang
    python -m app.seed --tanpa-gds  # muat data tanpa menghitung GDS
    python -m app.seed --hanya-gds  # hanya hitung ulang GDS (PageRank, Louvain, Betweenness)

Di akhir, jumlah node/relasi dibandingkan dengan jumlah baris CSV (dihitung lewat LOAD CSV di Neo4j).
"""
import argparse
import re
import sys
import time
from pathlib import Path

from neo4j.exceptions import AuthError

from .config import pengaturan
from .db import driver

FILE_DATA = ["01_skema.cypher", "02_node.cypher", "03_relasi.cypher"]
FILE_GDS = "04_gds.cypher"

NODE_CSV = {
    "Lagu": "lagu.csv",
    "Musisi": "musisi.csv",
    "Rekaman": "rekaman.csv",
    "Label": "label.csv",
    "Penerbit": "penerbit.csv",
    "LMK": "lmk.csv",
    "Pengguna": "pengguna.csv",
    "Lisensi": "lisensi.csv",
    "Sengketa": "sengketa.csv",
    "Daerah": "daerah.csv",
}
RELASI_CSV = {
    "MENCIPTAKAN": "rel_menciptakan.csv",
    "MEMBAWAKAN": "rel_membawakan.csv",
    "MEREKAM": "rel_merekam.csv",
    "MERILIS": "rel_merilis.csv",
    "MENERBITKAN": "rel_menerbitkan.csv",
    "COVER_DARI": "rel_cover_dari.csv",
    "SAMPLING_DARI": "rel_sampling_dari.csv",
    "ANGGOTA_DARI": "rel_anggota_band.csv",
    "ANGGOTA": "rel_anggota_lmk.csv",
    "MEMEGANG": "rel_memegang.csv",
    "MENGIZINKAN": "rel_mengizinkan.csv",
    "ATAS": "rel_atas.csv",
    "DITERBITKAN_OLEH": "rel_diterbitkan_oleh.csv",
    "MEMUTAR": "rel_memutar.csv",
    "MELAPORKAN": "rel_melaporkan.csv",
    "TERKAIT": "rel_terkait.csv",
    "BERASAL_DARI": "rel_berasal_dari.csv",
}


def pecah_pernyataan(teks: str) -> list[str]:
    """Pecah isi file .cypher per ';' di akhir baris; baris komentar '//' diabaikan."""
    baris = [b for b in teks.splitlines() if not b.strip().startswith("//")]
    return [p.strip() for p in re.split(r";\s*$", "\n".join(baris), flags=re.M) if p.strip()]


def tunggu_neo4j(batas_detik: int = 180) -> None:
    mulai = time.time()
    while True:
        try:
            driver().verify_connectivity()
            return
        except AuthError as e:
            raise SystemExit(f"Login Neo4j ditolak. Periksa NEO4J_USER/NEO4J_PASSWORD di .env. ({e.code})")
        except Exception as e:  # Neo4j belum siap
            if time.time() - mulai > batas_detik:
                raise SystemExit(f"Neo4j tidak bisa dihubungi di {pengaturan.neo4j_uri} setelah {batas_detik} detik: {e}")
            print("Menunggu Neo4j siap…", flush=True)
            time.sleep(3)


def jalankan_file(nama: str) -> float:
    jalur = Path(pengaturan.cypher_dir) / nama
    if not jalur.exists():
        raise FileNotFoundError(f"File Cypher tidak ditemukan: {jalur}")
    mulai = time.time()
    pernyataan = pecah_pernyataan(jalur.read_text(encoding="utf-8"))
    with driver().session() as s:
        for q in pernyataan:
            s.run(q).consume()
    durasi = time.time() - mulai
    print(f"  {nama}: {len(pernyataan)} pernyataan, {durasi:.1f} dtk", flush=True)
    return durasi


def kosongkan() -> None:
    with driver().session() as s:
        try:
            s.run("CALL gds.graph.drop('kolaborasi', false) YIELD graphName RETURN graphName").consume()
        except Exception:
            pass
        s.run("MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 2000 ROWS").consume()
    print("  Database dikosongkan.", flush=True)


def database_kosong() -> bool:
    with driver().session() as s:
        return s.run("MATCH (n) RETURN count(n) AS n").single()["n"] == 0


def hitung_gds() -> float:
    """Jalankan 04_gds.cypher (dipakai juga oleh endpoint hitung-ulang)."""
    return jalankan_file(FILE_GDS)


def _hitung_csv(s, nama_file: str) -> int:
    return s.run(f"LOAD CSV WITH HEADERS FROM 'file:///{nama_file}' AS r RETURN count(r) AS n").single()["n"]


def verifikasi() -> list[str]:
    """Bandingkan jumlah node/relasi (tanpa data input_ui) dengan jumlah baris CSV."""
    masalah = []
    with driver().session() as s:
        print("\n  Node          di Neo4j    di CSV")
        for label, f in NODE_CSV.items():
            db = s.run(
                f"MATCH (n:{label}) WHERE coalesce(n.sumber, '') <> 'input_ui' RETURN count(n) AS n"
            ).single()["n"]
            csv = _hitung_csv(s, f)
            tanda = "ok" if db == csv else "SELISIH"
            print(f"  {label:<12} {db:>9} {csv:>9}  {tanda}")
            if db != csv:
                masalah.append(f"Node {label}: Neo4j {db}, CSV {csv}")
        print("\n  Relasi             di Neo4j    di CSV")
        for tipe, f in RELASI_CSV.items():
            db = s.run(
                f"MATCH (a)-[r:{tipe}]->(b) WHERE coalesce(a.sumber, '') <> 'input_ui' "
                "AND coalesce(b.sumber, '') <> 'input_ui' AND coalesce(r.sumber, '') <> 'input_ui' "
                "RETURN count(r) AS n"
            ).single()["n"]
            csv = _hitung_csv(s, f)
            tanda = "ok" if db == csv else "SELISIH"
            print(f"  {tipe:<17} {db:>9} {csv:>9}  {tanda}")
            if db != csv:
                masalah.append(f"Relasi {tipe}: Neo4j {db}, CSV {csv}")

        print("\n  Cek acak")
        cek = [
            (
                "Rantai cover 'Bengawan Solo' = 3 generasi",
                "MATCH (:Lagu {judul: 'Bengawan Solo'})<-[:MEREKAM]-(r:Rekaman) "
                "MATCH p = (r)-[:COVER_DARI*1..5]->(:Rekaman {jenis: 'asli'}) RETURN max(length(p)) AS n",
                3,
            ),
            (
                "Kopi Kampus Tuah Madani memutar 41 rekaman pada Nov 2026",
                "MATCH (:Pengguna {nama: 'Kopi Kampus Tuah Madani'})-[m:MEMUTAR {bulan: '2026-11'}]->(r) "
                "RETURN count(DISTINCT r) AS n",
                41,
            ),
            (
                "Lagu ekspresi budaya tradisional tanpa MENCIPTAKAN",
                "MATCH (l:Lagu {status_hak: 'ekspresi_budaya_tradisional'}) "
                "WHERE EXISTS { (l)<-[:MENCIPTAKAN]-() } RETURN count(l) AS n",
                0,
            ),
        ]
        for nama, q, harap in cek:
            n = s.run(q).single()["n"]
            ok = n == harap
            print(f"  [{'ok' if ok else 'GAGAL'}] {nama} (hasil: {n})")
            if not ok:
                masalah.append(f"Cek acak gagal: {nama} (hasil {n}, harapan {harap})")
    return masalah


def seed(reset: bool = False, gds: bool = True) -> list[str]:
    print(f"Memuat data ke {pengaturan.neo4j_uri} dari {pengaturan.cypher_dir}", flush=True)
    if reset:
        kosongkan()
    for f in FILE_DATA:
        jalankan_file(f)
    if gds:
        if (Path(pengaturan.cypher_dir) / FILE_GDS).exists():
            hitung_gds()
        else:
            print(f"  {FILE_GDS} belum ada, GDS dilewati.")
    return verifikasi()


def utama() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Muat data JejakRoyalti ke Neo4j")
    ap.add_argument("--reset", action="store_true", help="kosongkan database sebelum memuat")
    ap.add_argument("--tanpa-gds", action="store_true", help="jangan hitung GDS")
    ap.add_argument("--hanya-gds", action="store_true", help="hanya hitung ulang GDS")
    a = ap.parse_args()
    tunggu_neo4j()
    if a.hanya_gds:
        hitung_gds()
        print("GDS selesai dihitung ulang.")
        return
    masalah = seed(reset=a.reset, gds=not a.tanpa_gds)
    if masalah:
        print("\nGAGAL: ada selisih dengan CSV:\n  - " + "\n  - ".join(masalah))
        raise SystemExit(1)
    print("\nSemua jumlah cocok dengan CSV.")


if __name__ == "__main__":
    utama()
