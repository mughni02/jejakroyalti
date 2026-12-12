"""POST /api/tanya — chat "Tanya Royalti" (LLM → Cypher baca-saja → jawaban)."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..config import pengaturan
from ..llm import agen
from ..llm.klien import GalatLLM

router = APIRouter(tags=["tanya"])


class Riwayat(BaseModel):
    pertanyaan: str = Field(max_length=2000)
    jawaban: str = Field(default="", max_length=20_000)
    cypher: list[str] = Field(default_factory=list, max_length=8)
    langkah: list[str] = Field(default_factory=list, max_length=10)


class Tanya(BaseModel):
    pertanyaan: str = Field(min_length=3, max_length=2000)
    model: str | None = None
    riwayat: list[Riwayat] = Field(default_factory=list, max_length=6)


@router.post("/tanya")
def tanya(b: Tanya):
    model = b.model or pengaturan.llm_model
    diizinkan = {pengaturan.llm_model, pengaturan.llm_model_pembanding}
    if model not in diizinkan:
        raise HTTPException(422, f"Model tidak diizinkan. Pilih salah satu: {', '.join(sorted(diizinkan))}.")
    try:
        return agen.jawab(b.pertanyaan.strip(), model, [r.model_dump() for r in b.riwayat])
    except GalatLLM as e:
        raise HTTPException(e.status, str(e)) from e
