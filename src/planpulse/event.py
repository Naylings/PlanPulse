"""Modul untuk data event dan divisi."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import mariadb

from planpulse.database import KoneksiMariaDB, load_config


@dataclass
class Event:
    """Representasi data event."""

    event_id: str
    event_name: str
    start_date: str  # Format YYYY-MM-DD
    end_date: str  # Format YYYY-MM-DD
    status: str = "Belum Mulai"

    def to_dict(self) -> dict[str, str]:
        """Konversi objek Event menjadi dictionary."""
        return {
            "event_id": self.event_id,
            "event_name": self.event_name,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "status": self.status,
        }


@dataclass
class Division:
    """Representasi data divisi."""

    division_id: str
    event_id: str
    division_name: str
    coordinator: str | None = None

    def to_dict(self) -> dict[str, str | None]:
        """Konversi objek Division menjadi dictionary."""
        return {
            "division_id": self.division_id,
            "event_id": self.event_id,
            "division_name": self.division_name,
            "coordinator": self.coordinator,
        }


def init_db(config_path: str | None = None) -> None:
    """Inisialisasi database dengan schema SQL.

    Args:
        config_path: Path ke file konfigurasi database.
    """
    config = load_config(config_path)
    db = KoneksiMariaDB(config)
    if not db.sambungkan():
        print("Gagal terhubung ke database untuk inisialisasi.")
        return

    try:
        schema_path = Path(__file__).resolve().parent.parent / "database" / "schema.sql"
        if not schema_path.exists():
            print(f"File schema tidak ditemukan: {schema_path}")
            return

        schema_sql = schema_path.read_text(encoding="utf-8")
        statements = [stmt.strip() for stmt in schema_sql.split(";") if stmt.strip()]

        if db.cursor is None or db.conn is None:
            print("Cursor atau koneksi database belum siap.")
            return

        for statement in statements:
            db.cursor.execute(statement)
        db.conn.commit()
        print("Database berhasil diinisialisasi.")
    except (mariadb.Error, OSError) as e:
        print(f"Error inisialisasi database: {e}")
        if db.conn is not None:
            try:
                db.conn.rollback()
            except mariadb.Error:
                pass
    finally:
        db.tutup_koneksi()


def insert_event(event: Event, config_path: str | None = None) -> int:
    """Masukkan event ke database.

    Args:
        event: Object Event yang akan disimpan.
        config_path: Path ke file konfigurasi.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config(config_path)
    db = KoneksiMariaDB(config)
    if not db.sambungkan():
        return 0

    try:
        query = (
            "INSERT INTO events (event_id, event_name, start_date, end_date, status) "
            "VALUES (?, ?, ?, ?, ?)"
        )
        params = (
            event.event_id,
            event.event_name,
            event.start_date,
            event.end_date,
            event.status,
        )
        return db.insert(query, params)
    finally:
        db.tutup_koneksi()


def get_all_events(config_path: str | None = None) -> list[tuple]:
    """Ambil semua event dari database.

    Args:
        config_path: Path ke file konfigurasi.

    Returns:
        List of tuples dari query SELECT.
    """
    config = load_config(config_path)
    db = KoneksiMariaDB(config)
    if not db.sambungkan():
        return []

    try:
        return db.select("SELECT * FROM events")
    finally:
        db.tutup_koneksi()


def update_event_status(
    event_id: str, new_status: str, config_path: str | None = None
) -> int:
    """Update status event.

    Args:
        event_id: ID event yang akan diupdate.
        new_status: Status baru.
        config_path: Path ke file konfigurasi.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config(config_path)
    db = KoneksiMariaDB(config)
    if not db.sambungkan():
        return 0

    try:
        query = "UPDATE events SET status = ? WHERE event_id = ?"
        return db.update(query, (new_status, event_id))
    finally:
        db.tutup_koneksi()
