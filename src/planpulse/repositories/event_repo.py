"""Repository untuk tabel events (D2 - Event).

Mengenkapsulasi semua operasi SQL ke tabel events.
Semua query menggunakan parameterized query untuk keamanan.
"""

from __future__ import annotations

from src.planpulse.repositories.koneksi import KoneksiMariaDB


def ambil_semua_events(koneksi: KoneksiMariaDB) -> list[tuple]:
    """Ambil semua data event."""
    query = "SELECT event_id, nama_event, tanggal, status FROM events"
    return koneksi.select(query)


def ambil_satu_event_id(koneksi: KoneksiMariaDB) -> str | None:
    """Ambil satu event_id pertama untuk kebutuhan nama file ekspor."""
    query = "SELECT event_id FROM events LIMIT 1"
    results = koneksi.select(query)
    return str(results[0][0]) if results else None


def ambil_event_theo_id(koneksi: KoneksiMariaDB, event_id: str) -> list[tuple] | None:
    """Ambil data event berdasarkan ID."""
    query = "SELECT event_id, nama_event, tanggal, status FROM events WHERE event_id = ?"
    results = koneksi.select(query, (event_id,))
    return results if results else None


def tambah_event(
    koneksi: KoneksiMariaDB,
    event_id: str,
    nama_event: str,
    tanggal: str,
    status: str = "Persiapan",
) -> int:
    """Tambah event baru ke database."""
    query = "INSERT INTO events (event_id, nama_event, tanggal, status) VALUES (?, ?, ?, ?)"
    params = (event_id, nama_event, tanggal, status)
    return koneksi.insert(query, params)


def ubah_event(
    koneksi: KoneksiMariaDB,
    event_id: str,
    nama_event: str | None = None,
    tanggal: str | None = None,
    status: str | None = None,
) -> int:
    """Update data event."""
    updates: list[str] = []
    params: list[object] = []

    if nama_event is not None:
        updates.append("nama_event = ?")
        params.append(nama_event)
    if tanggal is not None:
        updates.append("tanggal = ?")
        params.append(tanggal)
    if status is not None:
        updates.append("status = ?")
        params.append(status)

    if not updates:
        return 0

    query = f"UPDATE events SET {', '.join(updates)} WHERE event_id = ?"
    params.append(event_id)
    return koneksi.update(query, tuple(params))


def hapus_event(koneksi: KoneksiMariaDB, event_id: str) -> int:
    """Hapus event dari database (gagal jika masih dirujuk oleh tasks)."""
    query = "DELETE FROM events WHERE event_id = ?"
    return koneksi.delete(query, (event_id,))
