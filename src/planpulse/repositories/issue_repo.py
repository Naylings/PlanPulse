"""Repository untuk tabel issues (D5 - Kendala).

Mengenkapsulasi semua operasi SQL ke tabel issues beserta relasi ke tasks dan users.
"""

from __future__ import annotations

from planpulse.repositories.koneksi import KoneksiMariaDB


def ambil_semua_issues(
    koneksi: KoneksiMariaDB, division_id: str | None = None
) -> list[tuple]:
    """Ambil semua data kendala beserta nama tugas dan pelapor."""
    query = """
        SELECT i.issue_id, i.task_id, i.pelapor_id, i.deskripsi, i.urgensi,
               i.status_eskalasi, i.tindak_lanjut, i.dibuat,
               t.nama AS task_nama,
               u.nama AS pelapor_nama
        FROM issues i
        LEFT JOIN tasks t ON i.task_id = t.task_id
        LEFT JOIN users u ON i.pelapor_id = u.user_id
    """
    params: list[object] = []
    if division_id is not None:
        query += " WHERE t.division_id = ?"
        params.append(division_id)
    query += " ORDER BY i.dibuat DESC, i.issue_id DESC"
    return koneksi.select(query, tuple(params) if params else None)


def ambil_issue_theo_id(koneksi: KoneksiMariaDB, issue_id: str) -> tuple | None:
    """Ambil satu data kendala berdasarkan issue_id."""
    query = (
        "SELECT issue_id, task_id, pelapor_id, deskripsi, urgensi, "
        "status_eskalasi, tindak_lanjut, dibuat "
        "FROM issues WHERE issue_id = ? LIMIT 1"
    )
    results = koneksi.select(query, (issue_id,))
    return results[0] if results else None


def ambil_issues_theo_task(koneksi: KoneksiMariaDB, task_id: str) -> list[tuple]:
    """Ambil kendala berdasarkan task_id."""
    query = (
        "SELECT issue_id, task_id, pelapor_id, deskripsi, urgensi, "
        "status_eskalasi, tindak_lanjut, dibuat "
        "FROM issues WHERE task_id = ?"
    )
    return koneksi.select(query, (task_id,))


def tambah_issue(
    koneksi: KoneksiMariaDB,
    issue_id: str,
    task_id: str,
    pelapor_id: int,
    deskripsi: str,
    urgensi: str,
    status_eskalasi: str = "Dilaporkan",
    tindak_lanjut: str | None = None,
) -> int:
    """Tambah issue baru ke database."""
    query = (
        "INSERT INTO issues (issue_id, task_id, pelapor_id, deskripsi, urgensi, "
        "status_eskalasi, tindak_lanjut, dibuat) VALUES (?, ?, ?, ?, ?, ?, ?, NOW())"
    )
    params = (
        issue_id,
        task_id,
        pelapor_id,
        deskripsi,
        urgensi,
        status_eskalasi,
        tindak_lanjut,
    )
    return koneksi.insert(query, params)


def ubah_issue(
    koneksi: KoneksiMariaDB,
    issue_id: str,
    status_eskalasi: str | None = None,
    tindak_lanjut: str | None = None,
) -> int:
    """Update status eskalasi atau tindak lanjut issue."""
    updates: list[str] = []
    params: list[object] = []

    if status_eskalasi is not None:
        updates.append("status_eskalasi = ?")
        params.append(status_eskalasi)
    if tindak_lanjut is not None:
        updates.append("tindak_lanjut = ?")
        params.append(tindak_lanjut)

    if not updates:
        return 0

    query = f"UPDATE issues SET {', '.join(updates)} WHERE issue_id = ?"
    params.append(issue_id)
    return koneksi.update(query, tuple(params))
