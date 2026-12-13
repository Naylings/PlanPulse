"""Modul audit trail / riwayat perubahan (FR-03, PP-043).

Setiap perubahan pada data akun, event, divisi, tugas, atau status
dicatat ke tabel change_history dan ditulis juga ke file logs/app.log.
"""

from __future__ import annotations

from pathlib import Path

from planpulse.config import LOG_PATH
from planpulse.repositories.history_repo import (
    ambil_history_theo_task,
    ambil_semua_history,
    tambah_history,
)
from planpulse.repositories.koneksi import KoneksiMariaDB
from planpulse.services.auth import periksa_hak_akses
from planpulse.utils.file_handler import buat_log_aktivitas


def catat_perubahan(
    koneksi: KoneksiMariaDB,
    task_id: str | int | None,
    user_id: int,
    perubahan: str,
) -> int:
    """Catat riwayat perubahan ke database dan file log aktivitas.

    Args:
        koneksi: Instance koneksi MariaDB.
        task_id: ID tugas yang berubah, atau None untuk aksi umum (akun/event/divisi).
        user_id: ID pengguna yang melakukan aksi.
        perubahan: Ringkasan perubahan yang terjadi.

    Returns:
        Jumlah baris yang masuk ke tabel change_history.
    """
    # Simpan catatan ke tabel change_history di database
    rows = tambah_history(koneksi, task_id, user_id, perubahan)

    # Pastikan folder logs/ tersedia sebelum menulis file log teks
    Path(LOG_PATH).parent.mkdir(parents=True, exist_ok=True)
    prefix_task = f"[Task {task_id}] " if task_id is not None else ""
    buat_log_aktivitas(LOG_PATH, f"{prefix_task}{perubahan}", user_id=user_id)

    return rows


def tampilkan_riwayat(
    koneksi: KoneksiMariaDB,
    task_id: str | None = None,
    actor_role: str | None = None,
) -> list[tuple]:
    """Ambil daftar riwayat perubahan (hanya baca untuk PM dan ADMIN).

    Args:
        koneksi: Instance koneksi MariaDB.
        task_id: Jika diisi, ambil riwayat untuk satu tugas saja.
        actor_role: Role pengguna yang meminta riwayat.

    Returns:
        List tuple riwayat perubahan.
    """
    if actor_role is not None:
        periksa_hak_akses(
            koneksi,
            actor_role,
            "audit_trail",
            "[GAGAL] Tidak berwenang melihat riwayat perubahan.",
        )
    if task_id is not None:
        return ambil_history_theo_task(koneksi, task_id)
    return ambil_semua_history(koneksi)
