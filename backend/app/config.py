"""Pengaturan aplikasi dari environment atau file .env di root proyek.

Urutan prioritas: variabel environment > .env. Di Docker, nilai dikirim lewat environment
(mis. NEO4J_URI=bolt://neo4j:7687), jadi .env di root tidak wajib ada.
"""
from datetime import date
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

FOLDER_BACKEND = Path(__file__).resolve().parents[1]
FOLDER_ROOT = FOLDER_BACKEND.parent


class Pengaturan(BaseSettings):
    model_config = SettingsConfigDict(env_file=FOLDER_ROOT / ".env", env_file_encoding="utf-8", extra="ignore")

    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = ""

    openrouter_api_key: str = ""
    llm_base_url: str = "https://openrouter.ai/api/v1"
    llm_model: str = "anthropic/claude-haiku-5.5"
    llm_model_pembanding: str = "openai/gpt-6-luna"
    llm_reasoning_effort: str = "low"
    llm_max_tokens: int = 4000
    llm_max_langkah: int = 6
    llm_timeout_detik: float = 90.0

    tanggal_acuan: date = date(2026, 12, 5)
    auto_seed: bool = True
    cypher_dir: Path = FOLDER_ROOT / "neo4j" / "cypher"
    log_dir: Path = FOLDER_BACKEND / "logs"

    @property
    def bulan_acuan(self) -> str:
        """Bulan data terakhir ("bulan lalu" dari tanggal acuan), mis. 2026-11."""
        t = self.tanggal_acuan
        tahun, bulan = (t.year, t.month - 1) if t.month > 1 else (t.year - 1, 12)
        return f"{tahun:04d}-{bulan:02d}"

    @property
    def llm_siap(self) -> bool:
        return bool(self.openrouter_api_key.strip())


pengaturan = Pengaturan()
