"""Modul untuk data tugas SOP dan PIC."""

from __future__ import annotations

import pandas as pd

from dataclasses import dataclass

from planpulse.database import KoneksiMariaDB, load_config


@dataclass
class Task:
    """Representasi data tugas SOP."""

    task_id: str
    event_id: str
    division_id: str | None
    task_name: str
    pic: str
    deadline: str  # Format YYYY-MM-DD
    priority: str = "Rendah"
    status: str = "Belum Mulai"

    def to_dict(self) -> dict[str, str]:
        """Konversi objek Task menjadi dictionary."""
        return {
            "task_id": self.task_id,
            "event_id": self.event_id,
            "division_id": self.division_id or "",
            "task_name": self.task_name,
            "pic": self.pic,
            "deadline": self.deadline,
            "priority": self.priority,
            "status": self.status,
        }


def _with_db(config_path: str | None = None) -> KoneksiMariaDB | None:
    config = load_config(config_path)
    db = KoneksiMariaDB(config)
    if db.sambungkan():
        return db
    return None


def insert_task(task: Task, config_path: str | None = None) -> int:
    """Masukkan tugas ke database.

    Args:
        task: Object Task yang akan disimpan.
        config_path: Path ke file konfigurasi.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    db = _with_db(config_path)
    if db is None:
        return 0

    try:
        query = (
            "INSERT INTO tasks (task_id, event_id, division_id, task_name, pic, "
            "deadline, priority, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
        )
        params = (
            task.task_id,
            task.event_id,
            task.division_id,
            task.task_name,
            task.pic,
            task.deadline,
            task.priority,
            task.status,
        )
        return db.insert(query, params)
    finally:
        db.tutup_koneksi()


def get_tasks_by_event(event_id: str, config_path: str | None = None) -> list[tuple]:
    """Ambil semua tugas untuk event tertentu.

    Args:
        event_id: ID event untuk filter.
        config_path: Path ke file konfigurasi.

    Returns:
        List of tuples dari query SELECT.
    """
    db = _with_db(config_path)
    if db is None:
        return []

    try:
        query = "SELECT * FROM tasks WHERE event_id = ?"
        return db.select(query, (event_id,))
    finally:
        db.tutup_koneksi()


def get_tasks_by_pic(pic: str, config_path: str | None = None) -> list[tuple]:
    """Ambil tugas berdasarkan PIC.

    Args:
        pic: Nama PIC untuk filter.
        config_path: Path ke file konfigurasi.

    Returns:
        List of tuples dari query SELECT.
    """
    db = _with_db(config_path)
    if db is None:
        return []

    try:
        query = "SELECT * FROM tasks WHERE pic = ?"
        return db.select(query, (pic,))
    finally:
        db.tutup_koneksi()


def update_task_status(
    task_id: str, new_status: str, config_path: str | None = None
) -> int:
    """Update status tugas.

    Args:
        task_id: ID tugas yang akan diupdate.
        new_status: Status baru.
        config_path: Path ke file konfigurasi.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    db = _with_db(config_path)
    if db is None:
        return 0

    try:
        query = "UPDATE tasks SET status = ? WHERE task_id = ?"
        return db.update(query, (new_status, task_id))
    finally:
        db.tutup_koneksi()


def update_task_priority(
    task_id: str, new_priority: str, config_path: str | None = None
) -> int:
    """Update prioritas tugas.

    Args:
        task_id: ID tugas yang akan diupdate.
        new_priority: Prioritas baru.
        config_path: Path ke file konfigurasi.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    db = _with_db(config_path)
    if db is None:
        return 0

    try:
        query = "UPDATE tasks SET priority = ? WHERE task_id = ?"
        return db.update(query, (new_priority, task_id))
    finally:
        db.tutup_koneksi()


def tampilkan_tugas(event_id: str, config_path: str | None = None) -> None:
    """Menampilkan daftar tugas dalam tabel pandas yang rapi.

    Args:
        event_id: ID event untuk filter tugas.
        config_path: Path ke file konfigurasi database.

    Fitur:
        - Menggunakan pandas DataFrame untuk format tabel yang terstruktur
        - Menampilkan kolom: ID, Nama Tugas, PIC, Deadline, Priority, Status
        - Filter otomatis berdasarkan event_id
        - Ringkasan statistik status tugas
    """
    db = _with_db(config_path)
    if db is None:
        print("Koneksi database gagal. Tidak dapat menampilkan tugas.")
        return

    try:
        query = "SELECT * FROM tasks WHERE event_id = ?"
        results = db.select(query, (event_id,))

        if not results:
            print(f"Tidak ada tugas untuk event {event_id}.")
            return

        # Konversi ke DataFrame pandas untuk tampilan rapi
        df = pd.DataFrame(results, columns=[
            "task_id", "event_id", "division_id", "task_name",
            "pic", "deadline", "priority", "status"
        ])

        print(f"\n=== Daftar Tugas untuk Event {event_id} ===")
        print(df.to_string(index=False))

        # Ringkasan statistik
        total = len(df)
        selesai = len(df[df["status"] == "Selesai"])
        berjalan = len(df[df["status"] == "Proses"])
        belum = len(df[df["status"] == "Belum Mulai"])
        tertunda = len(df[df["status"] == "Tertunda"])

        print(f"\nRingkasan: Total={total} | Selesai={selesai} | "
              f"Berjalan={berjalan} | Belum={belum} | Tertunda={tertunda}")

    finally:
        db.tutup_koneksi()


def cari_tugas(kriteria: str, nilai: str, event_id: str | None = None, config_path: str | None = None) -> list[tuple]:
    """Cari tugas berdasarkan kriteria tertentu.

    Fitur pencarian:
        - According to ID (task_id)
        - According to nama tugas
        - According to PIC
        - According to status
        - According to event_id (opsional)

    Args:
        kriteria: Kriteria pencarian (id, nama, pic, status)
        nilai: Nilai yang dicari
        event_id: ID event (opsional, untuk membatasi scope pencarian)
        config_path: Path ke file konfigurasi database.

    Returns:
        List of tuples yang sesuai dengan kriteria pencarian.
    """
    db = _with_db(config_path)
    if db is None:
        return []

    try:
        kriteria = kriteria.lower()

        if kriteria == "id":
            query = "SELECT * FROM tasks WHERE task_id = ?"
            results = db.select(query, (nilai,))
        elif kriteria == "nama":
            query = "SELECT * FROM tasks WHERE task_name LIKE ?"
            results = db.select(query, (f"%{nilai}%",))
        elif kriteria == "pic":
            query = "SELECT * FROM tasks WHERE pic = ?"
            results = db.select(query, (nilai,))
        elif kriteria == "status":
            query = "SELECT * FROM tasks WHERE status = ?"
            results = db.select(query, (nilai,))
        elif kriteria == "semua" and event_id:
            query = "SELECT * FROM tasks WHERE event_id = ?"
            results = db.select(query, (event_id,))
        else:
            print(f"Kriteri pencarian '{kriteria}' tidak didukung.")
            return []

        return results
    finally:
        db.tutup_koneksi()


def sortir_tugas(event_id: str, theo: str = "deadline", config_path: str | None = None) -> None:
    """Sortir tugas berdasarkan kunci tertentu menggunakan pandas.

    Fitur sorting:
        - Menurut deadline (terdekat ke termurah)
        - Menurut priority (Tinggi -> Rendah)
        - Menurut nama tugas (A-Z)
        - Menurut status (urutan kustom)

    Args:
        event_id: ID event untuk filter tugas.
        theo: Kriteria sorting (deadline, priority, nama, status).
        config_path: Path ke file konfigurasi database.
    """
    db = _with_db(config_path)
    if db is None:
        print("Koneksi database gagal. Tidak dapat sorsih tugas.")
        return

    try:
        query = "SELECT * FROM tasks WHERE event_id = ?"
        results = db.select(query, (event_id,))

        if not results:
            print(f"Tidak ada tugas untuk event {event_id}.")
            return

        # Konversi ke DataFrame pandas untuk sorting
        df = pd.DataFrame(results, columns=[
            "task_id", "event_id", "division_id", "task_name",
            "pic", "deadline", "priority", "status"
        ])

        # Urutan status kustom
        urutan_status = ["Belum Mulai", "Proses", "Selesai", "Tertunda"]

        if theo == "deadline":
            df_sorted = df.sort_values(by="deadline", na_position="last")
        elif theo == "priority":
            urutan_priority = {"Tinggi": 3, "Sedang": 2, "Rendah": 1}
            df["priority_rank"] = df["priority"].map(urutan_priority)
            df_sorted = df.sort_values(by="priority_rank", ascending=False)
            df_sorted = df_sorted.drop(columns=["priority_rank"])
        elif theo == "nama":
            df_sorted = df.sort_values(by="task_name")
        elif theo == "status":
            df_sorted = df.copy()
            df_sorted["status_rank"] = df_sorted["status"].map(
                {status: idx for idx, status in enumerate(urutan_status)}
            )
            df_sorted = df_sorted.sort_values(by="status_rank")
            df_sorted = df_sorted.drop(columns=["status_rank"])
        else:
            print(f"Kriteria sorting '{theo}' tidak didukung. Gunakan: deadline, priority, nama, status")
            return

        print(f"\n=== Sortir Tugas untuk Event {event_id} ( berdasarkan {theo} ) ===")
        print(df_sorted.to_string(index=False))

        total = len(df_sorted)
        print(f"Total tugas: {total}")

    finally:
        db.tutup_koneksi()


def filter_tugas(event_id: str | None = None, pic: str | None = None,
                 status: str | None = None, mulai_tgl: str | None = None,
                 akhir_tgl: str | None = None, config_path: str | None = None) -> list[tuple]:
    """Filter tugas berdasarkan berbagai kriteria.

    Fitur filter:
        - Menurut event_id
        - Menurut PIC
        - Menurut status
        - Menurut rentang deadline
        - Kombinasi multiple filter

    Args:
        event_id: ID event (opsional).
        pic: Nama PIC (opsional).
        status: Status tugas (opsional).
        mulai_tgl: Tanggal mulai (format YYYY-MM-dd, opsional).
        akhir_tgl: Tanggal akhir (format YYYY-MM-dd, opsional).
        config_path: Path ke file konfigurasi database.

    Returns:
        List of tuples yang sesuai dengan filter yang diterapkan.
    """
    db = _with_db(config_path)
    if db is None:
        return []

    try:
        conditions = []
        params = []

        if event_id is not None:
            conditions.append("event_id = ?")
            params.append(event_id)
        if pic is not None:
            conditions.append("pic = ?")
            params.append(pic)
        if status is not None:
            conditions.append("status = ?")
            params.append(status)
        if mulai_tgl is not None:
            conditions.append("deadline >= ?")
            params.append(mulai_tgl)
        if akhir_tgl is not None:
            conditions.append("deadline <= ?")
            params.append(akhir_tgl)

        query = "SELECT * FROM tasks WHERE " + " AND ".join(conditions) if conditions else "SELECT * FROM tasks"
        results = db.select(query, tuple(params))
        return results
    finally:
        db.tutup_koneksi()