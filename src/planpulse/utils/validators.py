"""Validasi input untuk PlanPulse Versi 1 (MF).

Modul ini berisi fungsi-fungsi validasi yang dipakai oleh services
sebelum data dimasukkan ke database. Semua fungsi mengembalikan
(True/False) atau pesan kesalahan (str), sesuai NFR-O-01 (pesan jelas).
"""

from __future__ import annotations

import re
from datetime import UTC, datetime

_EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validasi_bukan_kosong(
    nilai: str | None, field: str = "field"
) -> tuple[bool, str | None]:
    """Validasi bahwa nilai tidak kosong atau hanya berisi spasi.

    Args:
        nilai: Nilai yang divalidasi.
        field: Nama field untuk pesan kesalahan.

    Returns:
        (True, None) jika valid, (False, pesan_error) jika invalid.
    """
    if nilai is None:
        return False, f"{field} tidak boleh kosong."
    if nilai.strip() == "":
        return False, f"{field} tidak boleh kosong."
    return True, None


def validasi_email(email: str | None) -> tuple[bool, str | None]:
    """Validasi format alamat email.

    Args:
        email: Alamat email yang divalidasi.

    Returns:
        (True, None) jika valid, (False, pesan_error) jika invalid.
    """
    if email is None:
        return True, None  # opsional
    if not _EMAIL_REGEX.match(email.strip()):
        return False, f"Format email tidak valid: '{email}'"
    return True, None


def validasi_tanggal_YYYY_MM_DD(
    tanggal: str | None, field: str = "tanggal"
) -> tuple[bool, str | None]:
    """Validasi format tanggal YYYY-MM-DD.

    Args:
        tanggal: String tanggal.
        field: Nama field untuk pesan kesalahan.

    Returns:
        (True, None) jika valid, (False, pesan_error) jika invalid format.
    """
    if tanggal is None:
        return True, None  # opsional boleh kosong
    try:
        datetime.strptime(tanggal, "%Y-%m-%d").replace(tzinfo=UTC)
        return True, None
    except ValueError:
        return False, f"{field} harus format YYYY-MM-DD, mendapat '{tanggal}'"


def validasi_nilai_dalam_tuple(
    nilai: str | None, tuple_baku: tuple[str, ...], field: str = "field"
) -> tuple[bool, str | None]:
    """Validasi bahwa nilai ada dalam tuple baku yang ditetapkan tim.

    Args:
        nilai: Nilai yang divalidasi.
        tuple_baku: Tuple nilai yang valid.
        field: Nama field untuk pesan kesalahan.

    Returns:
        (True, None) jika valid, (False, pesan_error) jika invalid.
    """
    if nilai is None:
        return True, None  # opsional
    if nilai in tuple_baku:
        return True, None
    return False, f"{field} harus salah satu dari {tuple_baku}, mendapat '{nilai}'"


def validasi_role(
    role: str | None = None,
    role_valid: tuple[str, ...] = ("PM", "KOORDINATOR", "PIC", "ADMIN", "IT"),
) -> tuple[bool, str | None]:
    """Validasi nilai role.

    Args:
        role: Role yang divalidasi.
        role_valid: Tuple role yang valid.

    Returns:
        (True, None) jika valid, (False, pesan_error) jika invalid.
    """
    if role is None:
        return True, None  # opsional
    if role in role_valid:
        return True, None
    return False, f"Role harus salah satu dari {role_valid}, mendapat '{role}'"


def validasi_prioritas(
    prioritas: str | None = None,
    tuple_baku: tuple[str, ...] = ("Rendah", "Sedang", "Tinggi"),
) -> tuple[bool, str | None]:
    """Validasi nilai prioritas.

    Args:
        prioritas: Prioritas yang divalidasi.
        tuple_baku: Tuple prioritas yang valid.

    Returns:
        (True, None) jika valid, (False, pesan_error) jika invalid.
    """
    if prioritas is None:
        return True, None  # opsional
    if prioritas in tuple_baku:
        return True, None
    return (
        False,
        f"Prioritas harus salah satu dari {tuple_baku}, mendapat '{prioritas}'",
    )


def validasi_urgensi(
    urgensi: str | None = None,
    tuple_baku: tuple[str, ...] = ("Rendah", "Sedang", "Tinggi"),
) -> tuple[bool, str | None]:
    """Validasi nilai urgensi kendala.

    Args:
        urgensi: Urgensi yang divalidasi.
        tuple_baku: Tuple urgensi yang valid.

    Returns:
        (True, None) jika valid, (False, pesan_error) jika invalid.
    """
    if urgensi is None:
        return True, None  # opsional
    if urgensi in tuple_baku:
        return True, None
    return False, f"Urgensi harus salah satu dari {tuple_baku}, mendapat '{urgensi}'"


def validasi_status_tugas(
    status: str | None = None,
    tuple_baku: tuple[str, ...] = (
        "Belum Dimulai",
        "Sedang Dikerjakan",
        "Selesai",
        "Tertunda",
    ),
) -> tuple[bool, str | None]:
    """Validasi nilai status tugas.

    Args:
        status: Status tugas yang divalidasi.
        tuple_baku: Tuple status yang valid.

    Returns:
        (True, None) jika valid, (False, pesan_error) jika invalid.
    """
    if status is None:
        return True, None  # opsional
    if status in tuple_baku:
        return True, None
    return (
        False,
        f"Status tugas harus salah satu dari {tuple_baku}, mendapat '{status}'",
    )


def validasi_jenis_laporan(
    jenis: str | None = None,
    tuple_baku: tuple[str, ...] = ("Progres", "Kendala", "Tugas Selesai"),
) -> tuple[bool, str | None]:
    """Validasi jenis laporan.

    Args:
        jenis: Jenis laporan yang divalidasi.
        tuple_baku: Tuple jenis laporan yang valid.

    Returns:
        (True, None) jika valid, (False, pesan_error) jika invalid.
    """
    if jenis is None:
        return True, None  # opsional
    if jenis in tuple_baku:
        return True, None
    return (
        False,
        f"Jenis laporan harus salah satu dari {tuple_baku}, mendapat '{jenis}'",
    )
