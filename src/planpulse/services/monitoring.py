"""Monitoring and Dashboard module (Processes 4.1 to 4.3) for PlanPulse Version 1 (MF).

Provides progress dashboard functions (with NumPy), task filter/cari/sortir
using utils/search_sort.py, and critical deadline checking.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.planpulse.repositories.koneksi import KoneksiMariaDB
from src.planpulse.repositories.task_repo import (
    ambil_semua_tasks,
    ambil_tasks_theo_divisi,
    ambil_tasks_theo_event,
    ambil_tasks_untuk_sortir,
    cari_tasks_theo_kriteria,
    filter_tasks_repo,
    rekap_jumlah_status_tasks,
    rekap_status_per_divisi,
)
from src.planpulse.services.status_kendala import cek_tugas_kritis
from src.planpulse.utils.search_sort import (
    binary_search_id,
    insertion_sort_data,
    linear_search_keyword,
)
from src.planpulse.utils.validators import validasi_status_tugas


def hitung_progres_total(
    koneksi: KoneksiMariaDB, division_id: str | None = None
) -> dict:
    """Hitung progres keseluruhan tugas (atau per divisi jika division_id diisi)."""
    results = rekap_jumlah_status_tasks(koneksi, division_id=division_id)

    dasar = {"Belum Mulai": 0, "Sedang Dikerjakan": 0, "Selesai": 0, "Tertunda": 0}
    for row in results:
        status = row[0]
        jlh = int(row[1])
        if status in dasar:
            dasar[status] = jlh

    # Hitung persentase selesai dengan array NumPy jika ada tugas
    counts = np.array(
        [
            dasar["Belum Mulai"],
            dasar["Sedang Dikerjakan"],
            dasar["Selesai"],
            dasar["Tertunda"],
        ],
        dtype=int,
    )
    total = int(np.sum(counts))
    persen = round(float(dasar["Selesai"]) / total * 100, 1) if total > 0 else 0.0

    return {
        "total": total,
        "selesai": dasar["Selesai"],
        "berjalan": dasar["Sedang Dikerjakan"],
        "belum": dasar["Belum Mulai"],
        "tertunda": dasar["Tertunda"],
        "persen": persen,
    }


def hitung_progres_per_divisi(
    koneksi: KoneksiMariaDB, division_id: str | None = None
) -> dict:
    """Hitung progres per divisi."""
    results = rekap_status_per_divisi(koneksi, division_id=division_id)

    status_map = {
        "Selesai": "selesai",
        "Sedang Dikerjakan": "berjalan",
        "Belum Mulai": "belum",
        "Tertunda": "tertunda",
    }

    dasar: dict[str, dict[str, float | int]] = {}
    for row in results:
        div = row[0]
        status = row[1]
        jlh = int(row[2])
        if div not in dasar:
            dasar[div] = {
                "total": 0,
                "selesai": 0,
                "berjalan": 0,
                "belum": 0,
                "tertunda": 0,
            }
        dasar[div]["total"] += jlh
        mapped_key = status_map.get(status)
        if mapped_key is not None:
            dasar[div][mapped_key] += jlh

    for data in dasar.values():
        total = data["total"]
        data["persen"] = round(data["selesai"] / total * 100, 1) if total > 0 else 0

    return dasar


def rekap_status(
    koneksi: KoneksiMariaDB, division_id: str | None = None
) -> dict:
    """Rekap status tugas keseluruhan."""
    return hitung_progres_total(koneksi, division_id=division_id)


def filter_tugas(
    koneksi: KoneksiMariaDB,
    event_id: str | None = None,
    pic: str | int | None = None,
    status: str | None = None,
    mulai_tgl: str | None = None,
    akhir_tgl: str | None = None,
    division_id: str | None = None,
) -> list[tuple]:
    """Filter tugas berdasarkan kombinasi event, divisi, PIC, status, dan tanggal."""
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
    koneksi: KoneksiMariaDB,
    kriteria: str,
    nilai: str,
    event_id: str | None = None,
    division_id: str | None = None,
) -> list[tuple]:
    """Cari tugas menurut kriteria (id, nama, pic, status, atau semua).

    Untuk pencarian ID menggunakan binary search pada ID terurut, dan untuk
    kata kunci nama memanfaatkan linear search di layer utils/search_sort.py.
    """
    kriteria = kriteria.lower()

    if kriteria == "id":
        semua = (
            ambil_tasks_theo_divisi(koneksi, division_id)
            if division_id is not None
            else ambil_semua_tasks(koneksi)
        )
        # Urutkan data menurut task_id lalu cari dengan binary search
        terurut = sorted(semua, key=lambda r: str(r[0]))
        daftar_id = [str(r[0]) for r in terurut]
        idx = binary_search_id(daftar_id, nilai)
        if idx is not None:
            row = terurut[idx]
            return [(row[0], row[1], row[6], row[7], row[8])]
        return cari_tasks_theo_kriteria(koneksi, "id", nilai, division_id=division_id)

    if kriteria == "nama":
        semua = (
            ambil_tasks_theo_divisi(koneksi, division_id)
            if division_id is not None
            else ambil_semua_tasks(koneksi)
        )
        hasil: list[tuple] = []
        # Gunakan linear_search_keyword pada setiap item nama tugas
        for row in semua:
            if linear_search_keyword([str(row[1])], nilai) is not None:
                hasil.append((row[0], row[1], row[6], row[7], row[8]))
        if hasil:
            return hasil
        return cari_tasks_theo_kriteria(koneksi, "nama", nilai, division_id=division_id)

    if kriteria == "pic":
        return cari_tasks_theo_kriteria(koneksi, "pic", nilai, division_id=division_id)

    if kriteria == "status":
        valid, pesan = validasi_status_tugas(nilai)
        if not valid:
            raise ValueError(pesan)
        return cari_tasks_theo_kriteria(
            koneksi, "status", nilai, division_id=division_id
        )

    if kriteria == "semua" and event_id:
        return ambil_tasks_theo_event(koneksi, event_id)

    print(f"Kriteria pencarian '{kriteria}' tidak didukung.")
    return []


def sortir_tugas(
    koneksi: KoneksiMariaDB,
    event_id: str | None = None,
    theo: str = "deadline",
    division_id: str | None = None,
) -> pd.DataFrame:
    """Sortir tugas berdasarkan deadline, priority, nama, atau status."""
    results = ambil_tasks_untuk_sortir(
        koneksi, event_id=event_id, division_id=division_id
    )

    kolom = ["task_id", "nama", "deadline", "priority", "status", "pic", "divisi"]
    if not results:
        return pd.DataFrame(columns=kolom)

    # Jalankan insertion sort manual pada list dictionary untuk kriteria utama
    records = [
        {
            "task_id": r[0],
            "nama": r[1],
            "deadline": str(r[2]) if r[2] is not None else "",
            "priority": r[3],
            "status": r[4],
            "pic": r[5],
            "divisi": r[6],
        }
        for r in results
    ]

    urutan_status = {
        "Belum Mulai": 1,
        "Sedang Dikerjakan": 2,
        "Selesai": 3,
        "Tertunda": 4,
    }
    urutan_priority = {"Tinggi": 3, "Sedang": 2, "Rendah": 1}

    if theo == "deadline":
        sorted_records = insertion_sort_data(records, "deadline")
        return pd.DataFrame(sorted_records, columns=kolom)
    if theo == "priority":
        for rec in records:
            rec["_rank"] = urutan_priority.get(str(rec["priority"]), 0)
        sorted_records = insertion_sort_data(records, "_rank", reverse=True)
        for rec in sorted_records:
            rec.pop("_rank", None)
        return pd.DataFrame(sorted_records, columns=kolom)
    if theo == "nama":
        sorted_records = insertion_sort_data(records, "nama")
        return pd.DataFrame(sorted_records, columns=kolom)
    if theo == "status":
        for rec in records:
            rec["_rank"] = urutan_status.get(str(rec["status"]), 0)
        sorted_records = insertion_sort_data(records, "_rank")
        for rec in sorted_records:
            rec.pop("_rank", None)
        return pd.DataFrame(sorted_records, columns=kolom)

    print(
        f"Kriteria sorting '{theo}' tidak didukung. Gunakan: deadline, priority, nama, status"
    )
    return pd.DataFrame(records, columns=kolom)


def tampilkan_dashboard(
    koneksi: KoneksiMariaDB, division_id: str | None = None
) -> None:
    """Tampilkan dashboard progres lengkap di terminal."""
    rekap = hitung_progres_total(koneksi, division_id=division_id)

    print("\n=== DASHBOARD PROGRES ===")
    print(f"Progres keseluruhan: {rekap['persen']}%")
    print(
        f"Rekap status       : Belum {rekap['belum']} | "
        f"Sedang {rekap['berjalan']} | Selesai {rekap['selesai']} | "
        f"Tertunda {rekap['tertunda']}"
    )

    print("\nRekap per divisi:")
    div_progres = hitung_progres_per_divisi(koneksi, division_id=division_id)
    if div_progres:
        for div, data in div_progres.items():
            print(f"  {div}: {data['selesai']}/{data['total']} ({data['persen']}%)")
    else:
        print("  Belum ada data tugas per divisi.")

    print("\nTugas kritis (deadline dalam 3 hari):")
    kritis = cek_tugas_kritis(koneksi, division_id=division_id)
    if kritis:
        for row in kritis:
            print(f"  - {row[1]} (Deadline: {row[2]}, Div: {row[3]}, PIC: {row[4]})")
    else:
        print("  Tidak ada tugas kritis.")
