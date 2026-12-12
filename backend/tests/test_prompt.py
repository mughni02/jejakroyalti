"""Semua contoh Cypher di prompt harus valid dan tidak sama dengan 3 pertanyaan uji."""
import pytest

from app.db import satu
from app.llm.prompt import CONTOH, prompt_sistem
from app.llm.validasi import jalankan_aman
from tests.conftest import butuh_neo4j

KUNCI = {"Lagu": ("lagu_id", "judul"), "Musisi": ("musisi_id", "nama"), "Label": ("label_id", "nama"),
         "Pengguna": ("pengguna_id", "nama")}


def test_prompt_berisi_bagian_wajib():
    p = prompt_sistem()
    for bagian in ("COVER_DARI]->(Rekaman)", "Maksud pertanyaan", "Langkah penelusuran", "estimasi_royalti", "2026-12-05"):
        assert bagian in p
    assert 8 <= len(CONTOH) <= 10


def test_contoh_bukan_pertanyaan_uji():
    teks = " ".join(c["pertanyaan"] for c in CONTOH)
    for terlarang in ("Bengawan Solo", "Kopi Kampus Tuah Madani", "Rekam Teduh"):
        assert terlarang not in teks


@butuh_neo4j
@pytest.mark.parametrize("contoh", [c for c in CONTOH if c["cypher"]], ids=lambda c: c["operasi"])
def test_contoh_cypher_berjalan(contoh):
    params = {}
    for p, (label, nama) in contoh["cari"].items():
        k_id, k_nama = KUNCI[label]
        h = satu(f"MATCH (n:{label}) WHERE n.{k_nama} = $nama RETURN n.{k_id} AS id", nama=nama)
        assert h, f"{label} '{nama}' tidak ada di data"
        params[p] = h["id"]
    kolom, baris, _ = jalankan_aman(contoh["cypher"], params)   # lewat validator yang sama dengan LLM
    assert kolom and baris, f"contoh {contoh['operasi']} tidak menghasilkan baris"
