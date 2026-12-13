"""Account and Role module (Processes 1.2 and 1.3) for PlanPulse Version 1 (MF).

Provides functions for adding, updating, and deactivating user accounts,
along with role and access management. All account changes are recorded
in change_history via audit.py.
"""

from __future__ import annotations

from planpulse.config import ROLE_PERMISSIONS
from planpulse.repositories.koneksi import KoneksiMariaDB
from planpulse.repositories.user_repo import (
    ambil_daftar_role_users,
    ambil_status_aktif_user,
    ambil_user_theo_email,
    cek_email_terdaftar,
    hapus_role_permission,
    hitung_user_aktif,
    nonaktifkan_user,
    tambah_role_permission,
    tambah_user,
    ubah_user,
)
from planpulse.services.audit import catat_perubahan
from planpulse.services.auth import ambil_hak_akses, periksa_hak_akses
from planpulse.utils.keamanan import buat_salt, hash_password
from planpulse.utils.validators import (
    validasi_bukan_kosong,
    validasi_email,
    validasi_nilai_dalam_tuple,
    validasi_role,
)

_FITUR_VALID = tuple(ROLE_PERMISSIONS["PM"].keys())


def tampilkan_daftar_role() -> list[str]:
    """Kembalikan daftar role yang valid."""
    return ["PM", "KOORDINATOR", "PIC", "ADMIN", "IT"]


def cek_permission(
    role: str, fitur: str, koneksi: KoneksiMariaDB | None = None
) -> bool:
    """Cek apakah role memiliki hak akses pada fitur tertentu."""
    return bool(ambil_hak_akses(role, koneksi).get(fitur, False))


def _pastikan_hak_kelola_akun(
    actor_role: str | None,
    fitur: str = "kelola_akun",
    koneksi: KoneksiMariaDB | None = None,
) -> None:
    # Jika actor_role dikirim dari CLI, pastikan hanya role berwenang (IT) yang boleh jalan
    if actor_role is not None:
        periksa_hak_akses(
            koneksi,
            actor_role,
            fitur,
            "[GAGAL] Tidak berwenang mengelola akun atau role.",
        )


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
    _pastikan_hak_kelola_akun(actor_role, "kelola_akun", koneksi)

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
    _pastikan_hak_kelola_akun(actor_role, "kelola_akun", koneksi)

    if nama is not None:
        valid, pesan = validasi_bukan_kosong(nama, "nama")
        if not valid:
            raise ValueError(pesan)

    if role is not None:
        _pastikan_hak_kelola_akun(actor_role, "ubah_role", koneksi)
        valid, pesan = validasi_role(role)
        if not valid:
            raise ValueError(pesan)

    if email is not None:
        valid, pesan = validasi_bukan_kosong(email, "email")
        if not valid:
            raise ValueError(pesan)
        valid, pesan = validasi_email(email)
        if not valid:
            raise ValueError(pesan)
        pengguna_lain = ambil_user_theo_email(koneksi, email)
        if isinstance(pengguna_lain, tuple) and int(pengguna_lain[0]) != int(user_id):
            raise ValueError("Email sudah terdaftar oleh pengguna lain.")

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
    _pastikan_hak_kelola_akun(actor_role, "kelola_akun", koneksi)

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
    _pastikan_hak_kelola_akun(actor_role, "ubah_role", koneksi)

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


def atur_hak_akses(
    koneksi: KoneksiMariaDB,
    role: str,
    fitur: str,
    aktif: bool,
    actor_id: int | None = None,
    actor_role: str | None = None,
) -> int:
    """Aktifkan atau cabut hak akses fitur untuk suatu role pada tabel role_permissions."""
    _pastikan_hak_kelola_akun(actor_role, "ubah_role", koneksi)

    valid, pesan = validasi_role(role)
    if not valid or role is None:
        raise ValueError(pesan or "Role wajib diisi.")

    valid, pesan = validasi_nilai_dalam_tuple(fitur, _FITUR_VALID, "fitur")
    if not valid or fitur is None:
        raise ValueError(pesan or "Fitur wajib diisi.")

    if aktif:
        affected = tambah_role_permission(koneksi, role, fitur)
        aksi = "Memberikan"
    else:
        affected = hapus_role_permission(koneksi, role, fitur)
        aksi = "Mencabut"

    if affected > 0 and actor_id is not None:
        catat_perubahan(
            koneksi,
            None,
            actor_id,
            f"{aksi} hak akses '{fitur}' untuk role {role}",
        )
    return affected


def get_role_permissions(
    role: str, koneksi: KoneksiMariaDB | None = None
) -> dict[str, bool]:
    """Kembalikan dictionary permission untuk role tertentu."""
    return ambil_hak_akses(role, koneksi)
