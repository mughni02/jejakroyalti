"""Agen "Tanya Royalti": loop tool calling manual, maksimal LLM_MAX_LANGKAH langkah.

Alur: pertanyaan → LLM (prompt sistem) → [alat → hasil → LLM]* → jawaban akhir.
- Pesan asisten disimpan UTUH ke riwayat (tool_calls, reasoning_details).
- Satu pesan role "tool" per tool_call_id. Error alat dikirim balik agar model memperbaiki.
- Kalau langkah habis, minta jawaban akhir tanpa alat (tools tetap dikirim, tool_choice="none").
"""
import json
import time

from ..config import pengaturan
from ..graf import PengumpulGraf
from . import alat as modul_alat
from . import bukti
from .klien import KlienLLM
from .prompt import prompt_sistem

MAKS_ISI_TOOL = 14_000      # karakter maksimum hasil alat yang dikirim ke LLM
MAKS_RIWAYAT = 3            # jumlah tanya-jawab sebelumnya yang ikut dikirim


def _pesan_riwayat(riwayat: list[dict]) -> list[dict]:
    """Tanya-jawab sebelumnya (maks. 3) agar pertanyaan lanjutan bisa dijawab.

    Konteks langkah & Cypher ditaruh SEBELUM jawaban dalam blok bertanda supaya model tahu itu catatan sistem,
    bukan bagian jawaban yang perlu dikoreksi. Query fulltext pencarian entitas tidak ikut (hemat token).
    """
    pesan = []
    for r in (riwayat or [])[-MAKS_RIWAYAT:]:
        konteks = []
        if r.get("langkah"):
            konteks.append("Langkah alat: " + " | ".join(s[:200] for s in r["langkah"][:6]))
        cy = [c[:700] for c in (r.get("cypher") or []) if c and "db.index.fulltext" not in c][:2]
        if cy:
            konteks.append("Cypher utama:\n" + "\n---\n".join(cy))
        isi = (r.get("jawaban") or "")[:3000]
        if konteks:
            isi = "[Catatan sistem tentang jawaban ini — " + "\n".join(konteks) + "]\n\n" + isi
        pesan.append({"role": "user", "content": r.get("pertanyaan") or ""})
        pesan.append({"role": "assistant", "content": isi})
    return pesan


def _argumen(tc: dict) -> tuple[dict, str | None]:
    teks = (tc.get("function") or {}).get("arguments") or "{}"
    try:
        nilai = json.loads(teks) if teks.strip() else {}
    except json.JSONDecodeError:
        return {}, f"Argumen bukan JSON yang valid: {teks[:200]}"
    if not isinstance(nilai, dict):
        return {}, "Argumen harus berupa objek JSON."
    return nilai, None


def jawab(pertanyaan: str, model: str | None = None, riwayat: list[dict] | None = None, klien=None) -> dict:
    klien = klien or KlienLLM()
    model = model or pengaturan.llm_model
    pesan = [{"role": "system", "content": prompt_sistem()}, *_pesan_riwayat(riwayat), {"role": "user", "content": pertanyaan}]

    langkah: list[dict] = []
    cypher: list[str] = []
    tabel = None
    graf = PengumpulGraf()
    sumber_graf = None            # 'query' | 'royalti' | 'otomatis'
    bahan_ids: list[str] = []
    bahan_teks: list[str] = []
    biaya = {"token_masuk": 0, "token_keluar": 0, "usd": 0.0, "panggilan": 0}
    mulai = time.time()

    def catat_biaya(h):
        biaya["token_masuk"] += h.token_masuk
        biaya["token_keluar"] += h.token_keluar
        biaya["usd"] += h.biaya_usd
        biaya["panggilan"] += 1

    jawaban = None
    for _ in range(max(1, pengaturan.llm_max_langkah)):
        h = klien.panggil(model, pesan, modul_alat.DEFINISI_ALAT, "auto")
        catat_biaya(h)
        pesan.append(h.pesan)
        panggilan_alat = h.pesan.get("tool_calls") or []
        if not panggilan_alat:
            jawaban = h.pesan.get("content") or ""
            if not jawaban.strip() and h.alasan_selesai == "length":
                jawaban = "Jawaban terpotong karena batas token. Coba pertanyaan yang lebih spesifik."
            break
        for tc in panggilan_alat:
            nama = (tc.get("function") or {}).get("name", "")
            arg, galat_arg = _argumen(tc)
            if galat_arg:
                hasil_llm, ui, galat = {"error": galat_arg}, {"ringkasan": "argumen tidak valid"}, galat_arg
            else:
                hasil_llm, ui, galat = modul_alat.jalankan(nama, arg)
            langkah.append({
                "no": len(langkah) + 1,
                "alat": nama,
                "argumen": arg,
                "ringkasan": ui.get("ringkasan", ""),
                "error": galat,
            })
            if ui.get("cypher"):
                for q in ui["cypher"] if isinstance(ui["cypher"], list) else [ui["cypher"]]:
                    if nama != "cari_entitas" or not cypher:  # cari_entitas cukup sekali ditampilkan
                        cypher.append(q)
            if ui.get("tabel") and ui["tabel"].get("baris"):
                tabel = ui["tabel"]
            if ui.get("nilai_graf"):
                graf.tambah(ui["nilai_graf"])
                if len(graf.node) and sumber_graf is None:
                    sumber_graf = ui.get("sumber_graf", "query")
            bahan_ids += ui.get("bukti_ids") or []
            bahan_teks += ui.get("bukti_teks") or []
            isi = json.dumps(hasil_llm, ensure_ascii=False, default=str)
            if len(isi) > MAKS_ISI_TOOL:
                isi = isi[:MAKS_ISI_TOOL] + ' …[dipotong]"}'
            pesan.append({"role": "tool", "tool_call_id": tc.get("id"), "content": isi})

    if jawaban is None:
        pesan.append({
            "role": "user",
            "content": "Batas langkah alat sudah habis. Susun jawaban akhir HANYA dari hasil alat di atas dengan format "
            "yang diminta, dan sebutkan bagian yang belum terjawab.",
        })
        h = klien.panggil(model, pesan, modul_alat.DEFINISI_ALAT, "none")
        catat_biaya(h)
        jawaban = h.pesan.get("content") or "Maaf, jawaban tidak bisa disusun."

    biaya["usd"] = round(biaya["usd"], 6)

    # Query mengembalikan node tanpa relasinya → lengkapi dengan relasi di antara node-node itu
    if sumber_graf == "query" and graf.node:
        try:
            graf.tambah(bukti.relasi_antar(list(graf.eid_ke_id)))
        except Exception:
            pass

    # Tidak ada node dari query/royalti → cari dari ID parameter dan nama di hasil (gagal tidak boleh merusak jawaban)
    if not graf.node and (bahan_ids or bahan_teks):
        try:
            graf.tambah(bukti.baris_dari_hasil(bahan_ids, bahan_teks))
            sumber_graf = "otomatis" if graf.node else None
        except Exception:
            sumber_graf = None

    return {
        "jawaban": jawaban,
        "model": model,
        "langkah": langkah,
        "cypher": cypher,
        "tabel": tabel,
        "elements": graf.elements(),
        "bukti": {"sumber": sumber_graf} if graf.node else None,
        "biaya": biaya,
        "durasi_detik": round(time.time() - mulai, 1),
    }
