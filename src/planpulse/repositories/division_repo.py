"""Repository untuk tabel divisions (D3 - Divisi).

Mengenkapsulasi semua operasi SQL ke tabel divisions beserta relasi ke users.
Semua query menggunakan parameterized query dan function procedural dari database.
"""

from __future__ import annotations

from src.planpulse.repositories.database import (
    load_config, sambungkan, tutup_koneksi, select, execute_write, insert, update
)


def ambil_semua_divisions(config_path: str | None = None) -> list[tuple]:
    """Ambil semua data divisis.

    Args:
        config_path: Path ke file konfigurasi database.

    Returns:
        List of tuples dari tabel divisions.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "SELECT division_id, nama_divisi, coordinator_id FROM divisions"
        return select(conn, query)
    finally:
        tutup_koneksi(conn)


def ambil_divisi_theo_id(config_path: str | None = None, division_id: str | None = None) -> list[tuple] | None:
    """Ambil data divisi berdasarkan ID.

    Args:
        config_path: Path ke file konfigurasi database.
        division_id: ID divisi.

    Returns:
        List of tuples atau None jika tidak ditemukan.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "SELECT division_id, nama_divisi, coordinator_id FROM divisions WHERE division_id = ?"
        results = select(conn, query, (division_id,))
        return results if results else None
    finally:
        tutup_koneksi(conn)


def tambah_divisi(config_path: str | None = None, division_id: str | None = None, nama_divisi: str | None = None,
                  coordinator_id: int | None = None) -> int:
    """Tambah divisi baru ke database.

    Args:
        config_path: Path ke file konfigurasi database.
        division_id: ID divisi unik.
        nama_divisi: Nama divisi.
        coordinator_id: ID pengguna sebagai koordinator (opsional).

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "INSERT INTO divisions (division_id, nama_divisi, coordinator_id) VALUES (?, ?, ?)"
        params = (division_id, nama_divisi, coordinator_id)
        return execute_write(conn, query, params)
    finally:
        tutup_koneksi(conn)


def ubah_divisi(config_path: str | None = None, division_id: str | None = None, nama_divisi: str | None = None,
                coordinator_id: int | None = None) -> int:
    """Update data divisi.

    Args:
        config_path: Path ke file konfigurasi database.
        division_id: ID divisi yang akan diupdate.
        nama_divisi: Nama divisi baru (opsional).
        coordinator_id: Koordinator ID baru (opsional).

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        updates = []
        params = []

        if nama_divisi is not None:
            updates.append("nama_divisi = ?")
            params.append(nama_divisi)
        if coordinator_id is not None:
            updates.append("coordinator_id = ?")
            params.append(coordinator_id)

        if not updates:
            return 0

        query = f"UPDATE divisions SET {', '.join(updates)} WHERE division_id = ?"
        params.append(division_id)
        return execute_write(conn, query, params)
    finally:
        tutup_koneksi(conn)