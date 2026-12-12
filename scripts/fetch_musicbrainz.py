"""
fetch_musicbrainz.py - Ambil data lagu ASLI dari MusicBrainz untuk JejakRoyalti.

Sumber : MusicBrainz Web Service v2 (data inti berlisensi CC0 / domain publik)
Input  : scripts/daftar_lagu.csv       (judul, artis, genre)
         scripts/pencipta_manual.csv   (opsional: pencipta untuk lagu yang tidak tercatat)
Output : data/asli/*.csv
         data/asli/laporan_pengambilan.csv  (status tiap lagu, untuk dicek manual)
Cache  : data/raw/musicbrainz/*.json   (dijalankan ulang = tidak request ulang)

Aturan MusicBrainz: maksimal 1 request/detik dan wajib User-Agent yang jelas.
Jalankan:  python scripts/fetch_musicbrainz.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "data" / "raw" / "musicbrainz"
OUT_DIR = ROOT / "data" / "asli"
DAFTAR = ROOT / "scripts" / "daftar_lagu.csv"
MANUAL = ROOT / "scripts" / "pencipta_manual.csv"

API = "https://musicbrainz.org/ws/2/"
USER_AGENT = "JejakRoyalti-StudentProject/0.1 (educational prototype)"
JEDA_DETIK = 1.1   # batas MusicBrainz: 1 request/detik
MAKS_COVER = 6     # cover asli yang diambil per lagu (artis berbeda, rilis paling awal)
ARTIS_DIABAIKAN = {"[unknown]", "various artists", "[traditional]", "[anonymous]", "[no artist]"}

_terakhir = 0.0


# --------------------------------------------------------------------------- utilitas
def mb(path: str) -> dict:
    """GET ke MusicBrainz dengan cache file, jeda 1 request/detik, dan retry."""
    global _terakhir
    berkas = CACHE_DIR / (hashlib.sha1(path.encode()).hexdigest() + ".json")
    if berkas.exists():
        return json.loads(berkas.read_text(encoding="utf-8"))

    url = API + path + ("&" if "?" in path else "?") + "fmt=json"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    for percobaan in range(5):
        jeda = JEDA_DETIK - (time.time() - _terakhir)
        if jeda > 0:
            time.sleep(jeda)
        _terakhir = time.time()
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.load(resp)
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                data = {}
                break
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(3 * (percobaan + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            time.sleep(3 * (percobaan + 1))
    else:
        raise RuntimeError(f"Gagal mengambil {path}")

    berkas.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def norm(teks: str | None) -> str:
    """Normalisasi untuk pencocokan: huruf kecil, tanpa aksen/apostrof/isi kurung."""
    teks = unicodedata.normalize("NFKD", teks or "").encode("ascii", "ignore").decode().lower()
    teks = re.sub(r"['`]", "", teks)
    teks = re.sub(r"\(.*?\)|\[.*?\]", " ", teks)
    teks = teks.replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", " ", teks).strip()


def esc(teks: str) -> str:
    """Escape untuk query Lucene di dalam tanda kutip."""
    return teks.replace("\\", "\\\\").replace('"', '\\"')


def nama_kredit(kredit: list | None) -> str:
    return "".join(k.get("name", "") + k.get("joinphrase", "") for k in kredit or [])


def cocok_artis(dicari: str, kredit: list | None) -> bool:
    a, b = norm(dicari), norm(nama_kredit(kredit))
    return bool(a and b) and (a in b or b in a)


def cocok_judul(dicari: str, judul: str | None) -> bool:
    a, b = norm(dicari), norm(judul)
    return bool(a and b) and (a == b or b.startswith(a) or a.startswith(b))


def tgl(rec: dict) -> str:
    return rec.get("first-release-date") or "9999"


def baca_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]


def tulis_csv(nama: str, kolom: list[str], baris) -> int:
    baris = sorted(baris, key=lambda r: tuple(str(r[k]) for k in kolom))
    with (OUT_DIR / nama).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=kolom)
        w.writeheader()
        w.writerows(baris)
    return len(baris)


def slug(teks: str) -> str:
    return norm(teks).replace(" ", "-")


# --------------------------------------------------------------------------- MusicBrainz
def cari_karya(judul: str, artis: str) -> tuple[str | None, dict | None]:
    """Cari rekaman berdasarkan judul + artis, lalu ambil 'work' (karya cipta) yang tertaut."""
    q = f'recording:"{esc(judul)}" AND artist:"{esc(artis)}"'
    hasil = mb("recording/?query=" + urllib.parse.quote(q) + "&limit=25")
    kandidat = [
        r for r in hasil.get("recordings", [])
        if cocok_artis(artis, r.get("artist-credit")) and cocok_judul(judul, r.get("title"))
    ]
    kandidat.sort(key=lambda r: (r.get("score", 0) < 90, tgl(r)))
    for rec in kandidat[:6]:
        detail = mb(f"recording/{rec['id']}?inc=work-rels+artist-credits")
        for rel in detail.get("relations", []):
            karya = rel.get("work")
            if karya and cocok_judul(judul, karya.get("title")):
                return karya["id"], rec
    return None, (kandidat[0] if kandidat else None)


def rekaman_karya(work_id: str) -> list[dict]:
    """Semua rekaman (versi) dari sebuah karya."""
    semua, offset = [], 0
    while True:
        b = mb(f"recording?work={work_id}&inc=artist-credits&limit=100&offset={offset}")
        semua += b.get("recordings", [])
        offset += 100
        if offset >= b.get("recording-count", 0) or offset >= 300:
            return semua


def label_awal(rec_id: str) -> tuple[dict | None, str]:
    """Label dari rilisan resmi paling awal yang memuat rekaman ini."""
    b = mb(f"release?recording={rec_id}&inc=labels&limit=100")
    rilis = sorted(b.get("releases", []), key=lambda r: (r.get("status") != "Official", r.get("date") or "9999"))
    for r in rilis:
        for info in r.get("label-info") or []:
            lab = info.get("label")
            if lab and lab.get("name") and lab["name"].lower() != "[no label]":
                return lab, r.get("date") or ""
    return None, (rilis[0].get("date") or "") if rilis else ""


def cari_artis(nama: str, kredit: list | None, dikenal: dict) -> dict:
    """Cocokkan nama pencipta manual ke artis yang sudah ada, supaya tidak ada node ganda.
    Urutan: kredit rekaman lagu itu -> musisi yang sudah terkumpul -> pencarian MusicBrainz -> ID manual."""
    kunci = norm(nama)
    for k in kredit or []:
        a = k.get("artist")
        if a and norm(a["name"]) == kunci:
            return a
    for m in dikenal.values():
        if norm(m["nama"]) == kunci:
            return {"id": m["musisi_id"], "name": m["nama"], "type": m["tipe"], "country": m["negara"]}
    hasil = mb("artist/?query=" + urllib.parse.quote(f'artist:"{esc(nama)}"') + "&limit=10")
    persis = [a for a in hasil.get("artists", [])
              if norm(a["name"]) == kunci or any(norm(x.get("name")) == kunci for x in a.get("aliases", []))]
    indonesia = [a for a in persis if a.get("country") == "ID"]
    pilih = indonesia[0] if indonesia else persis[0] if len(persis) == 1 else None
    if pilih:
        return {"id": pilih["id"], "name": pilih["name"], "type": pilih.get("type"), "country": pilih.get("country")}
    return {"id": "manual-" + slug(nama), "name": nama, "type": "Person"}


def anggota_band(artist_id: str) -> list[dict]:
    d = mb(f"artist/{artist_id}?inc=artist-rels")
    return [
        rel["artist"] for rel in d.get("relations", [])
        if rel.get("type") == "member of band" and rel.get("direction") == "backward" and rel.get("artist")
    ]


# --------------------------------------------------------------------------- utama
def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    daftar = baca_csv(DAFTAR)
    manual = {(norm(r["judul"]), norm(r["artis"])): r for r in baca_csv(MANUAL)} if MANUAL.exists() else {}

    lagu, musisi, rekaman, label, penerbit = {}, {}, {}, {}, {}
    menciptakan, membawakan, merekam, merilis = {}, set(), set(), set()
    cover_dari, menerbitkan, anggota = set(), set(), set()
    laporan, grup_diproses = [], set()

    def tambah_musisi(a: dict, sumber: str = "musicbrainz") -> str:
        m = musisi.setdefault(a["id"], {"musisi_id": a["id"], "nama": a["name"], "tipe": "", "negara": "", "sumber": sumber})
        m["tipe"] = m["tipe"] or a.get("type") or ""
        m["negara"] = m["negara"] or a.get("country") or ""
        return a["id"]

    def tambah_rekaman(rec: dict, jenis: str, lagu_id: str) -> str:
        lab, tgl_rilis = label_awal(rec["id"])
        tahun = (rec.get("first-release-date") or tgl_rilis or "")[:4]
        rekaman[rec["id"]] = {"rekaman_id": rec["id"], "judul": rec["title"], "jenis": jenis, "tahun": tahun, "sumber": "musicbrainz"}
        merekam.add((rec["id"], lagu_id))
        for k in rec.get("artist-credit", []):
            a = k.get("artist")
            if a and a["name"].lower() not in ARTIS_DIABAIKAN:
                membawakan.add((tambah_musisi(a), rec["id"]))
        if lab:
            label.setdefault(lab["id"], {"label_id": lab["id"], "nama": lab["name"], "sumber": "musicbrainz"})
            merilis.add((lab["id"], rec["id"]))
        return tahun

    for i, baris in enumerate(daftar, 1):
        judul, artis, genre = baris["judul"].strip(), baris["artis"].strip(), baris["genre"].strip()
        print(f"[{i:>2}/{len(daftar)}] {judul} - {artis}", flush=True)
        lap = {"judul_input": judul, "artis_input": artis, "genre": genre, "status": "", "lagu_id": "",
               "judul_karya": "", "pencipta": "", "penerbit": "", "rekaman_total": 0, "cover_diambil": 0, "catatan": ""}
        laporan.append(lap)

        try:
            work_id, rec_cari = cari_karya(judul, artis)
        except RuntimeError as e:
            lap["status"], lap["catatan"] = "gagal_jaringan", str(e)
            continue

        # --- pencipta & penerbit dari karya (work)
        karya, pencipta, publisher = {}, {}, []
        if work_id:
            karya = mb(f"work/{work_id}?inc=artist-rels+label-rels")
            for rel in karya.get("relations", []):
                t = rel.get("type")
                if t in ("composer", "lyricist", "writer") and rel.get("artist"):
                    pencipta.setdefault(rel["artist"]["id"], [rel["artist"], set()])[1].add(t)
                elif t == "publishing" and rel.get("label"):
                    publisher.append(rel["label"])

        sumber_pencipta = "musicbrainz"
        if not pencipta:
            m = manual.get((norm(judul), norm(artis)))
            if m and rec_cari:
                sumber_pencipta = "manual"
                for nama in [n.strip() for n in m["pencipta"].split(";") if n.strip()]:
                    a = cari_artis(nama, rec_cari.get("artist-credit"), musisi)
                    pencipta[a["id"]] = [a, {"writer"}]
            else:
                lap["status"] = ("rekaman_tidak_ditemukan" if not rec_cari
                                 else "karya_tidak_ditemukan" if not work_id
                                 else "pencipta_tidak_tercatat")
                lap["catatan"] = "isi scripts/pencipta_manual.csv atau ganti lagu" if rec_cari else "ganti judul/artis atau lagu lain"
                continue

        # --- rekaman: asli + cover
        semua = rekaman_karya(work_id) if work_id else []
        if rec_cari and all(r["id"] != rec_cari["id"] for r in semua):
            semua.append(rec_cari)
        kandidat_asli = [r for r in semua if cocok_artis(artis, r.get("artist-credit"))]
        if not kandidat_asli:
            lap["status"], lap["catatan"] = "rekaman_asli_tidak_jelas", "tidak ada rekaman oleh artis asli"
            continue
        asli = min(kandidat_asli, key=tgl)
        id_artis_asli = {k["artist"]["id"] for k in asli.get("artist-credit", []) if k.get("artist")}

        per_artis: dict[frozenset, dict] = {}
        for r in sorted(semua, key=tgl):
            ids = frozenset(k["artist"]["id"] for k in r.get("artist-credit", []) if k.get("artist"))
            if not ids or ids & id_artis_asli or nama_kredit(r.get("artist-credit")).lower() in ARTIS_DIABAIKAN:
                continue
            per_artis.setdefault(ids, r)
        covers = list(per_artis.values())[:MAKS_COVER]
        lebih_awal = [nama_kredit(r.get("artist-credit")) for r in semua
                      if r not in kandidat_asli and tgl(asli) != "9999" and tgl(r) < tgl(asli)]
        if tgl(asli) == "9999":
            lebih_awal_ket = "tahun rilis rekaman asli tidak tercatat di MusicBrainz"
        else:
            lebih_awal_ket = ("ada rekaman lebih awal oleh: " + "; ".join(sorted(set(lebih_awal)))) if lebih_awal else ""

        # --- simpan
        lagu_id = work_id or "manual-" + slug(judul)
        tahun = tambah_rekaman(asli, "asli", lagu_id)
        for c in covers:
            tambah_rekaman(c, "cover", lagu_id)
            cover_dari.add((c["id"], asli["id"]))
        lagu[lagu_id] = {"lagu_id": lagu_id, "judul": karya.get("title") or judul, "genre": genre,
                         "bahasa": karya.get("language") or "", "tahun": tahun, "sumber": sumber_pencipta}
        for pid, (obj, peran) in pencipta.items():
            tambah_musisi(obj, "manual" if obj["id"].startswith("manual-") else "musicbrainz")
            menciptakan[(pid, lagu_id)] = ("musik & lirik" if "writer" in peran or {"composer", "lyricist"} <= peran
                                           else "musik" if "composer" in peran else "lirik")
        for pub in publisher:
            penerbit.setdefault(pub["id"], {"penerbit_id": pub["id"], "nama": pub["name"], "sumber": "musicbrainz"})
            menerbitkan.add((pub["id"], lagu_id))

        for k in asli.get("artist-credit", []):
            a = k.get("artist")
            if a and musisi.get(a["id"], {}).get("tipe") == "Group" and a["id"] not in grup_diproses:
                grup_diproses.add(a["id"])
                for m in anggota_band(a["id"]):
                    anggota.add((tambah_musisi(m), a["id"]))

        lap.update(status="ok" if sumber_pencipta == "musicbrainz" else "ok_manual", lagu_id=lagu_id,
                   judul_karya=lagu[lagu_id]["judul"],
                   pencipta="; ".join(o["name"] for o, _ in pencipta.values()),
                   penerbit="; ".join(p["name"] for p in publisher),
                   rekaman_total=len(semua), cover_diambil=len(covers),
                   catatan=lebih_awal_ket)

    # --------------------------------------------------------------------------- tulis CSV
    n = {
        "lagu": tulis_csv("lagu.csv", ["lagu_id", "judul", "genre", "bahasa", "tahun", "sumber"], lagu.values()),
        "musisi": tulis_csv("musisi.csv", ["musisi_id", "nama", "tipe", "negara", "sumber"], musisi.values()),
        "rekaman": tulis_csv("rekaman.csv", ["rekaman_id", "judul", "jenis", "tahun", "sumber"], rekaman.values()),
        "label": tulis_csv("label.csv", ["label_id", "nama", "sumber"], label.values()),
        "penerbit": tulis_csv("penerbit.csv", ["penerbit_id", "nama", "sumber"], penerbit.values()),
        "menciptakan": tulis_csv("rel_menciptakan.csv", ["musisi_id", "lagu_id", "peran"],
                                 [{"musisi_id": m, "lagu_id": l, "peran": p} for (m, l), p in menciptakan.items()]),
        "membawakan": tulis_csv("rel_membawakan.csv", ["musisi_id", "rekaman_id"],
                                [{"musisi_id": m, "rekaman_id": r} for m, r in membawakan]),
        "merekam": tulis_csv("rel_merekam.csv", ["rekaman_id", "lagu_id"],
                             [{"rekaman_id": r, "lagu_id": l} for r, l in merekam]),
        "merilis": tulis_csv("rel_merilis.csv", ["label_id", "rekaman_id"],
                             [{"label_id": l, "rekaman_id": r} for l, r in merilis]),
        "cover_dari": tulis_csv("rel_cover_dari.csv", ["rekaman_id", "asal_id"],
                                [{"rekaman_id": r, "asal_id": a} for r, a in cover_dari]),
        "menerbitkan": tulis_csv("rel_menerbitkan.csv", ["penerbit_id", "lagu_id"],
                                 [{"penerbit_id": p, "lagu_id": l} for p, l in menerbitkan]),
        "anggota_band": tulis_csv("rel_anggota_band.csv", ["musisi_id", "grup_id"],
                                  [{"musisi_id": m, "grup_id": g} for m, g in anggota]),
    }
    with (OUT_DIR / "laporan_pengambilan.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(laporan[0].keys()))
        w.writeheader()
        w.writerows(laporan)

    ok = sum(l["status"].startswith("ok") for l in laporan)
    print(f"\nSelesai: {ok}/{len(laporan)} lagu berhasil diambil.")
    for k, v in n.items():
        print(f"  {k:<13} {v}")


if __name__ == "__main__":
    main()
