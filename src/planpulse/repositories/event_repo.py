"""Repository untuk tabel events (D2 - Event).

Mengenkapsulasi semua operasi SQL ke tabel events.
Semua query menggunakan parameterized query dan function procedural dari database.
"""

from __future__ import annotations

from src.planpulse.repositories.database import (
    load_config, sambungkan, tutup_koneksi, select, execute_write, insert, update, delete
)


def ambil_semua_events(config_path: str | None = None) -> list[tuple]:
    """Ambil semua data event.

    Args:
        config_path: Path ke file konfigurasi database.

    Returns:
        List of tuples dari tabel events.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "SELECT event_id, nama_event, tanggal, status FROM events"
        return select(conn, query)
    finally:
        tutup_koneksi(conn)


def ambil_event_theo_id(config_path: str | None = None, event_id: str | None = None) -> list[tuple] | None:
    """Ambil data event berdasarkan ID.

    Args:
        config_path: Path ke file konfigurasi database.
        event_id: ID event.

    Returns:
        List of tuples atau None jika tidak ditemukan.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "SELECT event_id, nama_event, tanggal, status FROM events WHERE event_id = ?"
        results = select(conn, query, (event_id,))
        return results if results else None
    finally:
        tutup_koneksi(conn)


def tambah_event(config_path: str | None = None, event_id: str | None = None, nama_event: str | None = None,
                 tanggal: str | None = None, status: str | None = "Persiapan") -> int:
    """Tambah event baru ke database.

    Args:
        config_path: Path ke file konfigurasi database.
        event_id: ID event unik.
        nama_event: Nama event.
        tanggal: Tanggal event.
        status: Status event (Persiapan, Berjalan, Selesai).

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "INSERT INTO events (event_id, nama_event, tanggal, status) VALUES (?, ?, ?, ?)"
        params = (event_id, nama_event, tanggal, status)
        return execute_write(conn, query, params)
    finally:
        tutup_koneksi(conn)


def ubah_event(config_path: str | None = None, event_id: str | None = None, nama_event: str | None = None,
               status: str | None = None) -> int:
    """Update data event.

    Args:
        config_path: Path ke file konfigurasi database.
        event_id: ID event yang akan diupdate.
        nama_event: Nama event baru (opsional).
        status: Status baru (opsional).

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        updates = []
        params = []

        if nama_event is not None:
            updates.append("nama_event = ?")
            params.append(nama_event)
        if status is not None:
            updates.append("status = ?")
            params.append(status)

        if not updates:
            return 0

        query = f"UPDATE events SET {', '.join(updates)} WHERE event_id = ?"
        params.append(event_id)
        return execute_write(conn, query, params)
    finally:
        tutup_koneksi(conn)


def hapus_event(config_path: str | None = None, event_id: str | None = None) -> int:
    """Hapus event dari database.

    Args:
        config_path: Path ke file konfigurasi database.
        event_id: ID event.

    Returns:
        Jumlah baris yang terhapus.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "DELETE FROM events WHERE event_id = ?"
        return execute_write(conn, query, (event_id,))
    finally:
        tutup_koneksi(conn)