"""Modul keamanan untuk PlanPulse Versi 1 (MF).

Menyediakan fungsi hashing password dengan PBKDF2-HMAC dan salt acak,
sebagaimana dipersyaratkan untuk FR-12 (Login, akun, role, hak akses)
dan deviasi dari enkripsi yang bisa dibalik.

Konsep:
- Password tidak pernah disimpan dalam teks biasa di database.
- Setiap password memiliki salt acak sehingga hash berbeda untuk password yang sama.
- Fungsi ini dirancang untuk digunakan di `services/auth.py` saat proses login.
"""

from __future__ import annotations

import hashlib
import hmac
import os


def buat_salt(panjang: int = 16) -> str:
    """Buat salt acak untuk hashing password.

    Args:
        panjang: Panjang byte acak salt (default 16 byte / 32 hex karakter).

    Returns:
        String salt berupa hex.
    """
    return os.urandom(panjang).hex()


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash password menggunakan PBKDF2-HMAC-SHA256.

    Args:
        password: Password plaintext.
        salt: Salt opsional. Jika None, salt akan digenerate otomatis.

    Returns:
        String format: salt$hash (untuk kemudahan parsing).
    """
    if salt is None:
        salt = buat_salt()
    hash_value = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000
    ).hex()
    return f"{salt}${hash_value}"


def verifikasi_password(password_plain: str, hash_disimpan: str) -> bool:
    """Verifikasi password terhadap hash yang sudah disimpan.

    Args:
        password_plain: Password yang dimasukkan pengguna.
        hash_disimpan: Hash dari database (format: salt$hash).

    Returns:
        True jika password cocok, False jika salah.
    """
    try:
        parts = hash_disimpan.split("$")
        if len(parts) != 2:
            return False
        salt, hash_value = parts
        hash_baru = hashlib.pbkdf2_hmac(
            "sha256", password_plain.encode("utf-8"), salt.encode("utf-8"), 100000
        ).hex()
        return hmac.compare_digest(hash_baru, hash_value)
    except (ValueError, TypeError, AttributeError):
        return False
