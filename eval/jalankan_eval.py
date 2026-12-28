"""Evaluasi 3 pertanyaan uji (docs/RANCANGAN.md §13).

Cara pakai (Neo4j dan backend harus jalan):
  python eval/jalankan_eval.py --hanya-acuan     # hitung kunci jawaban saja, gratis
  python eval/jalankan_eval.py                   # 5x per pertanyaan dengan model utama (memakai kredit LLM)
  python eval/jalankan_eval.py --model openai/gpt-6-luna --run 1
  python eval/jalankan_eval.py --nilai-ulang eval/hasil/run_....jsonl   # nilai ulang tanpa memanggil LLM

Hasil ada di eval/hasil/. Penilaian otomatis hanya mengecek apakah fakta kunci muncul di jawaban; kolom
"Narasi setia pada data?" tetap harus dinilai manual oleh kelompok.
"""
import argparse
import json
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import httpx
import yaml

AKAR = Path(__file__).resolve().parent.parent
HASIL = AKAR / "eval" / "hasil"
sys.path.insert(0, str(AKAR / "backend"))
from app.db import driver  # noqa: E402  (membaca .env lewat app.config, isinya tidak ditampilkan)


# ---------------------------------------------------------------- kunci jawaban
def baca(cypher: str, params: dict) -> list[dict]:
    with driver().session(default_access_mode="READ") as s:
        return [dict(r) for r in s.run(cypher, params)]


def hitung_acuan(daftar: list[dict], api: str) -> dict:
    acuan = {}
    for q in daftar:
        hasil = {nama: baca(c, q.get("parameter", {})) for nama, c in q["cypher_acuan"].items()}
        if q.get("acuan_royalti"):
            pid = hasil["lisensi"][0]["pengguna_id"]
            r = httpx.get(f"{api}/pengguna/{pid}/royalti", params={"bulan": q["parameter"]["bulan"]}, timeout=60)
            r.raise_for_status()
            d = r.json()
            teratas = {}
            for p in sorted(d["penerima"], key=lambda p: -p["nominal_rp"]):
                teratas.setdefault(p["peran"], []).append({k: p[k] for k in ("nama", "nominal_rp", "lmk")})
            hasil["royalti"] = {
                "ringkasan": d["ringkasan"],
                "per_lmk": d["per_lmk"],
                "teratas": {peran: daftar_p[:3] for peran, daftar_p in teratas.items()},
            }
        acuan[q["id"]] = hasil
    return acuan


# ---------------------------------------------------------------- fakta kunci
def rapikan(teks: str) -> str:
    """Samakan penulisan: huruf kecil, tanpa markdown, "Rp 1.234" -> "rp1234"."""
    t = teks.lower()
    t = re.sub(r"[*_`#|]", " ", t)
    t = re.sub(r"(?<=\d)[.,](?=\d{3}(?!\d))", "", t)
    t = re.sub(r"rp\.?\s+(?=\d)", "rp", t)
    return re.sub(r"\s+", " ", t)


def angka(n, kata: tuple[str, ...], jarak: int = 60):
    """Angka n berdiri sendiri dan dekat salah satu kata kunci."""
    pola = re.compile(rf"(?<![\d.,])(rp)?{int(n)}(?![\d]|[.,]\d)")

    def cek(t: str) -> bool:
        return any(any(k in t[max(0, m.start() - jarak): m.end() + jarak] for k in kata) for m in pola.finditer(t))

    return cek


def salah_satu(*teks: str):
    return lambda t: any(x.lower() in t for x in teks if x)


def semua(*teks: str):
    return lambda t: all(x.lower() in t for x in teks)


KATA_KELUHAN = {
    "cover_tanpa_lisensi": ("tanpa lisensi", "tanpa izin", "belum berlisensi", "tidak berizin"),
    "pengguna_tanpa_lisensi": ("tanpa lisensi", "belum berlisensi"),
    "sampling_tanpa_izin": ("sampling", "disampling", "sampel"),
    "kredit_tidak_dicantumkan": ("kredit", "tidak dicantumkan", "tanpa mencantumkan", "nama pencipta"),
    "lirik_diubah": ("lirik",),
    "asal_daerah_tidak_dicantumkan": ("asal daerah",),
}


def fakta(qid: str, a: dict) -> list[tuple]:
    """Daftar (nama fakta, nilai acuan yang ditampilkan, fungsi cek) yang diturunkan dari hasil Cypher acuan."""
    if qid == "Q1":
        j, baris = a["jumlah"][0], a["tanpa_lisensi"]
        daftar = [
            ("Jumlah cover", j["jumlah_cover"], angka(j["jumlah_cover"], ("cover", "kali", "versi"))),
            ("Generasi terdalam", j["generasi_terdalam"],
             angka(j["generasi_terdalam"], ("generasi", "tingkat", "lapis", "level", "kedalaman", "rantai", "hop"))),
        ]
        for b in baris:
            daftar.append((f"Cover tanpa lisensi: {b['cover']}", ", ".join(b["penyanyi"]),
                           salah_satu(b["cover"], *b["penyanyi"])))
            daftar.append(("Jumlah putar November cover itu", b["putar_bulan"],
                           angka(b["putar_bulan"], ("putar", "kali", "diputar"))))
        return daftar
    if qid == "Q2":
        r = a["royalti"]
        dana = r["ringkasan"]["dana_rp"]
        daftar = [("Dana royalti bulan itu (Rp)", dana, angka(dana, ("rp", "dana", "royalti"), 80))]
        for peran, label in (("pencipta", "Pencipta"), ("pelaku", "Penyanyi"), ("produser", "Label")):
            p = r["teratas"][peran]
            if p[0]["nama"].startswith("Negara") and len(p) > 1:  # lagu daerah dipegang negara: terima dua-duanya
                nama, nominal = [p[0]["nama"].split(" (")[0], p[1]["nama"]], [p[0]["nominal_rp"], p[1]["nominal_rp"]]
            else:
                nama, nominal = [p[0]["nama"]], [p[0]["nominal_rp"]]
            daftar.append((f"{label} bagian terbesar", f"{nama[-1]} (Rp{nominal[-1]})", salah_satu(*nama)))
            # di tabel, "Rp" sering hanya ada di judul kolom: nominal cukup dekat nama penerimanya atau "rp"
            daftar.append((f"Nominal {label.lower()} terbesar", nominal[-1],
                           lambda t, ns=nama, ms=nominal: any(angka(m, ("rp", n.lower()), 120)(t)
                                                              for n, m in zip(ns, ms))))
        lmk = [x["lmk"] for x in r["per_lmk"][:3]]
        daftar.append(("LMK penyalur", ", ".join(lmk), semua(*[x.replace("LMK ", "") for x in lmk])))
        return daftar
    if qid == "Q3":
        p = a["pencipta"][0]
        kategori = sorted({b["kategori"] for b in a["keluhan"]})
        antara = sorted({s for jalur in a["jalur"] for s, j in zip(jalur["simpul"][1:-1], jalur["jenis_simpul"][1:-1])
                         if j == "Musisi"})
        daftar = [
            ("Pencipta paling berpengaruh", p["pencipta"], salah_satu(p["pencipta"])),
            ("Komunitas", f"{p['komunitas']} ({p['genre_komunitas']})",
             salah_satu(p["genre_komunitas"], f"komunitas {p['komunitas']}", f"komunitas ke-{p['komunitas']}")),
        ]
        for k in kategori:
            daftar.append((f"Keluhan: {k.replace('_', ' ')}", k, salah_satu(*KATA_KELUHAN.get(k, (k,)))))
        daftar.append(("Perantara di jalur terpendek", " / ".join(antara), salah_satu(*antara)))
        daftar.append(("Panjang jalur", a["jalur"][0]["hop"], angka(a["jalur"][0]["hop"], ("hop", "lompatan", "langkah", "relasi"), 30)))
        return daftar
    raise ValueError(qid)


def nilai(qid: str, acuan: dict, respons: dict) -> dict:
    teks = rapikan(respons.get("jawaban", ""))
    cek = {nama: bool(f(teks)) for nama, _, f in fakta(qid, acuan[qid])}
    langkah = respons.get("langkah") or []
    galat = [l["error"] for l in langkah if l.get("error")]
    kueri = sum(1 for l in langkah if not l.get("error"))
    cypher_ok = "✅" if kueri and not galat else "⚠️" if kueri else "❌"
    benar = sum(cek.values())
    data = "sama" if benar == len(cek) else "sebagian" if benar else "salah"
    return {"cypher": cypher_ok, "galat_alat": galat, "fakta": cek, "benar": benar, "dari": len(cek), "data": data}


# ---------------------------------------------------------------- menjalankan
def jalankan(daftar, acuan, api, model, n, batas, berkas):
    kunci = threading.Lock()
    total = 0.0

    def satu(q, ke):
        nonlocal total
        if total >= batas:
            return
        catat = {"id": q["id"], "run": ke, "waktu": datetime.now().isoformat(timespec="seconds"), "model": model}
        try:
            r = httpx.post(f"{api}/tanya", json={"pertanyaan": q["teks"], "model": model}, timeout=300)
            r.raise_for_status()
            catat["respons"] = r.json()
        except Exception as e:  # dicatat sebagai run gagal, tidak diulang supaya hemat
            catat["galat"] = f"{type(e).__name__}: {getattr(getattr(e, 'response', None), 'text', e)}"[:400]
        with kunci:
            total += ((catat.get("respons") or {}).get("biaya") or {}).get("usd") or 0
            with berkas.open("a", encoding="utf-8") as f:
                f.write(json.dumps(catat, ensure_ascii=False) + "\n")
            ringkas = nilai(q["id"], acuan, catat["respons"]) if "respons" in catat else None
            print(q["id"], f"run {ke}:", f"{ringkas['benar']}/{ringkas['dari']} fakta" if ringkas else catat["galat"],
                  f"| total ${total:.4f}", flush=True)

    with ThreadPoolExecutor(max_workers=3) as pool:
        for ke in range(1, n + 1):
            for q in daftar:
                pool.submit(satu, q, ke)


# ---------------------------------------------------------------- laporan
def laporan(daftar, acuan, runs, model) -> str:
    baris = [f"# Laporan evaluasi 3 pertanyaan uji — `{model}`", "",
             f"Dibuat {datetime.now():%Y-%m-%d %H:%M}. Kunci jawaban: `eval/hasil/acuan.json` (Cypher langsung ke Neo4j).",
             "Penilaian otomatis mengecek fakta kunci di teks jawaban. Kolom Cypher hanya berarti kueri bisa dijalankan, "
             "belum tentu logikanya benar. Kolom **Narasi setia pada data?** diisi manual "
             "oleh kelompok. Data lisensi, pemutaran, sengketa, dan nilai rupiah adalah simulasi.", "",
             "| Pertanyaan | Cypher jalan tanpa error? | Data cocok dengan acuan? | Narasi setia pada data? | Konsistensi | Biaya rata-rata | Waktu rata-rata |",
             "|---|---|---|---|---|---|---|"]
    rincian = []
    for q in daftar:
        r = [x for x in runs if x["id"] == q["id"]]
        if not r:
            continue
        ok = [x for x in r if "respons" in x]
        n = [nilai(q["id"], acuan, x["respons"]) for x in ok]
        lengkap = sum(1 for x in n if x["data"] == "sama")
        sebagian = sum(1 for x in n if x["data"] == "sebagian")
        cypher = f"✅ {sum(x['cypher'] == '✅' for x in n)}, ⚠️ {sum(x['cypher'] == '⚠️' for x in n)}, ❌ {sum(x['cypher'] == '❌' for x in n) + len(r) - len(ok)}"
        fakta_total = sum(x["benar"] for x in n), sum(x["dari"] for x in n)
        biaya = sum((x["respons"].get("biaya") or {}).get("usd") or 0 for x in ok)
        detik = sum(x["respons"].get("durasi_detik") or 0 for x in ok) / max(1, len(ok))
        baris.append(f"| {q['id']} | {cypher} | sama {lengkap}, sebagian {sebagian}, salah/gagal {len(r) - lengkap - sebagian} "
                     f"(fakta {fakta_total[0]}/{fakta_total[1]}) | _(isi manual)_ | {lengkap}/{len(r)} | ${biaya / max(1, len(ok)):.4f} | {detik:.1f} dtk |")
        rincian += ["", f"## {q['id']}", "", f"> {q['teks']}", "", "| Fakta kunci | Acuan | Muncul di jawaban |", "|---|---|---|"]
        for nama, tampil, _ in fakta(q["id"], acuan[q["id"]]):
            rincian.append(f"| {nama} | {tampil} | {sum(x['fakta'][nama] for x in n)}/{len(r)} |")
        for x in r:
            rincian += ["", f"### {q['id']} run {x['run']}"]
            if "galat" in x:
                rincian.append(f"Gagal: `{x['galat']}`")
                continue
            s = x["respons"]
            nl = nilai(q["id"], acuan, s)
            alat = ", ".join(l["alat"] + (" (error)" if l.get("error") else "") for l in s.get("langkah") or [])
            rincian += [f"Fakta {nl['benar']}/{nl['dari']}; alat: {alat or 'tidak ada'}; "
                        f"${(s.get('biaya') or {}).get('usd', 0):.4f}; {s.get('durasi_detik')} dtk.", "",
                        "<details><summary>Jawaban dan Cypher</summary>", "", s.get("jawaban", ""), ""]
            rincian += [f"```cypher\n{c.strip()}\n```" for c in s.get("cypher") or []]
            rincian += ["", "</details>"]
    biaya = sum(((x.get("respons") or {}).get("biaya") or {}).get("usd") or 0 for x in runs)
    baris += ["", f"Total biaya evaluasi ini: **${biaya:.4f}** ({len(runs)} run)."]
    return "\n".join(baris + rincian) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="http://localhost:8000/api")
    ap.add_argument("--model", default="anthropic/claude-haiku-5.5")
    ap.add_argument("--run", type=int)
    ap.add_argument("--batas-biaya", type=float, default=0.40, help="berhenti kalau biaya mencapai nilai ini (USD)")
    ap.add_argument("--hanya-acuan", action="store_true")
    ap.add_argument("--nilai-ulang", type=Path, help="berkas run_*.jsonl yang dinilai ulang tanpa memanggil LLM")
    a = ap.parse_args()

    cfg = yaml.safe_load((AKAR / "eval" / "pertanyaan_uji.yaml").read_text(encoding="utf-8"))
    daftar = cfg["pertanyaan"]
    HASIL.mkdir(parents=True, exist_ok=True)
    acuan = hitung_acuan(daftar, a.api)
    (HASIL / "acuan.json").write_text(json.dumps(acuan, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    if a.hanya_acuan:
        for q in daftar:
            print(q["id"], {nama: tampil for nama, tampil, _ in fakta(q["id"], acuan[q["id"]])})
        return

    model = a.model
    berkas = a.nilai_ulang or HASIL / f"run_{model.split('/')[-1]}_{datetime.now():%Y%m%d-%H%M}.jsonl"
    if not a.nilai_ulang:
        jalankan(daftar, acuan, a.api, model, a.run or cfg["jumlah_run"], a.batas_biaya, berkas)
    runs = [json.loads(x) for x in berkas.read_text(encoding="utf-8").splitlines()]
    runs.sort(key=lambda x: (x["id"], x["run"]))
    model = runs[0]["model"] if runs else model
    keluar = HASIL / f"laporan_eval_{model.split('/')[-1]}.md"
    keluar.write_text(laporan(daftar, acuan, runs, model), encoding="utf-8")
    print("Data run:", berkas)
    print("Laporan:", keluar)


if __name__ == "__main__":
    for aliran in (sys.stdout, sys.stderr):
        aliran.reconfigure(encoding="utf-8", errors="replace")
    main()
