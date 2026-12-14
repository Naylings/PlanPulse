"""Modul monitoring: dashboard, filter/cari/sortir, tugas kritis (Proses 4.1 s.d. 4.3).

Perhitungan progres dan deadline memakai array NumPy (FR-01, FR-08); pencarian dan
pengurutan memakai algoritma buatan sendiri di utils/search_sort.py (FR-02).
Seluruh SQL berada di repositories/ (aturan lapisan README bagian 3).

Pembatasan divisi (README bagian 4): KOORDINATOR hanya melihat divisinya, sehingga
fungsi di sini menerima ``division_id`` opsional. PM/ADMIN memanggilnya tanpa divisi.
"""

from __future__ import annotations

from datetime import date


import numpy as np
import pandas as pd

from planpulse.config import BATAS_HARI, PRIORITAS_TUGAS, STATUS_TUGAS

from planpulse.repositories.task_repo import (
    ambil_status_divisi_tasks,
    ambil_status_tasks,
    ambil_tasks_kritis,
    ambil_tasks_theo_event,
    ambil_tasks_untuk_sortir,
    cari_tasks_theo_kriteria,
    filter_tasks_repo,
)
from planpulse.utils.search_sort import (
    binary_search_id,
    cek_urutan_status,
    insertion_sort_data,
    linear_search_keyword,
    urutkan_dengan_argsort,
)
from planpulse.utils.validators import validasi_status_tugas

# Kolom hasil sortir_tugas (dipakai CLI untuk mencetak tabel)
_KOLOM_SORTIR = ["task_id", "nama", "deadline", "priority", "status", "pic", "divisi"]
_URUTAN_PRIORITAS = {p: idx for idx, p in enumerate(PRIORITAS_TUGAS, start=1)}


def _hitung_status(status: np.ndarray) -> dict[str, int]:
    """Hitung jumlah tugas per status baku dengan np.unique (FR-01)."""
    dasar = {s: 0 for s in STATUS_TUGAS}
    if status.size:
        label, jumlah = np.unique(status, return_counts=True)
        for nama, n in zip(label, jumlah):
            if str(nama) in dasar:
                dasar[str(nama)] = int(n)
    return dasar


def _ringkas(status: np.ndarray) -> dict:
    """Bangun ringkasan progres dari array status satu kelompok tugas."""
    status_belum, status_berjalan, status_selesai, status_tertunda = STATUS_TUGAS
    dasar = _hitung_status(status)
    total = sum(dasar.values())

    # np.mean(status == status_selesai) = proporsi tugas selesai; 0 bila data kosong
    persen = round(float(np.mean(status == status_selesai)) * 100, 1) if total > 0 else 0

    return {
        "total": total,
        "selesai": dasar[status_selesai],
        "berjalan": dasar[status_berjalan],
        "belum": dasar[status_belum],
        "tertunda": dasar[status_tertunda],
        "persen": persen,
    }


def hitung_progres_total(koneksi, division_id: str | None = None) -> dict:
    """Hitung progres keseluruhan (FR-01), opsional dibatasi satu divisi.

    Returns:
        Dictionary: total, selesai, berjalan, belum, tertunda, persen.
        Data kosong menghasilkan persen 0 (tanpa pembagian nol).
    """
    baris = ambil_status_tasks(koneksi, division_id)
    status = np.array([r[0] for r in baris], dtype=object)
    return _ringkas(status)


def hitung_progres_per_divisi(koneksi, division_id: str | None = None) -> dict:
    """Hitung progres per divisi (FR-01).

    Returns:
        Dictionary nama_divisi -> {total, selesai, berjalan, belum, tertunda, persen}.
    """
    baris = ambil_status_divisi_tasks(koneksi, division_id)
    if not baris:
        return {}
    divisi = np.array([r[0] for r in baris], dtype=object)
    status = np.array([r[1] for r in baris], dtype=object)
    hasil: dict[str, dict] = {}
    for nama in sorted({str(d) for d in divisi}):
        # Masking boolean: ambil hanya status milik divisi ini
        hasil[nama] = _ringkas(status[divisi == nama])
    return hasil


def rekap_status(koneksi, division_id: str | None = None) -> dict:
    """Rekap jumlah tugas per status (FR-01)."""
    return hitung_progres_total(koneksi, division_id)


def _ke_date(nilai) -> date:
    """Pastikan deadline bertipe date (konektor dapat mengembalikan str)."""
    if isinstance(nilai, date):
        return nilai
    return date.fromisoformat(str(nilai)[:10])


def cari_tugas_kritis(
    koneksi,
    user_id: int | None = None,
    division_id: str | None = None,
    hari_ini: date | None = None,
    batas_hari: int = BATAS_HARI,
) -> dict[str, list[tuple]]:
    """Klasifikasikan tugas belum selesai: terlambat dan mendekati deadline (FR-08).

    Sisa hari dihitung sebagai array NumPy lalu dipilah dengan np.where.
    Tugas berstatus Selesai tidak pernah ikut (difilter di repository).

    Returns:
        {"terlambat": [...], "mendekati": [...]}; tiap baris berisi
        (task_id, nama, deadline, nama_divisi, pic_nama, pic_id, sisa_hari).
    """
    baris = ambil_tasks_kritis(
        koneksi, user_id=user_id, division_id=division_id, batas_hari=batas_hari
    )
    if not baris:
        return {"terlambat": [], "mendekati": []}
    acuan = hari_ini or date.today()
    sisa = np.array([(_ke_date(r[2]) - acuan).days for r in baris])
    idx_terlambat = np.where(sisa < 0)[0]
    idx_mendekati = np.where((sisa >= 0) & (sisa <= batas_hari))[0]
    return {
        "terlambat": [tuple(baris[i]) + (int(sisa[i]),) for i in idx_terlambat],
        "mendekati": [tuple(baris[i]) + (int(sisa[i]),) for i in idx_mendekati],
    }


def filter_tugas(
    koneksi,
    event_id: str | None = None,
    pic: str | int | None = None,
    status: str | None = None,
    mulai_tgl: str | None = None,
    akhir_tgl: str | None = None,
    division_id: str | None = None,
) -> list[tuple]:
    """Filter tugas menurut event, divisi, PIC, status, dan rentang deadline (FR-02).

    Raises:
        ValueError: status filter tidak termasuk nilai baku.
    """
    if status is not None:
        valid, pesan = validasi_status_tugas(status)
        if not valid:
            raise ValueError(pesan)
    return filter_tasks_repo(
        koneksi,
        event_id=event_id,
        division_id=division_id,
        pic_id=pic,
        status=status,
        mulai_tgl=mulai_tgl,
        akhir_tgl=akhir_tgl,
    )


def cari_tugas(
    koneksi,
    kriteria: str,
    nilai: str,
    event_id: str | None = None,
    division_id: str | None = None,
) -> list[tuple]:
    """Cari tugas menurut id, nama, pic, status, atau semua dalam satu event (FR-02).

    - id   : binary search pada ID yang sudah diurutkan.
    - nama : linear search kata kunci (cocok sebagian, tidak peka huruf besar/kecil).
    - pic/status : pencocokan tepat lewat query.

    Returns:
        Baris (task_id, nama, deadline, prioritas, status).

    Raises:
        ValueError: kriteria tidak didukung atau status tidak valid.
    """
    kriteria = kriteria.lower()

    if kriteria == "id":
        baris = ambil_tasks_untuk_sortir(koneksi, division_id=division_id)
        baris = sorted(baris, key=lambda r: r[0])  # prasyarat binary search
        posisi = binary_search_id([r[0] for r in baris], nilai)
        return [] if posisi is None else [tuple(baris[posisi][:5])]

    if kriteria == "nama":
        baris = ambil_tasks_untuk_sortir(koneksi, division_id=division_id)
        daftar_nama = [r[1] for r in baris]
        hasil: list[tuple] = []
        mulai = 0
        while True:
            posisi = linear_search_keyword(daftar_nama[mulai:], nilai)
            if posisi is None:
                break
            hasil.append(tuple(baris[mulai + posisi][:5]))
            mulai += posisi + 1
        return hasil

    if kriteria in ("pic", "status"):
        if kriteria == "status":
            valid, pesan = validasi_status_tugas(nilai)
            if not valid:
                raise ValueError(pesan)
        return cari_tasks_theo_kriteria(koneksi, kriteria, nilai, division_id)

    if kriteria == "semua" and event_id:
        baris = ambil_tasks_theo_event(koneksi, event_id)
        if division_id is not None:
            baris = [r for r in baris if str(r[4]) == str(division_id)]
        return baris

    raise ValueError(
        f"Kriteria pencarian '{kriteria}' tidak didukung. Gunakan: id, nama, pic, status."
    )


def sortir_tugas(
    koneksi,
    event_id: str | None = None,
    theo: str = "deadline",
    division_id: str | None = None,
    metode: str = "manual",
) -> pd.DataFrame:
    """Urutkan tugas menurut deadline, priority, nama, atau status (FR-02).

    Args:
        theo: deadline (terdekat dulu), priority (Tinggi dulu), nama (A-Z), status.
        metode: "manual" memakai insertion sort buatan sendiri; "numpy" memakai
            np.argsort. Keduanya menghasilkan urutan yang sama.

    Raises:
        ValueError: kriteria sortir atau metode tidak didukung.
    """
    if theo not in ("deadline", "priority", "nama", "status"):
        raise ValueError(
            f"Kriteria sorting '{theo}' tidak didukung. "
            "Gunakan: deadline, priority, nama, status."
        )
    if metode not in ("manual", "numpy"):
        raise ValueError("Metode sortir harus 'manual' atau 'numpy'.")

    baris = ambil_tasks_untuk_sortir(koneksi, event_id=event_id, division_id=division_id)
    if not baris:
        return pd.DataFrame(columns=_KOLOM_SORTIR)

    data = [dict(zip(_KOLOM_SORTIR, r)) for r in baris]
    if theo == "priority":
        kunci, turun = "_rank", True
        for d in data:
            d["_rank"] = _URUTAN_PRIORITAS.get(d["priority"], 0)
    elif theo == "status":
        kunci, turun = "_rank", False
        for d in data:
            d["_rank"] = cek_urutan_status(d["status"])
    else:
        kunci, turun = theo, False

    urut = insertion_sort_data if metode == "manual" else urutkan_dengan_argsort
    terurut = urut(data, kunci, turun)
    return pd.DataFrame(terurut, columns=_KOLOM_SORTIR)


def tampilkan_dashboard(
    koneksi, division_id: str | None = None, hari_ini: date | None = None
) -> None:
    """Cetak dashboard progres (FR-01) dan ringkasan tugas kritis (FR-08).

    division_id membatasi dashboard ke satu divisi (untuk KOORDINATOR).
    """
    total = hitung_progres_total(koneksi, division_id)
    per_divisi = hitung_progres_per_divisi(koneksi, division_id)
    kritis = cari_tugas_kritis(koneksi, division_id=division_id, hari_ini=hari_ini)

    print("\n=== DASHBOARD ===")
    print(f"Progres keseluruhan : {total['persen']} %")
    print(
        f"Rekap status        : Belum {total['belum']} | Sedang {total['berjalan']} | "
        f"Selesai {total['selesai']} | Tertunda {total['tertunda']}"
    )
    if per_divisi:
        ringkas = " | ".join(f"{n} {d['persen']} %" for n, d in per_divisi.items())
        print(f"Progres per divisi  : {ringkas}")
    else:
        print("Progres per divisi  : (belum ada data)")
    print(
        f"Tugas terlambat     : {len(kritis['terlambat'])} | "
        f"Mendekati deadline (<= {BATAS_HARI} hari): {len(kritis['mendekati'])}"
    )

    for judul, kunci in (("Terlambat", "terlambat"), ("Mendekati deadline", "mendekati")):
        if kritis[kunci]:
            print(f"\n{judul}:")
            for r in kritis[kunci]:
                print(f"  - {r[0]} {r[1]} (deadline {r[2]}, {r[3]}, PIC: {r[4]})")
