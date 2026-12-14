"""Repository untuk tabel users (D1 - Pengguna).

Mengenkapsulasi semua operasi SQL ke tabel users beserta relasinya.
Semua query menggunakan parameterized query untuk keamanan (NFR-SA-01).
"""

from __future__ import annotations

from planpulse.repositories.koneksi import KoneksiMariaDB


def ambil_semua_users(koneksi: KoneksiMariaDB) -> list[tuple]:
    """Ambil semua data pengguna."""
    query = (
        "SELECT user_id, nama, email, role, division_id, aktif, created_at "
        "FROM users"
    )
    return koneksi.select(query)


def ambil_daftar_role_users(koneksi: KoneksiMariaDB) -> list[tuple]:
    """Ambil daftar pengguna diurutkan menurut role dan nama."""
    query = (
        "SELECT user_id, nama, email, role, aktif "
        "FROM users ORDER BY role, nama"
    )
    return koneksi.select(query)


def ambil_user_theo_id(koneksi: KoneksiMariaDB, user_id: int) -> list[tuple] | None:
    """Ambil data pengguna berdasarkan ID."""
    query = (
        "SELECT user_id, nama, email, password_hash, salt, role, "
        "division_id, aktif, created_at "
        "FROM users WHERE user_id = ?"
    )
    results = koneksi.select(query, (user_id,))
    return results if results else None


def ambil_user_theo_email(koneksi: KoneksiMariaDB, email: str) -> tuple | None:
    """Ambil satu data pengguna berdasarkan email."""
    query = (
        "SELECT user_id, nama, email, password_hash, salt, role, division_id, aktif "
        "FROM users WHERE email = ? LIMIT 1"
    )
    results = koneksi.select(query, (email,))
    return results[0] if results else None


def ambil_status_aktif_user(koneksi: KoneksiMariaDB, user_id: int) -> tuple | None:
    """Ambil role dan status aktif pengguna berdasarkan user_id."""
    query = "SELECT role, aktif FROM users WHERE user_id = ? LIMIT 1"
    results = koneksi.select(query, (user_id,))
    return results[0] if results else None


def hitung_user_aktif(koneksi: KoneksiMariaDB) -> int:
    """Hitung jumlah akun pengguna yang masih aktif."""
    query = "SELECT COUNT(*) FROM users WHERE aktif = 1"
    results = koneksi.select(query)
    return int(results[0][0]) if results else 0


def ambil_pm_aktif(koneksi: KoneksiMariaDB) -> int | None:
    """Ambil user_id satu PM yang aktif untuk penerima notifikasi eskalasi."""
    query = "SELECT user_id FROM users WHERE role = 'PM' AND aktif = 1 LIMIT 1"
    results = koneksi.select(query)
    return int(results[0][0]) if results else None


def tambah_user(
    koneksi: KoneksiMariaDB,
    nama: str,
    email: str,
    password_hash: str,
    salt: str,
    role: str,
    division_id: str | int | None = None,
    aktif: bool = True,
) -> int:
    """Tambah pengguna baru ke database."""
    query = (
        "INSERT INTO users "
        "(nama, email, password_hash, salt, role, division_id, aktif, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, NOW())"
    )
    params = (nama, email, password_hash, salt, role, division_id, aktif)
    return koneksi.insert(query, params)


def ubah_user(
    koneksi: KoneksiMariaDB,
    user_id: int,
    nama: str | None = None,
    email: str | None = None,
    role: str | None = None,
    division_id: str | int | None = None,
    aktif: bool | None = None,
    password_hash: str | None = None,
    salt: str | None = None,
) -> int:
    """Update data pengguna secara selektif untuk kolom yang diisi."""
    updates: list[str] = []
    params: list[object] = []

    if nama is not None:
        updates.append("nama = ?")
        params.append(nama)
    if email is not None:
        updates.append("email = ?")
        params.append(email)
    if role is not None:
        updates.append("role = ?")
        params.append(role)
    if division_id is not None:
        updates.append("division_id = ?")
        params.append(division_id)
    if aktif is not None:
        updates.append("aktif = ?")
        params.append(aktif)
    if password_hash is not None:
        updates.append("password_hash = ?")
        params.append(password_hash)
    if salt is not None:
        updates.append("salt = ?")
        params.append(salt)

    if not updates:
        return 0

    query = f"UPDATE users SET {', '.join(updates)} WHERE user_id = ?"
    params.append(user_id)
    return koneksi.update(query, tuple(params))


def nonaktifkan_user(koneksi: KoneksiMariaDB, user_id: int) -> int:
    """Nonaktifkan pengguna (set aktif = 0) tanpa menghapus permanen."""
    query = "UPDATE users SET aktif = 0 WHERE user_id = ?"
    return koneksi.update(query, (user_id,))


def cek_email_terdaftar(koneksi: KoneksiMariaDB, email: str) -> bool:
    """Cek apakah email sudah terdaftar di database."""
    query = "SELECT COUNT(*) FROM users WHERE email = ?"
    results = koneksi.select(query, (email,))
    return bool(results and results[0][0] > 0)


def hitung_total_role_permissions(koneksi: KoneksiMariaDB) -> int:
    """Hitung jumlah baris pada tabel role_permissions."""
    query = "SELECT COUNT(*) FROM role_permissions"
    results = koneksi.select(query)
    if isinstance(results, list) and results:
        return int(results[0][0])
    return 0


def ambil_permissions_role(koneksi: KoneksiMariaDB, role: str) -> list[str]:
    """Ambil daftar fitur yang diizinkan untuk suatu role dari tabel role_permissions."""
    query = "SELECT fitur FROM role_permissions WHERE role = ? ORDER BY fitur"
    results = koneksi.select(query, (role,))
    if not isinstance(results, list):
        return []
    return [str(row[0]) for row in results]


def tambah_role_permission(koneksi: KoneksiMariaDB, role: str, fitur: str) -> int:
    """Berikan izin fitur tertentu pada suatu role di tabel role_permissions."""
    query = "INSERT IGNORE INTO role_permissions (role, fitur) VALUES (?, ?)"
    return koneksi.insert(query, (role, fitur))


def hapus_role_permission(koneksi: KoneksiMariaDB, role: str, fitur: str) -> int:
    """Cabut izin fitur tertentu dari suatu role di tabel role_permissions."""
    query = "DELETE FROM role_permissions WHERE role = ? AND fitur = ?"
    return koneksi.delete(query, (role, fitur))
