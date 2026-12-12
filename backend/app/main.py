"""Aplikasi FastAPI JejakRoyalti.

Jalankan (dari folder backend):  uvicorn app.main:app --reload   → http://localhost:8000/docs
"""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from neo4j.exceptions import AuthError, ServiceUnavailable, SessionExpired

from . import db, seed
from .config import pengaturan
from .routers import analitik, jalur, kelola, lagu, pengguna, statistik, tanya, umum

log = logging.getLogger("jejakroyalti")


def _seed_jika_kosong() -> None:
    seed.tunggu_neo4j(batas_detik=180)
    if seed.database_kosong():
        log.warning("Database Neo4j kosong: memuat data otomatis (AUTO_SEED=true)…")
        masalah = seed.seed(reset=False, gds=True)
        if masalah:
            log.error("Seeder selesai dengan selisih: %s", masalah)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if pengaturan.auto_seed:
        try:
            await asyncio.to_thread(_seed_jika_kosong)
        except (Exception, SystemExit) as e:  # aplikasi tetap jalan; /api/kesehatan menunjukkan masalahnya
            log.error("Auto-seed gagal: %s", e)
    yield
    db.tutup()


app = FastAPI(
    title="JejakRoyalti API",
    description="Penelusuran hak royalti lagu, cover, dan sampling (Neo4j + LLM). Data lisensi, pemutaran, "
    "sengketa, dan nilai rupiah adalah simulasi.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ServiceUnavailable)
@app.exception_handler(SessionExpired)
async def neo4j_mati(request: Request, exc: Exception):
    return JSONResponse(status_code=503, content={
        "detail": "Neo4j tidak bisa dihubungi. Jalankan `docker compose up -d neo4j` lalu coba lagi."})


@app.exception_handler(AuthError)
async def neo4j_ditolak(request: Request, exc: Exception):
    return JSONResponse(status_code=503, content={
        "detail": "Login ke Neo4j ditolak. Periksa NEO4J_USER/NEO4J_PASSWORD di .env."})


api = APIRouter(prefix="/api")
for r in (umum, lagu, pengguna, jalur, statistik, analitik, kelola, tanya):
    api.include_router(r.router)
app.include_router(api)
