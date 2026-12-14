"""Modul otentikasi (Proses 1.1) untuk PlanPulse Versi 1 (MF).

Menyediakan fungsi login, verifikasi password, dan pembentukan hak akses
berdasarkan role pengguna. Semua validasi dilakukan di layer services,
bukan di CLI langsung.

Referensi DFD: Proses 1.1 (Autentikasi Pengguna)
"""

from __future__ import annotations

from planpulse.config import ROLE_PERMISSIONS
from planpulse.repositories.koneksi import KoneksiMariaDB
from planpulse.repositories.user_repo import (
    ambil_permissions_role,
    ambil_user_theo_email,
    cek_email_terdaftar,
    hitung_total_role_permissions,
    tambah_user,
)
from planpulse.utils.keamanan import buat_salt, hash_password, verifikasi_password
from planpulse.utils.validators import (
    validasi_bukan_kosong,
    validasi_email,
    validasi_role,
)


def ambil_hak_akses(
    role: str, koneksi: KoneksiMariaDB | None = None
) -> dict[str, bool]:
    """Ambil salinan dictionary hak akses untuk role tertentu.

    Jika koneksi tersedia dan tabel role_permissions terisi, hak akses diambil
    dari database agar perubahan oleh Tim IT langsung berlaku saat login berikutnya.
    """
    template = ROLE_PERMISSIONS.get(role)
    if template is None:
        return {}

    if koneksi is not None and hitung_total_role_permissions(koneksi) > 0:
        fitur_aktif = set(ambil_permissions_role(koneksi, role))
        semua_fitur = set(ROLE_PERMISSIONS["PM"].keys()) | fitur_aktif
        return {fitur: (fitur in fitur_aktif) for fitur in sorted(semua_fitur)}

    # Ambil konfigurasi hak akses dari config.py agar aman dari mutasi
    return dict(template)


def periksa_hak_akses(
    koneksi: KoneksiMariaDB | None,
    actor_role: str | None,
    fitur: str,
    pesan: str = "[GAGAL] Tidak berwenang melakukan aksi ini.",
) -> None:
    """Pastikan actor_role memiliki izin pada fitur; tolak dengan PermissionError bila tidak."""
    if not actor_role or not ambil_hak_akses(actor_role, koneksi).get(fitur, False):
        raise PermissionError(pesan)


def daftar_akun(
    koneksi: KoneksiMariaDB,
    nama: str,
    email: str,
    password: str,
    role: str,
    division_id: str | int | None = None,
) -> int:
    """Daftar akun pengguna baru ke database.

    Args:
        koneksi: Instance KoneksiMariaDB.
        nama: Nama lengkap pengguna.
        email: Email unik.
        password: Password plaintext (akan di-hash sebelum disimpan).
        role: Role pengguna (PM, KOORDINATOR, PIC, ADMIN, IT).
        division_id: ID divisinya (opsional, untuk PIC/KOORDINATOR).

    Returns:
        Jumlah baris yang terpengaruh.
    """
    # Validasi seluruh data input wajib sebelum menyentuh database
    valid, pesan = validasi_bukan_kosong(nama, "nama")
    if not valid:
        raise ValueError(pesan)
    valid, pesan = validasi_bukan_kosong(email, "email")
    if not valid:
        raise ValueError(pesan)
    valid, pesan = validasi_bukan_kosong(password, "password")
    if not valid:
        raise ValueError(pesan)
    valid, pesan = validasi_email(email)
    if not valid:
        raise ValueError(pesan)
    valid, pesan = validasi_role(role)
    if not valid:
        raise ValueError(pesan)

    # Pastikan email belum digunakan oleh akun lain
    if cek_email_terdaftar(koneksi, email):
        raise ValueError("Email sudah terdaftar oleh pengguna lain.")

    # Buat salt acak dan hash password dengan PBKDF2 sebelum disimpan
    salt = buat_salt()
    password_hash = hash_password(password, salt)

    return tambah_user(koneksi, nama, email, password_hash, salt, role, division_id)


def login(koneksi: KoneksiMariaDB, email: str, password: str) -> tuple[dict | None, str]:
    """Proses login pengguna.

    Args:
        koneksi: Instance KoneksiMariaDB.
        email: Email pengguna.
        password: Password plaintext.

    Returns:
        Tuple (dict_user, pesan).
        - dict_user berisi: user_id, nama, email, role, division_id, permissions
        - pesan: "[OK] Berhasil login" atau "[GAGAL] Email/Password salah" dll.
    """
    # Pastikan email dan password tidak kosong sebelum query ke database
    valid, pesan = validasi_bukan_kosong(email, "email")
    if not valid:
        return None, f"[GAGAL] {pesan}"
    valid, pesan = validasi_bukan_kosong(password, "password")
    if not valid:
        return None, f"[GAGAL] {pesan}"

    # Cari akun pengguna berdasarkan alamat email
    user_data = ambil_user_theo_email(koneksi, email)
    if user_data is None:
        return None, "[GAGAL] Email tidak terdaftar."

    user_id, nama, email_db, password_hash_db, _salt_db, role_db, division_id, aktif = (
        user_data
    )

    # Tolak login bila akun sudah dinonaktifkan
    if not aktif:
        return None, "[GAGAL] Akun pengguna tidak aktif."

    # Verifikasi kecocokan password plaintext dengan hash + salt yang tersimpan
    if verifikasi_password(password, password_hash_db):
        permissions = ambil_hak_akses(role_db, koneksi)
        dict_user = {
            "user_id": user_id,
            "nama": nama,
            "email": email_db,
            "role": role_db,
            "division_id": division_id,
            "permissions": permissions,
        }
        return dict_user, "[OK] Berhasil login"

    return None, "[GAGAL] Email atau password salah. Maksimal 3 percobaan."
