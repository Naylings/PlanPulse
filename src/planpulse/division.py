"""Modul untuk data divisi."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from planpulse.database import KoneksiMariaDB, load_config


@dataclass
class Division:
    """Representasi data divisi."""
    division_id: str
    event_id: str
    division_name: str
    coordinator: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "division_id": self.division_id,
            "event_id": self.event_id,
            "division_name": self.division_name,
            "coordinator": self.coordinator,
        }


def insert_division(div: Division, config_path: str | None = None) -> int:
    """Masukkan divisi ke database.

    Args:
        div: Object Division yang akan disimpan.
        config_path: Path ke file konfigurasi.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config(config_path) or {}
    db = KoneksiMariaDB(config)
    if db.sambungkan():
        query = (
            "INSERT INTO divisions (division_id, event_id, division_name, coordinator) "
            "VALUES (?, ?, ?, ?)"
        )
        params = (div.division_id, div.event_id, div.division_name,
                  div.coordinator)
        affected = db.insert(query, params)
        db.tutup_koneksi()
        return affected
    return 0


def get_divisions_by_event(event_id: str, config_path: str | None = None) -> List[tuple]:
    """Ambil divisi berdasarkan event_id.

    Args:
        event_id: ID event untuk filter.
        config_path: Path ke file konfigurasi.

    Returns:
        List of tuples dari query SELECT.
    """
    config = load_config(config_path) or {}
    db = KoneksiMariaDB(config)
    if db.sambungkan():
        query = "SELECT * FROM divisions WHERE event_id = ?"
        results = db.select(query, (event_id,))
        db.tutup_koneksi()
        return results
    return []