"""
fetch_laguqa.py - Ambil lagu daerah & nasional dari dataset LaguQA (Kaggle) untuk JejakRoyalti.

Sumber : LaguQA - https://www.kaggle.com/datasets/ireddragonicy/laguqa
         Lisensi CC BY-NC 4.0 (wajib menyebut sumber, nonkomersial).
         Hendianto, M. F. (2026). LaguQA: benchmark pengetahuan lagu Indonesia untuk model bahasa.
         Data diturunkan dari buku "Koleksi Lengkap Lagu-Lagu Daerah & Wajib Nasional" (Tim Pustaka Baru, 2025).
Input  : scripts/daftar_laguqa.csv  (laguqa_id, judul) - lagu yang dipilih
Output : data/asli/laguqa_lagu.csv
Cache  : data/raw/kaggle/laguqa.zip

Lirik dan notasi TIDAK diambil (tidak diperlukan dan berhak cipta). Yang diambil hanya metadata:
judul, jenis lagu, pencipta tercetak, daerah asal, golongan hak, halaman buku.

Jalankan:  python scripts/fetch_laguqa.py
"""
from __future__ import annotations

import csv
import io
import re
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ZIP = ROOT / "data" / "raw" / "kaggle" / "laguqa.zip"
PILIHAN = ROOT / "scripts" / "daftar_laguqa.csv"
OUT = ROOT / "data" / "asli" / "laguqa_lagu.csv"
URL = "https://www.kaggle.com/api/v1/datasets/download/ireddragonicy/laguqa"
USER_AGENT = "JejakRoyalti-StudentProject/0.1 (educational prototype)"


def unduh() -> None:
    if ZIP.exists():
        return
    ZIP.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        ZIP.write_bytes(resp.read())
    print(f"Diunduh: {ZIP} ({ZIP.stat().st_size:,} byte)")


def rapikan_daerah(asal: str) -> str:
    """'Sumatera Utara / Tapanuli' -> 'Sumatera Utara'; 'Papua barat' -> 'Papua Barat'."""
    asal = re.split(r"[/,]", asal or "")[0].strip()
    return " ".join(k.capitalize() if k.islower() else k for k in asal.split())


def main() -> None:
    unduh()
    with zipfile.ZipFile(ZIP) as z:
        sumber = {r["id"]: r for r in csv.DictReader(io.StringIO(z.read("laguqa.csv").decode("utf-8")))}
    with PILIHAN.open(encoding="utf-8", newline="") as f:
        pilihan = list(csv.DictReader(f))

    hasil = []
    for p in pilihan:
        r = sumber[p["laguqa_id"]]
        if r["title_unique"] != p["judul"]:
            raise SystemExit(f"Judul tidak cocok untuk id {p['laguqa_id']}: {r['title_unique']!r} != {p['judul']!r}")
        berpencipta = r["rights_class"] == "pencipta dicantumkan"
        hasil.append({
            "lagu_id": f"laguqa-{r['id']}",
            "judul": r["title_unique"],
            "kategori": "daerah" if r["song_type"] == "Daerah" else "nasional",
            "pencipta": r["composer"],
            "daerah": rapikan_daerah(r["origin"]),
            "status_hak": "berpencipta" if berpencipta else "ekspresi_budaya_tradisional",
            "halaman_buku": r["book_page"],
            "sumber": "laguqa",
        })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(hasil[0].keys()))
        w.writeheader()
        w.writerows(hasil)
    ebt = sum(h["status_hak"] == "ekspresi_budaya_tradisional" for h in hasil)
    print(f"Selesai: {len(hasil)} lagu ({ebt} ekspresi budaya tradisional, {len(hasil) - ebt} berpencipta) -> {OUT}")


if __name__ == "__main__":
    main()
