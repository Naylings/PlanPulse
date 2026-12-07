"""Modul monitoring dashboard & tracking (Proses 4.1 s.d. 4.4) untuk PlanPulse Versi 1 (MF).

Menyediakan fungsi dashboard progres, searching/sorting tugas,
periksa deadline kritis, dan tampilkan notifikasi.
Referensi DFD: Proses 4.1 s.d. 4.4
"""

from __future__ import annotations

import pandas as pd

from src.planpulse.repositories.task_repo import ambil_tasks_theo_event
from src.planpulse.services.status_kendala import cek_tugas_kritis
from src.planpulse.utils.validators import validasi_status_tugas


def hitung_progres_total(koneksi) -> dict:
    """Hitung progres keseluruhan tugas.

    Returns:
        Dictionary dengan total, selesai, berjalan, belum, tertunda, persen.
    """
    query = "SELECT status, COUNT(*) as jlh FROM tasks GROUP BY status"
    results = koneksi.select(query)

    dasar = {"Belum Mulai": 0, "Sedang Dikerjakan": 0, "Selesai": 0, "Tertunda": 0}
    for row in results:
        status = row[0]
        jlh = row[1]
        if status in dasar:
            dasar[status] = jlh

    total = sum(dasar.values())
    return {
        "total": total,
        "selesai": dasar["Selesai"],
        "berjalan": dasar["Sedang Dikerjakan"],
        "belum": dasar["Belum Mulai"],
        "tertunda": dasar["Tertunda"],
        "persen": round(dasar["Selesai"] / total * 100, 1) if total > 0 else 0,
    }


def hitung_progres_per_divisi(koneksi) -> dict:
    """Hitung progres per divisi.

    Returns:
        Dictionary nama_divisi -> {total, selesai, berjalan, belum, tertunda, persen}.
    """
    query = """
        SELECT d.nama_divisi, t.status, COUNT(*) as jlh
        FROM tasks t
        JOIN divisions d ON t.division_id = d.division_id
        GROUP BY d.nama_divisi, t.status
    """
    results = koneksi.select(query)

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
        jlh = row[2]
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
        if total > 0:
            data["persen"] = round(data["selesai"] / total * 100, 1)
        else:
            data["persen"] = 0

    return dasar


def rekap_status(koneksi) -> dict:
    """Rekap status tugas keseluruhan.

    Returns:
        Dictionary dengan breakdown per status.
    """
    return hitung_progres_total(koneksi)


def filter_tugas(
    koneksi,
    event_id: str | None = None,
    pic: str | int | None = None,
    status: str | None = None,
    mulai_tgl: str | None = None,
    akhir_tgl: str | None = None,
) -> list[tuple]:
    """Filter tugas berdasarkan berbagai kriteria.

    Args:
        koneksi: Instance KoneksiMariaDB.
        event_id: ID event (opsional).
        pic: ID PIC (opsional).
        status: Status tugas (opsional).
        mulai_tgl: Tanggal mulai (format YYYY-MM-DD, opsional).
        akhir_tgl: Tanggal akhir (format YYYY-MM-DD, opsional).

    Returns:
        List of tuples tugas yang sesuai filter.
    """
    dari_query = """
        SELECT t.task_id, t.nama, t.deadline, t.prioritas, t.status,
               u.nama AS pic_nama, d.nama_divisi
        FROM tasks t
        LEFT JOIN users u ON t.pic_id = u.user_id
        LEFT JOIN divisions d ON t.division_id = d.division_id
        WHERE 1=1
    """
    params: list[object] = []

    if event_id is not None:
        dari_query += " AND t.event_id = ?"
        params.append(event_id)
    if pic is not None:
        dari_query += " AND t.pic_id = ?"
        params.append(pic)
    if status is not None:
        valid, pesan = validasi_status_tugas(status)
        if not valid:
            raise ValueError(pesan)
        dari_query += " AND t.status = ?"
        params.append(status)
    if mulai_tgl is not None:
        dari_query += " AND t.deadline >= ?"
        params.append(mulai_tgl)
    if akhir_tgl is not None:
        dari_query += " AND t.deadline <= ?"
        params.append(akhir_tgl)

    return koneksi.select(dari_query, tuple(params) if params else None)


def cari_tugas(
    koneksi, kriteria: str, nilai: str, event_id: str | None = None
) -> list[tuple]:
    """Cari tugas berdasarkan kriteria tertentu.

    Fitur pencarian:
        - menurut ID (task_id)
        - menurut nama tugas
        - menurut PIC
        - menurut status
        - menurut event_id (opsional)

    Args:
        koneksi: Instance KoneksiMariaDB.
        kriteria: Kriteria pencarian (id, nama, pic, status).
        nilai: Nilai yang dicari.
        event_id: ID event (opsional, untuk membatasi scope pencarian).

    Returns:
        List of tuples yang sesuai kriteria pencarian.
    """
    kriteria = kriteria.lower()

    if kriteria == "id":
        query = "SELECT task_id, nama, deadline, prioritas, status FROM tasks WHERE task_id = ?"
        return koneksi.select(query, (nilai,))
    elif kriteria == "nama":
        query = "SELECT task_id, nama, deadline, prioritas, status FROM tasks WHERE nama LIKE ?"
        return koneksi.select(query, (f"%{nilai}%",))
    elif kriteria == "pic":
        query = "SELECT task_id, nama, deadline, prioritas, status FROM tasks WHERE pic_id = ?"
        return koneksi.select(query, (nilai,))
    elif kriteria == "status":
        valid, pesan = validasi_status_tugas(nilai)
        if not valid:
            raise ValueError(pesan)
        query = "SELECT task_id, nama, deadline, prioritas, status FROM tasks WHERE status = ?"
        return koneksi.select(query, (nilai,))
    elif kriteria == "semua" and event_id:
        return ambil_tasks_theo_event(koneksi, event_id)
    else:
        print(f"Kriteria pencarian '{kriteria}' tidak didukung.")
        return []


def sortir_tugas(
    koneksi, event_id: str | None = None, theo: str = "deadline"
) -> pd.DataFrame:
    """Sortir tugas berdasarkan kunci tertentu menggunakan pandas.

    Fitur sorting:
        - Menurut deadline (terdekat ke terjauh)
        - Menurut priority (Tinggi -> Rendah)
        - Menurut nama tugas (A-Z)
        - Menurut status (urutan kustom: Belum Mulai > Sedang Dikerjakan > Selesai > Tertunda)

    Args:
        koneksi: Instance KoneksiMariaDB.
        event_id: ID event (opsional, untuk filter).
        theo: Kriteria sorting (deadline, priority, nama, status).

    Returns:
        pandas DataFrame yang sudah di-sortir.
    """
    dari_query = """
        SELECT t.task_id, t.nama, t.deadline, t.prioritas, t.status,
               u.nama AS pic_nama, d.nama_divisi
        FROM tasks t
        LEFT JOIN users u ON t.pic_id = u.user_id
        LEFT JOIN divisions d ON t.division_id = d.division_id
    """
    params: list[object] = []

    if event_id is not None:
        dari_query += " WHERE t.event_id = ?"
        params.append(event_id)

    results = koneksi.select(dari_query, tuple(params) if params else None)

    if not results:
        return pd.DataFrame(
            columns=[
                "task_id",
                "nama",
                "deadline",
                "priority",
                "status",
                "pic",
                "divisi",
            ]
        )

    df = pd.DataFrame(
        results,
        columns=["task_id", "nama", "deadline", "priority", "status", "pic", "divisi"],
    )

    urutan_status = {
        "Belum Mulai": 1,
        "Sedang Dikerjakan": 2,
        "Selesai": 3,
        "Tertunda": 4,
    }

    if theo == "deadline":
        df_sorted = df.sort_values(by="deadline", na_position="last")
    elif theo == "priority":
        urutan_priority = {"Tinggi": 3, "Sedang": 2, "Rendah": 1}
        df["priority_rank"] = df["priority"].map(lambda p: urutan_priority.get(p, 0))
        df_sorted = df.sort_values(by="priority_rank", ascending=False)
        df_sorted = df_sorted.drop(columns=["priority_rank"])
    elif theo == "nama":
        df_sorted = df.sort_values(by="nama")
    elif theo == "status":
        df_sorted = df.copy()
        df_sorted["status_rank"] = df_sorted["status"].map(
            lambda s: urutan_status.get(s, 0)
        )
        df_sorted = df_sorted.sort_values(by="status_rank")
        df_sorted = df_sorted.drop(columns=["status_rank"])
    else:
        print(
            f"Kriteria sorting '{theo}' tidak didukung. Gunakan: deadline, priority, nama, status"
        )
        return df

    return df_sorted


def tampilkan_dashboard(koneksi) -> None:
    """Tampilkan dashboard progres lengkap di terminal.

    Menampilkan:
        - Progres keseluruhan (persentase, rekap status)
        - Progres per divisi
        - Tugas terlambat/mendekati deadline
    """
    dari_query = """
        SELECT t.status, COUNT(*) as jlh
        FROM tasks t
        GROUP BY t.status
    """
    results = koneksi.select(dari_query)

    dasar = {"Belum Mulai": 0, "Sedang Dikerjakan": 0, "Selesai": 0, "Tertunda": 0}
    for row in results:
        status = row[0]
        jlh = row[1]
        if status in dasar:
            dasar[status] = jlh

    total = sum(dasar.values())
    persen = round(dasar["Selesai"] / total * 100, 1) if total > 0 else 0

    print("\n=== DASHBOARD PROGRES ===")
    print(f"Progres keseluruhan: {persen}%")
    print(
        f"Rekap status       : Belum {dasar['Belum Mulai']} | "
        f"Sedang {dasar['Sedang Dikerjakan']} | Selesai {dasar['Selesai']} | "
        f"Tertunda {dasar['Tertunda']}"
    )

    print("\nRekap per divisi:")
    div_progres = hitung_progres_per_divisi(koneksi)
    for div, data in div_progres.items():
        print(f"  {div}: {data['selesai']}/{data['total']} ({data['persen']}%)")

    print("\nTugas kritis (deadline dalam 3 hari):")
    kritis = cek_tugas_kritis(koneksi)
    if kritis:
        for row in kritis:
            print(f"  - {row[1]} (Deadline: {row[2]}, Div: {row[3]}, PIC: {row[4]})")
    else:
        print("  Tidak ada tugas kritis.")
