"""Loop agen diuji dengan klien LLM PALSU (tidak memanggil OpenRouter, tanpa biaya)."""
import json

from app.config import pengaturan
from app.llm import agen
from app.llm import alat as modul_alat
from app.llm.klien import HasilPanggilan


def _tool_call(i, nama, arg):
    return {"id": f"call_{i}", "type": "function", "function": {"name": nama, "arguments": json.dumps(arg)}}


class KlienPalsu:
    """Mengembalikan respons berurutan dan merekam pesan yang dikirim."""

    def __init__(self, urutan):
        self.urutan = list(urutan)
        self.panggilan = []

    def panggil(self, model, pesan, alat, tool_choice="auto"):
        self.panggilan.append({"pesan": [dict(p) for p in pesan], "tool_choice": tool_choice, "alat": alat})
        isi = self.urutan.pop(0)
        return HasilPanggilan(pesan={"role": "assistant", **isi}, model=model, token_masuk=1000, token_keluar=100,
                              biaya_usd=0.0002)


def _alat_palsu(nama, arg):
    if nama == "cari_entitas":
        return {"kandidat": [{"label": "Lagu", "id": "L1", "nama": "Kangen"}]}, {"ringkasan": "1 kandidat", "cypher": "CALL db…"}, None
    if nama == "jalankan_cypher":
        if "SALAH" in arg.get("query", ""):
            return {"error": "Sintaks Cypher salah"}, {"ringkasan": "gagal", "cypher": arg["query"]}, "Sintaks Cypher salah"
        return {"kolom": ["n"], "baris": [{"n": 6}]}, {
            "ringkasan": "1 baris", "cypher": arg["query"], "tabel": {"kolom": ["n"], "baris": [[6]], "terpotong": False},
        }, None
    return {"error": "?"}, {}, "?"


def test_loop_alat_lalu_jawaban(monkeypatch):
    monkeypatch.setattr(modul_alat, "jalankan", _alat_palsu)
    k = KlienPalsu([
        {"content": None, "tool_calls": [_tool_call(1, "cari_entitas", {"teks": "kangen"})],
         "reasoning_details": [{"type": "reasoning.encrypted", "data": "abc"}]},
        {"content": None, "tool_calls": [_tool_call(2, "jalankan_cypher", {"query": "MATCH SALAH"}),
                                         _tool_call(3, "jalankan_cypher", {"query": "MATCH (n) RETURN 6 AS n"})]},
        {"content": "### Hasil\nAda **6** cover."},
    ])
    h = agen.jawab("Berapa cover lagu Kangen?", klien=k)

    assert h["jawaban"].endswith("Ada **6** cover.")
    assert [l["alat"] for l in h["langkah"]] == ["cari_entitas", "jalankan_cypher", "jalankan_cypher"]
    assert h["langkah"][1]["error"] == "Sintaks Cypher salah"
    assert h["tabel"] == {"kolom": ["n"], "baris": [[6]], "terpotong": False}
    assert "MATCH (n) RETURN 6 AS n" in h["cypher"]
    assert h["biaya"]["panggilan"] == 3 and h["biaya"]["token_masuk"] == 3000
    assert abs(h["biaya"]["usd"] - 0.0006) < 1e-9

    # riwayat panggilan ke-3: pesan asisten utuh (reasoning_details) + satu pesan tool per tool_call_id
    pesan3 = k.panggilan[2]["pesan"]
    asisten1 = next(p for p in pesan3 if p["role"] == "assistant")
    assert asisten1["reasoning_details"][0]["data"] == "abc"
    tool_ids = [p["tool_call_id"] for p in pesan3 if p["role"] == "tool"]
    assert tool_ids == ["call_1", "call_2", "call_3"]
    assert "error" in next(p for p in pesan3 if p.get("tool_call_id") == "call_2")["content"]
    assert all(c["alat"] for c in k.panggilan)          # tools selalu dikirim


def test_batas_langkah_minta_jawaban_akhir(monkeypatch):
    monkeypatch.setattr(modul_alat, "jalankan", _alat_palsu)
    monkeypatch.setattr(pengaturan, "llm_max_langkah", 2)
    k = KlienPalsu([
        {"content": None, "tool_calls": [_tool_call(1, "cari_entitas", {"teks": "a"})]},
        {"content": None, "tool_calls": [_tool_call(2, "cari_entitas", {"teks": "b"})]},
        {"content": "Jawaban akhir dari data yang ada."},
    ])
    h = agen.jawab("tes", klien=k)
    assert h["jawaban"] == "Jawaban akhir dari data yang ada."
    assert len(k.panggilan) == 3
    assert k.panggilan[-1]["tool_choice"] == "none"
    assert "Batas langkah" in k.panggilan[-1]["pesan"][-1]["content"]


def test_argumen_json_rusak_dikirim_balik(monkeypatch):
    monkeypatch.setattr(modul_alat, "jalankan", _alat_palsu)
    rusak = {"id": "call_x", "type": "function", "function": {"name": "jalankan_cypher", "arguments": "{query: tanpa kutip"}}
    k = KlienPalsu([{"content": None, "tool_calls": [rusak]}, {"content": "ok"}])
    h = agen.jawab("tes", klien=k)
    assert h["langkah"][0]["error"].startswith("Argumen bukan JSON")
    assert h["jawaban"] == "ok"


def test_riwayat_percakapan_ikut_dikirim(monkeypatch):
    k = KlienPalsu([{"content": "Penjelasan langkah sebelumnya."}])
    agen.jawab(
        "jelaskan maksud pertanyaan dan langkahnya",
        klien=k,
        riwayat=[{"pertanyaan": "Q lama", "jawaban": "Jawaban lama", "cypher": ["MATCH (x) RETURN x"]}],
    )
    pesan = k.panggilan[0]["pesan"]
    assert [p["role"] for p in pesan] == ["system", "user", "assistant", "user"]
    assert "MATCH (x) RETURN x" in pesan[2]["content"]


def test_definisi_alat_lengkap():
    nama = [a["function"]["name"] for a in modul_alat.DEFINISI_ALAT]
    assert nama == ["cari_entitas", "jalankan_cypher", "estimasi_royalti"]
    assert modul_alat.kueri_fuzzy("Kangen (Ku)") == r"Kangen^2 Kangen~1 \(Ku\)^2 \(Ku\)~1"
