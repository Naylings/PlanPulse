"""Event and Division module (Process 2.1) for PlanPulse Version 1 (MF).

Provides functions for adding, updating, displaying events and divisions,
along with coordinator validation and change history recording (FR-03, FR-04).
"""

from __future__ import annotations

from planpulse.config import STATUS_EVENT
from planpulse.repositories.division_repo import (
    ambil_divisi_theo_id,
    ambil_semua_divisions,
)
from planpulse.repositories.division_repo import (
    tambah_divisi as repo_tambah_divisi,
)
from planpulse.repositories.division_repo import (
    ubah_divisi as repo_ubah_divisi,
)
from planpulse.repositories.event_repo import (
    ambil_event_theo_id,
    ambil_semua_events,
)
from planpulse.repositories.event_repo import (
    hapus_event as repo_hapus_event,
)
from planpulse.repositories.event_repo import (
    tambah_event as repo_tambah_event,
)
from planpulse.repositories.event_repo import (
    ubah_event as repo_ubah_event,
)
from planpulse.repositories.koneksi import KoneksiMariaDB
from planpulse.repositories.task_repo import ambil_tasks_theo_event
from planpulse.repositories.user_repo import ambil_status_aktif_user
from planpulse.services.audit import catat_perubahan
from planpulse.services.auth import ambil_hak_akses
from planpulse.utils.validators import (
    validasi_bukan_kosong,
    validasi_nilai_dalam_tuple,
    validasi_tanggal_YYYY_MM_DD,
)


def _validasi_koordinator(koneksi: KoneksiMariaDB, coordinator_id: int | None) -> None:
    # Koordinator divisi harus akun aktif yang memiliki role KOORDINATOR
    if coordinator_id is None:
        return
    user = ambil_status_aktif_user(koneksi, coordinator_id)
    if not user:
        raise ValueError(f"User ID {coordinator_id} tidak ditemukan.")
    role_user, aktif = user
    if not bool(aktif):
        raise ValueError("Koordinator harus merupakan pengguna yang aktif.")
    if role_user != "KOORDINATOR":
        raise ValueError("Pengguna yang dipilih harus memiliki role KOORDINATOR.")


def ambil_semua_event(koneksi: KoneksiMariaDB) -> list[tuple]:
    """Ambil semua data event."""
    return ambil_semua_events(koneksi)


def ambil_event(koneksi: KoneksiMariaDB, event_id: str) -> list[tuple] | None:
    """Ambil detail satu event berdasarkan ID."""
    return ambil_event_theo_id(koneksi, event_id)


def tampilkan_event_terkait(koneksi: KoneksiMariaDB, event_id: str) -> list[tuple]:
    """Ambil semua tugas yang berada di bawah suatu event."""
    return ambil_tasks_theo_event(koneksi, event_id)


def tambah_event(
    koneksi: KoneksiMariaDB,
    event_id: str,
    nama_event: str,
    tanggal: str,
    status: str = "Persiapan",
    actor_id: int | None = None,
    actor_role: str | None = None,
) -> int:
    """Tambah event baru ke database dan catat ke audit trail."""
    if actor_role is not None and not cek_permission_event(koneksi, actor_role):
        raise PermissionError("[GAGAL] Tidak berwenang mengelola event.")
        
    valid, pesan = validasi_bukan_kosong(event_id, "event_id")
    if not valid:
        raise ValueError(pesan)
    valid, pesan = validasi_bukan_kosong(nama_event, "nama_event")
    if not valid:
        raise ValueError(pesan)
    valid, pesan = validasi_tanggal_YYYY_MM_DD(tanggal, "tanggal")
    if not valid:
        raise ValueError(pesan)
    valid, pesan = validasi_nilai_dalam_tuple(status, STATUS_EVENT, "status event")
    if not valid:
        raise ValueError(pesan)

    rows = repo_tambah_event(koneksi, event_id, nama_event, tanggal, status)
    if rows > 0 and actor_id is not None:
        catat_perubahan(koneksi, None, actor_id, f"Menambah event {event_id}: {nama_event}")
    return rows


def ubah_event(
    koneksi: KoneksiMariaDB,
    event_id: str,
    nama_event: str | None = None,
    tanggal: str | None = None,
    status: str | None = None,
    actor_id: int | None = None,
    actor_role: str | None = None,
) -> int:
    """Update data event yang sudah ada dan catat ke audit trail."""
    if actor_role is not None and not cek_permission_event(koneksi, actor_role):
        raise PermissionError("[GAGAL] Tidak berwenang mengubah event.")
    if nama_event is not None:
        valid, pesan = validasi_bukan_kosong(nama_event, "nama_event")
        if not valid:
            raise ValueError(pesan)
    if tanggal is not None:
        valid, pesan = validasi_tanggal_YYYY_MM_DD(tanggal, "tanggal")
        if not valid:
            raise ValueError(pesan)
    if status is not None:
        valid, pesan = validasi_nilai_dalam_tuple(status, STATUS_EVENT, "status event")
        if not valid:
            raise ValueError(pesan)

    rows = repo_ubah_event(
        koneksi,
        event_id,
        nama_event=nama_event,
        tanggal=tanggal,
        status=status,
    )
    if rows > 0 and actor_id is not None:
        catat_perubahan(koneksi, None, actor_id, f"Mengubah event {event_id}")
    return rows


def hapus_event(
    koneksi: KoneksiMariaDB,
    event_id: str,
    actor_id: int | None = None,
    actor_role: str | None = None,
) -> int:
    """Hapus event jika tidak lagi memiliki tugas."""
    if actor_role is not None and not cek_permission_event(koneksi, actor_role):
        raise PermissionError("[GAGAL] Tidak berwenang menghapus event.")
    rows = repo_hapus_event(koneksi, event_id)
    if rows > 0 and actor_id is not None:
        catat_perubahan(koneksi, None, actor_id, f"Menghapus event {event_id}")
    return rows


def ambil_semua_divisi(koneksi: KoneksiMariaDB) -> list[tuple]:
    """Ambil semua data divisi."""
    return ambil_semua_divisions(koneksi)


def ambil_divisi(koneksi: KoneksiMariaDB, division_id: str) -> list[tuple] | None:
    """Ambil detail satu divisi berdasarkan ID."""
    return ambil_divisi_theo_id(koneksi, division_id)


def tambah_divisi(
    koneksi: KoneksiMariaDB,
    division_id: str,
    nama_divisi: str,
    coordinator_id: int | None = None,
    actor_id: int | None = None,
    actor_role: str | None = None,
) -> int:
    """Tambah divisi baru dan validasi koordinator bila diisi."""
    if actor_role is not None and not cek_permission_event(koneksi, actor_role):
        raise PermissionError("[GAGAL] Tidak berwenang mengelola divisi.")

    valid, pesan = validasi_bukan_kosong(division_id, "division_id")
    if not valid:
        raise ValueError(pesan)
    valid, pesan = validasi_bukan_kosong(nama_divisi, "nama_divisi")
    if not valid:
        raise ValueError(pesan)
    _validasi_koordinator(koneksi, coordinator_id)

    rows = repo_tambah_divisi(koneksi, division_id, nama_divisi, coordinator_id)
    if rows > 0 and actor_id is not None:
        catat_perubahan(
            koneksi, None, actor_id, f"Menambah divisi {division_id}: {nama_divisi}"
        )
    return rows


def ubah_divisi(
    koneksi: KoneksiMariaDB,
    division_id: str,
    nama_divisi: str | None = None,
    coordinator_id: int | None = None,
    actor_id: int | None = None,
    actor_role: str | None = None,
) -> int:
    """Update nama divisi atau menetapkan koordinator divisi."""
    if actor_role is not None and not cek_permission_event(koneksi, actor_role):
        raise PermissionError("[GAGAL] Tidak berwenang mengubah divisi.")

    if nama_divisi is not None:
        valid, pesan = validasi_bukan_kosong(nama_divisi, "nama_divisi")
        if not valid:
            raise ValueError(pesan)

    _validasi_koordinator(koneksi, coordinator_id)
    rows = repo_ubah_divisi(koneksi, division_id, nama_divisi, coordinator_id)
    if rows > 0 and actor_id is not None:
        catat_perubahan(koneksi, None, actor_id, f"Mengubah divisi {division_id}")
    return rows


def cek_permission_event(koneksi: KoneksiMariaDB, role: str) -> bool:
    """Cek apakah role boleh mengelola event dan divisi."""
    return bool(ambil_hak_akses(role, koneksi).get("kelola_event", False))

def _linear_search_nama_event(rows, keyword):
    target = keyword.strip().lower()
    hasil = []
    for r in rows:
        if target in str(r[1]).lower():
            hasil.append(r)
    return hasil


def filter_event(koneksi, keyword=None):
    keyword = keyword.strip() if keyword and keyword.strip() else None
    rows = ambil_semua_event(koneksi)

    if not keyword:
        return rows

    return _linear_search_nama_event(rows, keyword)