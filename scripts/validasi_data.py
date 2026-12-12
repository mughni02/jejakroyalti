"""
validasi_data.py - Periksa integritas data/final sebelum dimuat ke Neo4j.

Cek yang dilakukan:
  1. Semua ID pada file relasi ada di file node yang sesuai (tidak ada relasi "menggantung")
  2. ID node unik
  3. Porsi pencipta per lagu berjumlah 1
  4. Setiap lagu punya pencipta dan rekaman asli; setiap rekaman tertaut ke satu lagu
  5. Aturan etika: sengketa & status tidak-aktif hanya pada data sintetis
  6. Rantai cover tidak membentuk siklus

Jalankan:  python scripts/validasi_data.py
"""
from __future__ import annotations

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

FINAL = Path(__file__).resolve().parent.parent / "data" / "final"
masalah: list[str] = []


def baca(nama: str) -> list[dict]:
    with (FINAL / nama).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def cek(kondisi: bool, pesan: str) -> None:
    if not kondisi:
        masalah.append(pesan)


def main() -> None:
    node = {
        "Lagu": ("lagu.csv", "lagu_id"), "Musisi": ("musisi.csv", "musisi_id"),
        "Rekaman": ("rekaman.csv", "rekaman_id"), "Label": ("label.csv", "label_id"),
        "Penerbit": ("penerbit.csv", "penerbit_id"), "LMK": ("lmk.csv", "lmk_id"),
        "Pengguna": ("pengguna.csv", "pengguna_id"), "Lisensi": ("lisensi.csv", "lisensi_id"),
        "Sengketa": ("sengketa.csv", "sengketa_id"), "Daerah": ("daerah.csv", "daerah_id"),
    }
    data = {lbl: baca(f) for lbl, (f, _) in node.items()}
    ids = {}
    for lbl, (f, kunci) in node.items():
        hitung = Counter(r[kunci] for r in data[lbl])
        dobel = [k for k, v in hitung.items() if v > 1]
        cek(not dobel, f"{f}: ID dobel {dobel[:5]}")
        ids[lbl] = set(hitung)

    # 1. relasi
    relasi = {
        "rel_menciptakan.csv": [("musisi_id", "Musisi"), ("lagu_id", "Lagu")],
        "rel_membawakan.csv": [("musisi_id", "Musisi"), ("rekaman_id", "Rekaman")],
        "rel_merekam.csv": [("rekaman_id", "Rekaman"), ("lagu_id", "Lagu")],
        "rel_merilis.csv": [("label_id", "Label"), ("rekaman_id", "Rekaman")],
        "rel_menerbitkan.csv": [("penerbit_id", "Penerbit"), ("lagu_id", "Lagu")],
        "rel_cover_dari.csv": [("rekaman_id", "Rekaman"), ("asal_id", "Rekaman")],
        "rel_sampling_dari.csv": [("rekaman_id", "Rekaman"), ("asal_id", "Rekaman")],
        "rel_anggota_band.csv": [("musisi_id", "Musisi"), ("grup_id", "Musisi")],
        "rel_mengizinkan.csv": [("lisensi_id", "Lisensi"), ("rekaman_id", "Rekaman")],
        "rel_atas.csv": [("lisensi_id", "Lisensi"), ("lagu_id", "Lagu")],
        "rel_diterbitkan_oleh.csv": [("lisensi_id", "Lisensi"), ("lmk_id", "LMK")],
        "rel_memutar.csv": [("pengguna_id", "Pengguna"), ("rekaman_id", "Rekaman")],
        "rel_melaporkan.csv": [("lmk_id", "LMK"), ("sengketa_id", "Sengketa")],
        "rel_berasal_dari.csv": [("lagu_id", "Lagu"), ("daerah_id", "Daerah")],
    }
    rel = {f: baca(f) for f in relasi}
    for f, kolom in relasi.items():
        for k, lbl in kolom:
            hilang = {r[k] for r in rel[f]} - ids[lbl]
            cek(not hilang, f"{f}: {k} tidak ada di {lbl}: {sorted(hilang)[:5]}")
    for f, kunci_id, kunci_tipe in [("rel_anggota_lmk.csv", "pihak_id", "pihak_tipe"),
                                    ("rel_memegang.csv", "pemegang_id", "pemegang_tipe"),
                                    ("rel_terkait.csv", "target_id", "target_tipe")]:
        rows = baca(f)
        rel[f] = rows
        for r in rows:
            cek(r[kunci_id] in ids.get(r[kunci_tipe], set()), f"{f}: {r[kunci_id]} bukan {r[kunci_tipe]}")
    for r in baca("rel_anggota_lmk.csv"):
        cek(r["lmk_id"] in ids["LMK"], f"rel_anggota_lmk.csv: LMK {r['lmk_id']} tidak ada")
    for r in rel["rel_memegang.csv"]:
        cek(r["lisensi_id"] in ids["Lisensi"], f"rel_memegang.csv: lisensi {r['lisensi_id']} tidak ada")

    # 3. porsi pencipta
    porsi = defaultdict(float)
    for r in rel["rel_menciptakan.csv"]:
        porsi[r["lagu_id"]] += float(r["porsi"])
    for lid, total in porsi.items():
        cek(abs(total - 1) < 0.01, f"porsi lagu {lid} = {total:.4f}")

    # 4. kelengkapan lagu & rekaman
    lagu = {r["lagu_id"]: r for r in data["Lagu"]}
    ebt = {k for k, v in lagu.items() if v["status_hak"] == "ekspresi_budaya_tradisional"}
    populer = {k for k, v in lagu.items() if v["kategori"] == "populer"}
    cek(set(porsi) == ids["Lagu"] - ebt, f"lagu berpencipta tanpa pencipta: {sorted(ids['Lagu'] - ebt - set(porsi))[:5]}")
    cek(not (set(porsi) & ebt), f"lagu ekspresi budaya tradisional punya pencipta: {sorted(set(porsi) & ebt)[:5]}")
    rek = {r["rekaman_id"]: r for r in data["Rekaman"]}
    lagu_rek = Counter(r["rekaman_id"] for r in rel["rel_merekam.csv"])
    cek(all(lagu_rek[r] == 1 for r in rek), "ada rekaman yang tidak tertaut tepat ke satu lagu")
    punya_asli = {r["lagu_id"] for r in rel["rel_merekam.csv"] if rek[r["rekaman_id"]]["jenis"] in ("asli", "sampling")}
    cek(populer <= punya_asli, f"lagu populer tanpa rekaman asli/sampling: {sorted(populer - punya_asli)[:5]}")
    punya_rekaman = {r["lagu_id"] for r in rel["rel_merekam.csv"]}
    cek(punya_rekaman == ids["Lagu"], f"lagu tanpa rekaman sama sekali: {sorted(ids['Lagu'] - punya_rekaman)[:5]}")
    daerah_lagu = {r["lagu_id"] for r in rel["rel_berasal_dari.csv"]}
    cek(ebt <= daerah_lagu, f"lagu ekspresi budaya tradisional tanpa daerah asal: {sorted(ebt - daerah_lagu)[:5]}")

    # 5. etika
    sumber = {r["rekaman_id"]: r["sumber"] for r in data["Rekaman"]}
    sumber.update({r["pengguna_id"]: r["sumber"] for r in data["Pengguna"]})
    lis_status = {r["lisensi_id"]: r["status"] for r in data["Lisensi"]}
    for r in rel["rel_terkait.csv"]:
        sid = r["sengketa_id"]
        utama = [x for x in rel["rel_terkait.csv"] if x["sengketa_id"] == sid][0]
        cek(sumber.get(utama["target_id"]) == "sintetis", f"sengketa {sid} menargetkan data asli {utama['target_id']}")
    for r in rel["rel_mengizinkan.csv"]:
        if sumber[r["rekaman_id"]] != "sintetis":
            cek(lis_status[r["lisensi_id"]] == "aktif", f"rekaman asli {r['rekaman_id']} berlisensi tidak aktif")
    berlisensi = {r["rekaman_id"] for r in rel["rel_mengizinkan.csv"]}
    for rid, r in rek.items():
        if r["jenis"] == "cover" and r["sumber"] != "sintetis":
            cek(rid in berlisensi, f"cover asli {rid} tidak punya lisensi")

    # 6. siklus cover
    asal = {r["rekaman_id"]: r["asal_id"] for r in rel["rel_cover_dari.csv"]}
    for awal in asal:
        dilihat, x = set(), awal
        while x in asal:
            if x in dilihat:
                masalah.append(f"siklus cover pada {awal}")
                break
            dilihat.add(x)
            x = asal[x]

    # ringkasan
    print("Ringkasan data/final")
    for lbl in node:
        per_sumber = Counter(r.get("sumber", "-") for r in data[lbl])
        print(f"  {lbl:<9} {len(data[lbl]):>5}  {dict(per_sumber)}")
    print(f"  Lagu per kategori/status hak: {dict(Counter((r['kategori'], r['status_hak']) for r in data['Lagu']))}")
    print(f"  Rekaman per jenis: {dict(Counter(r['jenis'] for r in data['Rekaman']))}")
    print(f"  Lisensi per status: {dict(Counter((r['jenis'], r['status']) for r in data['Lisensi']))}")
    print(f"  Sengketa per kategori: {dict(Counter(r['kategori'] for r in data['Sengketa']))}")
    total_putar = sum(int(r["jumlah"]) for r in rel["rel_memutar.csv"])
    print(f"  Pemutaran: {len(rel['rel_memutar.csv'])} baris, {total_putar} kali putar")
    kedalaman = max((len(_rantai(a, asal)) for a in asal), default=0)
    print(f"  Rantai cover terpanjang: {kedalaman} lompatan")

    if masalah:
        print(f"\nDITEMUKAN {len(masalah)} MASALAH:")
        for m in masalah[:40]:
            print("  -", m)
        sys.exit(1)
    print("\nSemua pemeriksaan LULUS.")


def _rantai(awal: str, asal: dict) -> list[str]:
    jalur, x = [], awal
    while x in asal and len(jalur) < 20:
        jalur.append(x)
        x = asal[x]
    return jalur


if __name__ == "__main__":
    main()
