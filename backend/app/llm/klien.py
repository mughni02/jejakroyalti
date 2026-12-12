"""Klien LLM lewat OpenRouter (SDK openai, API kompatibel OpenAI) + pencatatan token & biaya.

- Tidak mengirim `temperature` (sebagian model menolaknya).
- `reasoning.effort` dan `provider.require_parameters` dikirim lewat extra_body.
- Biaya diambil dari `usage.cost` (OpenRouter, dalam kredit = USD); kalau tidak ada, diperkirakan dari harga di bawah.
- Setiap panggilan dicatat ke backend/logs/llm_usage.jsonl.
- SDK openai otomatis mencoba ulang 429/5xx/timeout maksimal 2 kali (max_retries=2).
"""
import json
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

import openai

from ..config import pengaturan

# Harga cadangan per 1 juta token (input, output) — dari daftar model OpenRouter, 5 Des 2026.
HARGA_PER_JUTA = {
    "anthropic/claude-haiku-5.5": (0.10, 0.50),
    "openai/gpt-6-luna": (0.10, 0.50),
    "deepseek/deepseek-v4.1-flash": (0.05, 0.48),
}

_kunci_log = threading.Lock()


class GalatLLM(Exception):
    def __init__(self, pesan: str, status: int = 502):
        super().__init__(pesan)
        self.status = status


@dataclass
class HasilPanggilan:
    pesan: dict                      # pesan asisten utuh (termasuk tool_calls & reasoning_details)
    model: str
    token_masuk: int = 0
    token_keluar: int = 0
    token_penalaran: int = 0
    biaya_usd: float = 0.0
    durasi_detik: float = 0.0
    alasan_selesai: str | None = None
    ekstra: dict = field(default_factory=dict)


def _catat(baris: dict) -> None:
    try:
        pengaturan.log_dir.mkdir(parents=True, exist_ok=True)
        with _kunci_log, open(pengaturan.log_dir / "llm_usage.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(baris, ensure_ascii=False) + "\n")
    except OSError:
        pass  # log gagal tidak boleh menggagalkan jawaban


def biaya_kumulatif() -> dict:
    """Jumlah panggilan dan total biaya dari log (untuk laporan)."""
    total, n = 0.0, 0
    jalur = pengaturan.log_dir / "llm_usage.jsonl"
    if jalur.exists():
        for baris in jalur.read_text(encoding="utf-8").splitlines():
            try:
                total += json.loads(baris).get("biaya_usd") or 0
                n += 1
            except json.JSONDecodeError:
                continue
    return {"panggilan": n, "usd": round(total, 6)}


class KlienLLM:
    def __init__(self):
        if not pengaturan.llm_siap:
            raise GalatLLM("OPENROUTER_API_KEY belum diisi di file .env. Isi dulu lalu jalankan ulang backend.", 503)
        self._c = openai.OpenAI(
            base_url=pengaturan.llm_base_url,
            api_key=pengaturan.openrouter_api_key,
            default_headers={"X-Title": "JejakRoyalti", "X-OpenRouter-Title": "JejakRoyalti"},
            timeout=pengaturan.llm_timeout_detik,
            max_retries=2,
        )

    def panggil(self, model: str, pesan: list[dict], alat: list[dict], tool_choice: str = "auto") -> HasilPanggilan:
        mulai = time.time()
        try:
            r = self._c.chat.completions.create(
                model=model,
                messages=pesan,
                tools=alat,
                tool_choice=tool_choice,
                max_tokens=pengaturan.llm_max_tokens,
                extra_body={
                    "reasoning": {"effort": pengaturan.llm_reasoning_effort},
                    "provider": {"require_parameters": True},
                },
            )
        except openai.AuthenticationError as e:
            raise GalatLLM("API key OpenRouter ditolak (401). Periksa OPENROUTER_API_KEY di .env.", 503) from e
        except openai.RateLimitError as e:
            raise GalatLLM("Terlalu banyak permintaan ke OpenRouter (429), sudah dicoba ulang 2 kali. Tunggu sebentar.", 503) from e
        except openai.APITimeoutError as e:
            raise GalatLLM(f"LLM tidak menjawab dalam {int(pengaturan.llm_timeout_detik)} detik. Coba lagi.", 504) from e
        except openai.APIConnectionError as e:
            raise GalatLLM("Tidak bisa terhubung ke OpenRouter. Periksa koneksi internet.", 503) from e
        except openai.APIStatusError as e:
            kode = e.status_code
            if kode == 402:
                pesan_galat = "Kredit OpenRouter habis (402). Tambah kredit atau naikkan batas kredit API key."
            elif kode == 403:
                pesan_galat = "Permintaan ditolak OpenRouter (403): batas kredit API key tercapai atau diblokir moderasi."
            elif kode == 503:
                pesan_galat = "Tidak ada penyedia model yang memenuhi syarat saat ini (503). Coba lagi atau pakai model pembanding."
            else:
                pesan_galat = f"OpenRouter membalas error {kode}: {getattr(e, 'message', str(e))[:200]}"
            raise GalatLLM(pesan_galat, 502) from e

        durasi = time.time() - mulai
        isi = r.model_dump()
        if isi.get("error") or not r.choices:
            galat = isi.get("error") or {}
            raise GalatLLM(f"OpenRouter mengembalikan error: {galat.get('message', 'respons tanpa pilihan jawaban')}", 502)

        usage = isi.get("usage") or {}
        masuk = usage.get("prompt_tokens") or 0
        keluar = usage.get("completion_tokens") or 0
        penalaran = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
        biaya = usage.get("cost")
        if biaya is None:
            h_in, h_out = HARGA_PER_JUTA.get(model, (0.10, 0.50))
            biaya = (masuk * h_in + keluar * h_out) / 1_000_000

        pesan_asisten = isi["choices"][0]["message"]
        # simpan utuh (termasuk reasoning_details) tetapi tanpa field kosong
        pesan_asisten = {k: v for k, v in pesan_asisten.items() if v is not None or k == "content"}
        pesan_asisten["role"] = "assistant"

        _catat({
            "waktu": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "model": model,
            "model_dipakai": isi.get("model"),
            "token_masuk": masuk,
            "token_keluar": keluar,
            "token_penalaran": penalaran,
            "biaya_usd": round(float(biaya), 6),
            "durasi_detik": round(durasi, 2),
            "tool_calls": len(pesan_asisten.get("tool_calls") or []),
        })
        return HasilPanggilan(
            pesan=pesan_asisten, model=model, token_masuk=masuk, token_keluar=keluar, token_penalaran=penalaran,
            biaya_usd=float(biaya), durasi_detik=durasi, alasan_selesai=isi["choices"][0].get("finish_reason"),
        )
