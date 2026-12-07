"""Account and Role module (Processes 1.2 and 1.3) for PlanPulse Version 1 (MF).

Provides functions for adding, updating, and deactivating user accounts,
along with role and access management. All account changes are recorded
in change_history via audit.py.
"""

from __future__ import annotations

from src.planpulse.config import ROLE_PERMISSIONS
from src.planpulse.repositories.koneksi import KoneksiMariaDB
from src.planpulse.repositories.user_repo import (
    ambil_daftar_role_users,
    ambil_status_aktif_user,
    cek_email_terdaftar,
    hitung_user_aktif,
    nonaktifkan_user,
    tambah_user,
    ubah_user,
)
from src.planpulse.services.audit import catat_perubahan
from src.planpulse.utils.keamanan import buat_salt, hash_password
from src.planpulse.utils.validators import (
    validasi_bukan_kosong,
    validasi_email,
    validasi_role,
)


def tampilkan_daftar_role() -> list[str]:
    """Kembalikan daftar role yang valid."""
    return ["PM", "KOORDINATOR", "PIC", "ADMIN", "IT"]


def cek_permission(role: str, fitur: str) -> bool:
    """Cek apakah role memiliki hak akses pada fitur tertentu."""
    return bool(ROLE_PERMISSIONS.get(role, {}).get(fitur, False))


def _pastikan_hak_kelola_akun(actor_role: str | None, fitur: str = "kelola_akun") -> None:
    # Jika actor_role dikirim dari CLI, pastikan hanya role berwenang (IT) yang boleh jalan
    if actor_role is not None and not cek_permission(actor_role, fitur):
        raise PermissionError("[GAGAL] Tidak berwenang mengelola akun atau role.")


def tambah_akun(
    koneksi: KoneksiMariaDB,
    nama: str,
    email: str,
    password: str,
    role: str,
    division_id: str | int | None = None,
    actor_id: int | None = None,
    actor_role: str | None = None,
) -> int:
    """Tambah akun pengguna baru ke database (hanya Tim IT)."""
    _pastikan_hak_kelola_akun(actor_role, "kelola_akun")

    # Validasi seluruh input wajib sebelum menyentuh database
    valid, pesan = validasi_bukan_kosong(nama, "nama")
    if not valid:
        raise ValueError(pesan)

    valid, pesan = validasi_bukan_kosong(email, "email")
    if not valid:
        raise ValueError(pesan)

    valid, pesan = validasi_bukan_kosong(password, "password")
    if not valid:
        raise ValueError(pesan)

    valid, pesan = validasi_role(role)
    if not valid:
        raise ValueError(pesan)

    valid, pesan = validasi_email(email)
    if not valid:
        raise ValueError(pesan)

    if cek_email_terdaftar(koneksi, email):
        raise ValueError("Email sudah terdaftar.")

    # Buat salt acak lalu hash password dengan PBKDF2
    salt = buat_salt()
    password_hash = hash_password(password, salt)
    affected = tambah_user(koneksi, nama, email, password_hash, salt, role, division_id)

    if affected > 0 and actor_id is not None:
        catat_perubahan(
            koneksi, None, actor_id, f"Menambah akun pengguna: {email} ({role})"
        )
    return affected


def ubah_akun(
    koneksi: KoneksiMariaDB,
    user_id: int,
    nama: str | None = None,
    email: str | None = None,
    password: str | None = None,
    role: str | None = None,
    division_id: str | int | None = None,
    aktif: bool | None = None,
    actor_id: int | None = None,
    actor_role: str | None = None,
) -> int:
    """Update data akun pengguna (hanya Tim IT)."""
    _pastikan_hak_kelola_akun(actor_role, "kelola_akun")

    if role is not None:
        _pastikan_hak_kelola_akun(actor_role, "ubah_role")
        valid, pesan = validasi_role(role)
        if not valid:
            raise ValueError(pesan)

    if email is not None:
        valid, pesan = validasi_email(email)
        if not valid:
            raise ValueError(pesan)

    salt: str | None = None
    password_hash: str | None = None
    if password is not None:
        valid, pesan = validasi_bukan_kosong(password, "password")
        if not valid:
            raise ValueError(pesan)
        salt = buat_salt()
        password_hash = hash_password(password, salt)

    affected = ubah_user(
        koneksi,
        user_id,
        nama=nama,
        email=email,
        role=role,
        division_id=division_id,
        aktif=aktif,
        password_hash=password_hash,
        salt=salt,
    )
    if affected > 0 and actor_id is not None:
        catat_perubahan(koneksi, None, actor_id, f"Mengubah data akun user_id={user_id}")
    return affected


def nonaktifkan_akun(
    koneksi: KoneksiMariaDB,
    user_id: int,
    actor_id: int | None = None,
    actor_role: str | None = None,
) -> int:
    """Nonaktifkan akun pengguna (set aktif = 0) tanpa menghapus data."""
    _pastikan_hak_kelola_akun(actor_role, "kelola_akun")

    user = ambil_status_aktif_user(koneksi, user_id)
    if not user:
        return 0

    user_aktif = bool(user[1])
    active_count = hitung_user_aktif(koneksi)

    # Cegah sistem terkunci jika ini akun aktif terakhir
    if active_count <= 1 and user_aktif:
        raise ValueError("Tidak dapat menonaktifkan akun terakhir yang aktif.")

    affected = nonaktifkan_user(koneksi, user_id)
    if affected > 0 and actor_id is not None:
        catat_perubahan(
            koneksi, None, actor_id, f"Menonaktifkan akun user_id={user_id}"
        )
    return affected


def daftar_role_pengguna(koneksi: KoneksiMariaDB) -> list[tuple]:
    """Ambil daftar semua pengguna beserta role dan status aktifnya."""
    return ambil_daftar_role_users(koneksi)


def ubah_role_dan_permission(
    koneksi: KoneksiMariaDB,
    user_id: int,
    role_baru: str,
    actor_id: int | None = None,
    actor_role: str | None = None,
) -> int:
    """Ubah role pengguna (hanya Tim IT)."""
    _pastikan_hak_kelola_akun(actor_role, "ubah_role")

    valid, pesan = validasi_role(role_baru)
    if not valid:
        raise ValueError(pesan)

    affected = ubah_user(koneksi, user_id, role=role_baru)
    if affected > 0 and actor_id is not None:
        catat_perubahan(
            koneksi,
            None,
            actor_id,
            f"Mengubah role user_id={user_id} menjadi {role_baru}",
        )
    return affected


def get_role_permissions(role: str) -> dict[str, bool]:
    """Kembalikan dictionary permission untuk role tertentu."""
    return dict(ROLE_PERMISSIONS.get(role, {}))
