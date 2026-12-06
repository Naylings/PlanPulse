"""Modul untuk data kendala/issue."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from planpulse.database import KoneksiMariaDB, load_config


@dataclass
class Issue:
    """Representasi data kendala."""
    issue_id: str
    task_id: str
    reported_by: str
    description: str
    urgency: str = "Rendah"
    issue_status: str = "Belum Diproses"

    def to_dict(self) -> dict:
        return {
            "issue_id": self.issue_id,
            "task_id": self.task_id,
            "reported_by": self.reported_by,
            "description": self.description,
            "urgency": self.urgency,
            "issue_status": self.issue_status,
        }


def insert_issue(issue: Issue, config_path: str | None = None) -> int:
    """Masukkan issue ke database.

    Args:
        issue: Object Issue yang akan disimpan.
        config_path: Path ke file konfigurasi.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config(config_path) or {}
    db = KoneksiMariaDB(config)
    if db.sambungkan():
        query = (
            "INSERT INTO issues (issue_id, task_id, reported_by, description, "
            "urgency, issue_status) "
            "VALUES (?, ?, ?, ?, ?, ?)"
        )
        params = (issue.issue_id, issue.task_id, issue.reported_by,
                  issue.description, issue.urgency, issue.issue_status)
        affected = db.insert(query, params)
        db.tutup_koneksi()
        return affected
    return 0


def get_issues_by_task(task_id: str, config_path: str | None = None) -> List[tuple]:
    """Ambil semua issue untuk tugas tertentu.

    Args:
        task_id: ID tugas untuk filter.
        config_path: Path ke file konfigurasi.

    Returns:
        List of tuples dari query SELECT.
    """
    config = load_config(config_path) or {}
    db = KoneksiMariaDB(config)
    if db.sambungkan():
        query = "SELECT * FROM issues WHERE task_id = ?"
        results = db.select(query, (task_id,))
        db.tutup_koneksi()
        return results
    return []