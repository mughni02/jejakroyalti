"""Operasi tulis dasar lewat form (LLM tidak pernah menulis data).

Data baru: ID berawalan UI-, sumber = 'input_ui'. Hanya data input_ui yang boleh dihapus.
Setiap operasi ditulis sebagai beberapa query pendek (MATCH → CREATE) yang dijalankan dalam satu transaksi,
dan teks query-nya dikirim ke UI untuk edukasi.
"""
import re
import uuid
from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator

from ..config import pengaturan
from ..db import baca, satu, tulis, tulis_bertahap

router = APIRouter(tags=["kelola"])


def _id(awalan: str) -> str:
    return f"UI-{awalan}-{uuid.uuid4().hex[:8].upper()}"


# ---------------------------------------------------------------- rekaman cover
class RekamanBaru(BaseModel):
    judul: str = Field(min_length=1, max_length=200)
    lagu_id: str
    asal_rekaman_id: str
    jenis: Literal["cover"] = "cover"
    pelaku_ids: list[str] = Field(min_length=1, max_length=10)
    label_id: str | None = None
    gaya: str | None = Field(None, max_length=60)
    tahun: int | None = Field(None, ge=1900, le=2100)


Q_REKAMAN_BARU = """// 1) Buat rekaman cover, sambungkan ke lagunya dan ke rekaman sumbernya
MATCH (l:Lagu {lagu_id: $lagu_id})
MATCH (asal:Rekaman {rekaman_id: $asal_rekaman_id})
CREATE (r:Rekaman {rekaman_id: $rekaman_id, judul: $judul, jenis: 'cover',
                   gaya: $gaya, tahun: $tahun, sumber: 'input_ui'})
CREATE (r)-[:MEREKAM]->(l)
CREATE (r)-[:COVER_DARI]->(asal)
RETURN r AS rekaman"""

Q_PENYANYI_BARU = """// 2) Sambungkan penyanyi (dijalankan sekali untuk tiap penyanyi)
MATCH (m:Musisi {musisi_id: $musisi_id})
MATCH (r:Rekaman {rekaman_id: $rekaman_id})
CREATE (m)-[:MEMBAWAKAN]->(r)"""

Q_LABEL_BARU = """// 3) Sambungkan label perilis (kalau dipilih)
MATCH (lb:Label {label_id: $label_id})
MATCH (r:Rekaman {rekaman_id: $rekaman_id})
CREATE (lb)-[:MERILIS]->(r)"""


@router.post("/rekaman", status_code=201)
def tambah_rekaman(b: RekamanBaru):
    pelaku_ids = list(dict.fromkeys(b.pelaku_ids))
    if not satu("MATCH (l:Lagu {lagu_id: $id}) RETURN l.judul AS judul", id=b.lagu_id):
        raise HTTPException(404, "Lagu tidak ditemukan.")
    if not satu(
        "MATCH (asal:Rekaman {rekaman_id: $asal})-[:MEREKAM]->(l:Lagu {lagu_id: $lagu}) RETURN asal.rekaman_id AS id",
        asal=b.asal_rekaman_id, lagu=b.lagu_id,
    ):
        raise HTTPException(422, "Rekaman sumber tidak ditemukan atau bukan rekaman lagu ini.")
    if satu("MATCH (m:Musisi) WHERE m.musisi_id IN $ids RETURN count(m) AS n", ids=pelaku_ids)["n"] != len(pelaku_ids):
        raise HTTPException(422, "Ada musisi pelaku yang tidak ditemukan.")
    if b.label_id and not satu("MATCH (lb:Label {label_id: $id}) RETURN lb.nama AS nama", id=b.label_id):
        raise HTTPException(404, "Label tidak ditemukan.")

    rid = _id("REK")
    judul = b.judul.strip()
    langkah = [(Q_REKAMAN_BARU, {"rekaman_id": rid, "judul": judul, "lagu_id": b.lagu_id,
                                 "asal_rekaman_id": b.asal_rekaman_id,
                                 "gaya": (b.gaya or "").strip() or None, "tahun": b.tahun})]
    langkah += [(Q_PENYANYI_BARU, {"musisi_id": m, "rekaman_id": rid}) for m in pelaku_ids]
    if b.label_id:
        langkah.append((Q_LABEL_BARU, {"label_id": b.label_id, "rekaman_id": rid}))
    hasil = tulis_bertahap(langkah)
    cypher = [Q_REKAMAN_BARU, Q_PENYANYI_BARU] + ([Q_LABEL_BARU] if b.label_id else [])
    return {"pesan": f"Rekaman cover \"{judul}\" ditambahkan ({rid}).", "data": hasil[0][0]["rekaman"], "cypher": cypher}


Q_HAPUS_REKAMAN = """// DETACH DELETE: hapus node beserta semua relationship-nya. Hanya data input_ui.
MATCH (r:Rekaman {rekaman_id: $rekaman_id, sumber: 'input_ui'})
DETACH DELETE r"""


def _cek_input_ui(label: str, kunci: str, nilai: str, nama: str):
    # label & kunci di sini konstanta dari kode, bukan input pengguna
    h = satu(f"MATCH (n:{label} {{{kunci}: $id}}) RETURN n.sumber AS sumber, coalesce(n.judul, n.no_lisensi) AS nama", id=nilai)
    if not h:
        raise HTTPException(404, f"{nama} tidak ditemukan.")
    if h["sumber"] != "input_ui":
        raise HTTPException(403, "Hanya data hasil input UI (sumber input_ui) yang boleh dihapus.")
    return h["nama"]


@router.delete("/rekaman/{rekaman_id}")
def hapus_rekaman(rekaman_id: str):
    nama = _cek_input_ui("Rekaman", "rekaman_id", rekaman_id, "Rekaman")
    tulis(Q_HAPUS_REKAMAN, rekaman_id=rekaman_id)
    return {"pesan": f"Rekaman \"{nama}\" dihapus beserta relasinya.", "data": {"rekaman_id": rekaman_id},
            "cypher": Q_HAPUS_REKAMAN}


# ---------------------------------------------------------------- lisensi
class LisensiBaru(BaseModel):
    jenis: Literal["pengumuman", "cover", "sampling"]
    pemegang_tipe: Literal["Pengguna", "Label", "Musisi"]
    pemegang_id: str
    rekaman_id: str | None = None
    lagu_id: str | None = None
    lmk_id: str
    berlaku_dari: date
    berlaku_hingga: date
    nilai_rp: int = Field(ge=0, le=10_000_000_000)

    @model_validator(mode="after")
    def periksa(self):
        if self.berlaku_hingga < self.berlaku_dari:
            raise ValueError("tanggal berakhir harus setelah tanggal mulai")
        if self.jenis == "pengumuman" and self.pemegang_tipe != "Pengguna":
            raise ValueError("lisensi pengumuman dipegang tempat usaha (Pengguna)")
        if self.jenis != "pengumuman" and not self.rekaman_id:
            raise ValueError("lisensi cover/sampling wajib memilih rekaman")
        return self


# Label dan kunci ID tiap jenis pemegang. Nilainya dibatasi Literal di atas, jadi aman disisipkan ke teks query.
KUNCI_PEMEGANG = {"Pengguna": "pengguna_id", "Label": "label_id", "Musisi": "musisi_id"}

Q_LISENSI_BARU = """// 1) Buat node lisensi
CREATE (lis:Lisensi {lisensi_id: $lisensi_id, no_lisensi: $no_lisensi, jenis: $jenis,
                     berlaku_dari: date($berlaku_dari), berlaku_hingga: date($berlaku_hingga),
                     status: $status, nilai_rp: $nilai_rp, sumber: 'input_ui'})
RETURN lis AS lisensi"""

Q_LMK_LISENSI = """// 3) LMK yang menerbitkan lisensi
MATCH (lis:Lisensi {lisensi_id: $lisensi_id})
MATCH (k:LMK {lmk_id: $lmk_id})
CREATE (lis)-[:DITERBITKAN_OLEH]->(k)"""

Q_IZIN_REKAMAN = """// 4) Rekaman yang diizinkan (lisensi cover/sampling)
MATCH (lis:Lisensi {lisensi_id: $lisensi_id})
MATCH (r:Rekaman {rekaman_id: $rekaman_id})
CREATE (lis)-[:MENGIZINKAN]->(r)"""

Q_ATAS_LAGU = """// 5) Lagu yang hak ciptanya dilindungi lisensi ini
MATCH (lis:Lisensi {lisensi_id: $lisensi_id})
MATCH (l:Lagu {lagu_id: $lagu_id})
CREATE (lis)-[:ATAS]->(l)"""


def _q_pemegang(tipe: str) -> str:
    return f"""// 2) Pemegang lisensi
MATCH (x:{tipe} {{{KUNCI_PEMEGANG[tipe]}: $pemegang_id}})
MATCH (lis:Lisensi {{lisensi_id: $lisensi_id}})
CREATE (x)-[:MEMEGANG]->(lis)"""


@router.post("/lisensi", status_code=201)
def tambah_lisensi(b: LisensiBaru):
    tipe = b.pemegang_tipe
    if not satu(f"MATCH (x:{tipe} {{{KUNCI_PEMEGANG[tipe]}: $id}}) RETURN x.nama AS nama", id=b.pemegang_id):
        raise HTTPException(404, "Pemegang lisensi tidak ditemukan.")
    if not satu("MATCH (k:LMK {lmk_id: $id}) RETURN k.nama AS nama", id=b.lmk_id):
        raise HTTPException(404, "LMK tidak ditemukan.")
    lagu_id = None
    if b.rekaman_id:
        if not satu("MATCH (r:Rekaman {rekaman_id: $id}) RETURN r.jenis AS jenis", id=b.rekaman_id):
            raise HTTPException(404, "Rekaman tidak ditemukan.")
        # lagu yang dilindungi: untuk sampling = lagu dari rekaman yang disampling; selain itu lagu rekaman itu sendiri
        q_lagu = ("MATCH (r:Rekaman {rekaman_id: $id})-[:SAMPLING_DARI]->(:Rekaman)-[:MEREKAM]->(l:Lagu) RETURN l.lagu_id AS id"
                  if b.jenis == "sampling" else
                  "MATCH (r:Rekaman {rekaman_id: $id})-[:MEREKAM]->(l:Lagu) RETURN l.lagu_id AS id")
        lagu = satu(q_lagu, id=b.rekaman_id)
        lagu_id = lagu["id"] if lagu else b.lagu_id

    lid = _id("LIS")
    status = "kedaluwarsa" if b.berlaku_hingga < pengaturan.tanggal_acuan else "aktif"
    q_pemegang = _q_pemegang(tipe)
    langkah = [
        (Q_LISENSI_BARU, {"lisensi_id": lid, "no_lisensi": f"UI/{b.berlaku_dari.year}/{lid[-4:]}", "jenis": b.jenis,
                          "berlaku_dari": b.berlaku_dari.isoformat(), "berlaku_hingga": b.berlaku_hingga.isoformat(),
                          "status": status, "nilai_rp": b.nilai_rp}),
        (q_pemegang, {"pemegang_id": b.pemegang_id, "lisensi_id": lid}),
        (Q_LMK_LISENSI, {"lisensi_id": lid, "lmk_id": b.lmk_id}),
    ]
    cypher = [Q_LISENSI_BARU, q_pemegang, Q_LMK_LISENSI]
    if b.rekaman_id:
        langkah.append((Q_IZIN_REKAMAN, {"lisensi_id": lid, "rekaman_id": b.rekaman_id}))
        cypher.append(Q_IZIN_REKAMAN)
    if lagu_id and b.jenis != "pengumuman":
        langkah.append((Q_ATAS_LAGU, {"lisensi_id": lid, "lagu_id": lagu_id}))
        cypher.append(Q_ATAS_LAGU)
    hasil = tulis_bertahap(langkah)
    lisensi = hasil[0][0]["lisensi"]
    return {"pesan": f"Lisensi {lisensi['no_lisensi']} dibuat (status {status}).", "data": lisensi, "cypher": cypher}


class UbahStatus(BaseModel):
    status: Literal["aktif", "kedaluwarsa", "dicabut"]


Q_UBAH_LISENSI = """// SET: ubah satu properti
MATCH (lis:Lisensi {lisensi_id: $lisensi_id})
SET lis.status = $status
RETURN lis AS lisensi"""


@router.patch("/lisensi/{lisensi_id}")
def ubah_status_lisensi(lisensi_id: str, b: UbahStatus):
    h = tulis(Q_UBAH_LISENSI, lisensi_id=lisensi_id, status=b.status)
    if not h:
        raise HTTPException(404, "Lisensi tidak ditemukan.")
    return {"pesan": f"Status {h[0]['lisensi']['no_lisensi']} diubah menjadi \"{b.status}\".", "data": h[0]["lisensi"],
            "cypher": Q_UBAH_LISENSI}


Q_HAPUS_LISENSI = """// DETACH DELETE: hapus lisensi beserta relationship-nya. Hanya data input_ui.
MATCH (lis:Lisensi {lisensi_id: $lisensi_id, sumber: 'input_ui'})
DETACH DELETE lis"""


@router.delete("/lisensi/{lisensi_id}")
def hapus_lisensi(lisensi_id: str):
    nama = _cek_input_ui("Lisensi", "lisensi_id", lisensi_id, "Lisensi")
    tulis(Q_HAPUS_LISENSI, lisensi_id=lisensi_id)
    return {"pesan": f"Lisensi {nama} dihapus.", "data": {"lisensi_id": lisensi_id}, "cypher": Q_HAPUS_LISENSI}


# ---------------------------------------------------------------- pemutaran
class PemutaranBaru(BaseModel):
    pengguna_id: str
    rekaman_id: str
    bulan: str
    jumlah: int = Field(ge=1, le=100_000)

    @field_validator("bulan")
    @classmethod
    def format_bulan(cls, v):
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", v):
            raise ValueError("format bulan harus YYYY-MM")
        return v


Q_PEMUTARAN = """// MERGE: pakai relationship bulan itu kalau sudah ada, buat kalau belum (tidak dobel).
// coalesce(m.jumlah, 0): relationship yang baru dibuat belum punya jumlah (null), jadi mulai dari 0.
MATCH (p:Pengguna {pengguna_id: $pengguna_id})
MATCH (r:Rekaman {rekaman_id: $rekaman_id})
MERGE (p)-[m:MEMUTAR {bulan: $bulan, sumber: 'input_ui'}]->(r)
SET m.jumlah = coalesce(m.jumlah, 0) + $jumlah
RETURN p.pengguna_id AS pengguna_id, r.rekaman_id AS rekaman_id, m.bulan AS bulan, m.jumlah AS jumlah"""


@router.post("/pemutaran", status_code=201)
def catat_pemutaran(b: PemutaranBaru):
    h = tulis(Q_PEMUTARAN, **b.model_dump())
    if not h:
        raise HTTPException(404, "Tempat usaha atau rekaman tidak ditemukan.")
    return {"pesan": f"Pemutaran dicatat: total input UI bulan {b.bulan} = {h[0]['jumlah']} kali.", "data": h[0],
            "cypher": Q_PEMUTARAN}


Q_HAPUS_PEMUTARAN = """// DELETE relationship pemutaran hasil input UI saja
MATCH (:Pengguna {pengguna_id: $pengguna_id})-[m:MEMUTAR {bulan: $bulan, sumber: 'input_ui'}]->(:Rekaman {rekaman_id: $rekaman_id})
DELETE m
RETURN count(*) AS dihapus"""


@router.delete("/pemutaran")
def hapus_pemutaran(pengguna_id: str, rekaman_id: str, bulan: str):
    h = tulis(Q_HAPUS_PEMUTARAN, pengguna_id=pengguna_id, rekaman_id=rekaman_id, bulan=bulan)
    if not h or h[0]["dihapus"] == 0:
        raise HTTPException(404, "Pemutaran hasil input UI tidak ditemukan.")
    return {"pesan": "Pemutaran input UI dihapus.", "data": {"pengguna_id": pengguna_id, "rekaman_id": rekaman_id, "bulan": bulan},
            "cypher": Q_HAPUS_PEMUTARAN}


@router.get("/kelola/input-ui")
def data_input_ui():
    return {
        "rekaman": baca("""MATCH (r:Rekaman {sumber: 'input_ui'})-[:MEREKAM]->(l:Lagu)
RETURN r.rekaman_id AS rekaman_id, r.judul AS judul, l.judul AS lagu_judul
ORDER BY rekaman_id"""),
        "lisensi": baca("""MATCH (lis:Lisensi {sumber: 'input_ui'})
RETURN lis.lisensi_id AS lisensi_id, lis.no_lisensi AS no_lisensi, lis.jenis AS jenis, lis.status AS status
ORDER BY lisensi_id"""),
        "pemutaran": baca("""MATCH (p:Pengguna)-[m:MEMUTAR {sumber: 'input_ui'}]->(r:Rekaman)
RETURN p.pengguna_id AS pengguna_id, p.nama AS pengguna_nama, r.rekaman_id AS rekaman_id, r.judul AS rekaman_judul,
       m.bulan AS bulan, m.jumlah AS jumlah
ORDER BY bulan, pengguna_nama"""),
    }
