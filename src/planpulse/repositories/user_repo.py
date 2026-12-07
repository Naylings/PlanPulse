"""Repository untuk tabel users (D1 - Pengguna).

Mengenkapsulasi semua operasi SQL ke tabel users beserta relasinya.
Semua query menggunakan parameterized query dan function procedural dari database.py.
"""

from __future__ import annotations

from src.planpulse.repositories.database import (
    load_config, sambungkan, tutup_koneksi, select, execute_write, insert, update, delete
)


def ambil_config() -> dict[str, str]:
    """Muat konfigurasi database."""
    return load_config()


def ambil_semua_users(config_path: str | None = None) -> list[tuple]:
    """Ambil semua data pengguna.

    Args:
        config_path: Path ke file konfigurasi database.

    Returns:
        List of tuples dari tabel users.
    """
    config = ambil_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "SELECT user_id, nama, email, role, division_id, aktif, created_at FROM users"
        return select(conn, query)
    finally:
        tutup_koneksi(conn)


def ambil_user_theo_id(config_path: str | None = None, user_id: int | None = None) -> list[tuple] | None:
    """Ambil data pengguna berdasarkan ID.

    Args:
        config_path: Path ke file konfigurasi database.
        user_id: ID pengguna.

    Returns:
        List of tuples atau None jika tidak ditemukan.
    """
    config = ambil_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "SELECT user_id, nama, email, password_hash, salt, role, division_id, aktif, created_at FROM users WHERE user_id = ?"
        results = select(conn, query, (user_id,))
        return results if results else None
    finally:
        tutup_koneksi(conn)


def ambil_user_theo_email(config_path: str | None = None, email: str | None = None) -> list[tuple] | None:
    """Ambil data pengguna berdasarkan email.

    Args:
        config_path: Path ke file konfigurasi database.
        email: Email.

    Returns:
        List of tuples atau None jika tidak ditemukan.
    """
    config = ambil_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "SELECT user_id, nama, email, password_hash, salt, role, division_id, aktif, created_at FROM users WHERE email = ?"
        results = select(conn, query, (email,))
        return results if results else None
    finally:
        tutup_koneksi(conn)


def tambah_user(config_path: str | None = None, nama: str | None = None, email: str | None = None,
                password_hash: str | None = None, salt: str | None = None, role: str | None = None,
                division_id: int | None = None, aktif: bool | None = True) -> int:


def tambah_user(config_path: str | None = None, nama: str | None = None, email: str | None = None,
                password_hash: str | None = None, salt: str | None = None, role: str | None = None,
                division_id: int | None = None, aktif: bool | None = True) -> int:
    """Tambah pengguna baru ke database.

    Args:
        config_path: Path ke file konfigurasi database.
        nama: Nama lengkap pengguna.
        email: Email unik.
        password_hash: Hash password (sudah di-hash).
        salt: Salt untuk password.
        role: Role pengguna (PM, KOORDINATOR, PIC, ADMIN, IT).
        division_id: ID divisinya (opsional).
        aktif: Status aktif.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = ambil_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = (
            "INSERT INTO users (nama, email, password_hash, salt, role, division_id, aktif, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, NOW())"
        )
        params = (nama, email, password_hash, salt, role, division_id, aktif)
        return execute_write(conn, query, params)
    finally:
        tutup_koneksi(conn)


def ubah_user(config_path: str | None = None, user_id: int | None = None, nama: str | None = None,
              email: str | None = None, password_hash: str | None = None, role: str | None = None,
              division_id: int | None = None, aktif: bool | None = None) -> int:
    """Update data pengguna.

    Args:
        config_path: Path ke file konfigurasi database.
        user_id: ID pengguna yang akan diupdate.
        nama: Nama baru (opsional).
        email: Email baru (opsional).
        password_hash: Hash password baru (opsional).
        role: Role baru (opsional).
        division_id: Division ID baru (opsional).
        aktif: Status aktif baru (opsional).

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = ambil_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        updates = []
        params = []

        if nama is not None:
            updates.append("nama = ?")
            params.append(nama)
        if email is not None:
            updates.append("email = ?")
            params.append(email)
        if password_hash is not None:
            updates.append("password_hash = ?")
            params.append(password_hash)
        if role is not None:
            updates.append("role = ?")
            params.append(role)
        if division_id is not None:
            updates.append("division_id = ?")
            params.append(division_id)
        if aktif is not None:
            updates.append("aktif = ?")
            params.append(aktif)

        if not updates:
            return 0

        query = f"UPDATE users SET {', '.join(updates)} WHERE user_id = ?"
        params.append(user_id)
        return execute_write(conn, query, params)
    finally:
        tutup_koneksi(conn)


def nonaktifkan_user(config_path: str | None = None, user_id: int | None = None) -> int:
    """Nonaktifkan pengguna (set aktif = 0) rather than menghapus.

    Args:
        config_path: Path ke file konfigurasi database.
        user_id: ID pengguna.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = ambil_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "UPDATE users SET aktif = 0 WHERE user_id = ?"
        return execute_write(conn, query, (user_id,))
    finally:
        tutup_koneksi(conn)


def cek_email_terdaftar(config_path: str | None = None, email: str | None = None) -> bool:
    """Cek apakah email sudah terdaftar di database.

    Args:
        config_path: Path ke file konfigurasi database.
        email: Email yang dicek.

    Returns:
        True jika email sudah terdaftar, False jika belum.
    """
    config = ambil_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "SELECT COUNT(*) FROM users WHERE email = ?"
        results = select(conn, query, (email,))
        return results and results[0][0] > 0 if results else False
    finally:
        tutup_koneksi(conn)