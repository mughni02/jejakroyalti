"""Pengaturan bersama untuk tes.

- Tes tidak pernah memanggil OpenRouter (agen diuji dengan klien LLM palsu).
- Tes yang butuh Neo4j otomatis dilewati kalau Neo4j tidak berjalan.
"""
import os

os.environ.setdefault("AUTO_SEED", "false")

import pytest  # noqa: E402

from app.db import driver  # noqa: E402


def _neo4j_hidup() -> bool:
    try:
        driver().verify_connectivity()
        return True
    except Exception:
        return False


NEO4J_HIDUP = _neo4j_hidup()
butuh_neo4j = pytest.mark.skipif(not NEO4J_HIDUP, reason="Neo4j tidak berjalan (docker compose up -d neo4j)")
