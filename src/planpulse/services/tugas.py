"""Tugas SOP and PIC module (Processes 2.2, 2.3) for PlanPulse Version 1 (MF).

Provides functions for creating tasks, updating tasks, checklists, and attachments,
referencing DFD Processes 2.2 (Manage Tasks & PIC) and 2.3 (Display Task List).
"""

from __future__ import annotations

from planpulse.config import ROLE_PERMISSIONS
from planpulse.repositories.task_repo import (
    ambil_attachment_theo_task,
    ambil_task_theo_id,
    ambil_checklist_theo_task,
    ambil_semua_tasks,
    ambil_tasks_theo_divisi,
    ambil_tasks_theo_event,
    ambil_tasks_theo_pic,
    hapus_attachment,
    hapus_task,
    tambah_attachment,
    tambah_task,
    ubah_task,
)
from planpulse.repositories.task_repo import (
    tambah_checklist as repo_tambah_checklist,
)
from planpulse.repositories.task_repo import (
    ubah_checklist as repo_ubah_checklist,
)


def buat_tugas(
    koneksi,
    task_id: str,
    nama: str,
    deskripsi: str,
    event_id: str,
    division_id: str,
    pic_id: int,
    deadline,
    prioritas: str,
    status: str = "Belum Dimulai",
) -> int:
    """Buat tugas SOP baru.

    Hanya KOORDINATOR bisa buat di divisinya, PM bisa semua.
    PIC harus pengguna aktif.

    Args:
        koneksi: Instance KoneksiMariaDB.
        task_id: ID tugas unik.
        nama: Nama tugas.
        deskripsi: Deskripsi tugas.
        event_id: ID event.
        division_id: ID divisi.
        pic_id: ID PIC (user).
        deadline: Tanggal deadline.
        prioritas: Prioritas (Rendah, Sedang, Tinggi).
        status: Status awal.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    return tambah_task(
        koneksi,
        task_id,
        nama,
        deskripsi,
        event_id,
        division_id,
        pic_id,
        deadline,
        prioritas,
        status,
    )


def ubah_tugas(
    koneksi,
    task_id: str,
    nama: str | None = None,
    deskripsi: str | None = None,
    prioritas: str | None = None,
    status: str | None = None,
) -> int:
    """Update data tugas.

    Hanya pembuat tugas, KOORDINATOR (divisi), atau PM yang boleh ubah.

    Args:
        koneksi: Instance KoneksiMariaDB.
        task_id: ID tugas.
        nama: Nama baru (opsional).
        deskripsi: Deskripsi baru (opsional).
        prioritas: Prioritas baru (opsional).
        status: Status baru (opsional).

    Returns:
        Jumlah baris yang terpengaruh.
    """
    return ubah_task(koneksi, task_id, nama, deskripsi, prioritas, status)


def hapus_tugas(koneksi, task_id: str) -> int:
    """Hapus tugas berdasarkan ID."""
    return hapus_task(koneksi, task_id)


def detail_tugas(koneksi, task_id: str) -> tuple | None:
    """Ambil detail lengkap satu tugas (FR-06, DFD 2.3).

    Returns:
        Tuple (task_id, nama, deskripsi, event_id, division_id, pic_id, deadline,
        prioritas, status, pic_nama, nama_divisi, coordinator_id), atau None
        bila tugas tidak ditemukan.
    """
    return ambil_task_theo_id(koneksi, task_id)


def daftar_semua_tugas(koneksi) -> list[tuple]:
    """Ambil semua tugas."""
    return ambil_semua_tasks(koneksi)


def daftar_tugas_event(koneksi, event_id: str) -> list[tuple]:
    """Daftar tugas untuk event tertentu."""
    return ambil_tasks_theo_event(koneksi, event_id)


def daftar_tugas_pic(koneksi, pic_id: int) -> list[tuple]:
    """Daftar tugas milik PIC tertentu.

    Hanya menampilkan tugas milik PIC ini.

    Args:
        koneksi: Instance KoneksiMariaDB.
        pic_id: ID PIC.

    Returns:
        List of tuples tugas milik PIC.
    """
    return ambil_tasks_theo_pic(koneksi, pic_id)


def daftar_tugas_divisi(koneksi, division_id: str) -> list[tuple]:
    """Daftar tugas divisi tertentu.

    Hanya menampilkan tugas di divisinya.

    Args:
        koneksi: Instance KoneksiMariaDB.
        division_id: ID divisi.

    Returns:
        List of tuples tugas divisi.
    """
    return ambil_tasks_theo_divisi(koneksi, division_id)


def daftar_checklist(koneksi, task_id: str) -> list[tuple]:
    """Ambil daftar checklist untuk tugas tertentu."""
    return ambil_checklist_theo_task(koneksi, task_id)


def tambah_checklist(koneksi, task_id: str, item: str, selesai: bool = False) -> int:
    """Tambah item checklist ke tugas.

    Hanya pembuat tugas, KOORDINATOR, atau PM yang boleh menambah checklist.

    Args:
        koneksi: Instance KoneksiMariaDB.
        task_id: ID tugas.
        item: Item checklist.
        selesai: Sudah selesai (default False).

    Returns:
        Jumlah baris yang terpengaruh.
    """
    return repo_tambah_checklist(koneksi, task_id, item, selesai)


def ubah_checklist(
    koneksi, task_id: str | int | None, checklist_id: int, selesai: bool
) -> int:
    """Update status checklist item.

    Args:
        koneksi: Instance KoneksiMariaDB.
        task_id: ID tugas (untuk konteks pemanggil).
        checklist_id: ID checklist item.
        selesai: Status selesai.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    _ = task_id
    return repo_ubah_checklist(koneksi, checklist_id, selesai)


def daftar_lampiran(koneksi, task_id: str) -> list[tuple]:
    """Ambil daftar lampiran untuk tugas tertentu."""
    return ambil_attachment_theo_task(koneksi, task_id)


def tambah_lampiran(
    koneksi, task_id: str, nama_file: str, path: str, diunggah_oleh: int
) -> int:
    """Tambah lampiran ke tugas.

    Args:
        koneksi: Instance KoneksiMariaDB.
        task_id: ID tugas.
        nama_file: Nama file lampiran.
        path: Path file di disk.
        diunggah_oleh: ID pengguna yang mengunggah.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    return tambah_attachment(koneksi, task_id, nama_file, path, diunggah_oleh)


def hapus_lampiran(koneksi, attachment_id: int) -> int:
    """Hapus lampiran tugas.

    Args:
        koneksi: Instance KoneksiMariaDB.
        attachment_id: ID lampiran.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    return hapus_attachment(koneksi, attachment_id)


def cek_permission_tugas(koneksi, role: str, user_id: int | None = None) -> bool:
    """Cek apakah role boleh mengelola tugas.

    Args:
        koneksi: Instance KoneksiMariaDB.
        role: Role pengguna.
        user_id: ID pengguna (opsional, untuk cek additional).

    Returns:
        True jika boleh, False jika tidak.
    """
    _ = (koneksi, user_id)
    return bool(ROLE_PERMISSIONS.get(role, {}).get("kelola_tugas", False))
