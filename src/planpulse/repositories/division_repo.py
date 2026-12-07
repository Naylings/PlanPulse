"""Repository untuk tabel divisions (D3 - Divisi).

Mengenkapsulasi semua operasi SQL ke tabel divisions beserta relasi ke users.
"""

from __future__ import annotations

from src.planpulse.repositories.koneksi import KoneksiMariaDB


def ambil_semua_divisions(koneksi: KoneksiMariaDB) -> list[tuple]:
    """Ambil semua data divisi."""
    # Ambil seluruh baris divisi beserta ID koordinatornya
    query = "SELECT division_id, nama_divisi, coordinator_id FROM divisions"
    return koneksi.select(query)


def ambil_divisi_theo_id(koneksi: KoneksiMariaDB, division_id: str) -> list[tuple] | None:
    """Ambil data divisi berdasarkan ID."""
    query = (
        "SELECT division_id, nama_divisi, coordinator_id "
        "FROM divisions WHERE division_id = ?"
    )
    results = koneksi.select(query, (division_id,))
    return results if results else None


def ambil_coordinator_divisi(koneksi: KoneksiMariaDB, division_id: str) -> int | None:
    """Ambil user_id koordinator yang ditugaskan untuk suatu divisi."""
    query = "SELECT coordinator_id FROM divisions WHERE division_id = ? LIMIT 1"
    results = koneksi.select(query, (division_id,))
    if not results or results[0][0] is None:
        return None
    return int(results[0][0])


def tambah_divisi(
    koneksi: KoneksiMariaDB,
    division_id: str,
    nama_divisi: str,
    coordinator_id: int | None = None,
) -> int:
    """Tambah divisi baru ke database."""
    query = "INSERT INTO divisions (division_id, nama_divisi, coordinator_id) VALUES (?, ?, ?)"
    params = (division_id, nama_divisi, coordinator_id)
    return koneksi.insert(query, params)


def ubah_divisi(
    koneksi: KoneksiMariaDB,
    division_id: str,
    nama_divisi: str | None = None,
    coordinator_id: int | None = None,
) -> int:
    """Update data divisi secara selektif."""
    updates: list[str] = []
    params: list[object] = []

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
    return koneksi.update(query, tuple(params))
