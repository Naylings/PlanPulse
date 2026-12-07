"""Modul koneksi database procedural (tanpa class) untuk PlanPulse Versi 1 (MF).

Menerapkan pendekatan procedural dan modular sesuai README.md:
- Tidak ada class KoneksiMariaDB
- Semua function menerima koneksi/parameter eksplisit
- SQL hanya berada di repository functions
- Mudah diuji dan dimahami
"""

from __future__ import annotations

import mariadb
import os
from datetime import datetime


def load_config(path: str | None = None) -> dict[str, str]:
    """Muat konfigurasi database dari file .env atau variabel environment.

    Args:
        path: Path ke file .env. Jika None, baca dari variabel environment.

    Returns:
        Dictionary berisi host, port, user, password, name.
    """
    env_values: dict[str, str] = {}
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    env_values[key.strip()] = value.strip().strip('"').strip("'")

    def get_val(key: str, default: str) -> str:
        # Prioritaskan nilai dari file .env lalu environment variable sistem
        return env_values.get(key) or os.getenv(key, default)

    return {
        "host": get_val("DB_HOST", "localhost"),
        "port": int(get_val("DB_PORT", "3306")),
        "user": get_val("DB_USER", "planpulse_user"),
        "password": get_val("DB_PASSWORD", ""),
        "name": get_val("DB_NAME", "planpulse_db"),
    }


def sambungkan(config: dict[str, str]) -> mariadb.Connection | None:
    """Buat koneksi ke MariaDB.

    Args:
        config: Dictionary konfigurasi database.

    Returns:
        Connection object atau None jika gagal.
    """
    try:
        conn = mariadb.connect(
            host=config["host"],
            port=config["port"],
            user=config["user"],
            password=config["password"],
            database=config["name"],
        )
        return conn
    except mariadb.Error as e:
        print(f"[GAGAL] Kesalahan koneksi MariaDB: {e}")
        return None


def tutup_koneksi(conn: mariadb.Connection | None) -> None:
    """Tutup koneksi database dengan aman.

    Args:
        conn: Connection object yang akan ditutup.
    """
    if conn is not None:
        try:
            conn.close()
        except mariadb.Error:
            pass


def select(conn: mariadb.Connection | None, query: str, params: tuple | None = None) -> list[tuple]:
    """Eksekusi query SELECT dengan parameterized query.

    Args:
        conn: Connection object.
        query: Query SQL parameterized.
        params: Parameter untuk query (opsional).

    Returns:
        List of tuples hasil query.
    """
    if conn is None:
        return []
    try:
        cursor = conn.cursor()
        if params is not None:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        result = cursor.fetchall()
        cursor.close()
        return list(result)
    except mariadb.Error as e:
        print(f"[GAGAL] Kesalahan query SELECT: {e}")
        return []


def execute_write(conn: mariadb.Connection | None, query: str, params: tuple) -> int:
    """Eksekusi query INSERT/UPDATE/DELETE.

    Args:
        conn: Connection object.
        query: Query SQL parameterized.
        params: Parameter untuk query.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    if conn is None:
        return 0
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        affected = cursor.rowcount
        cursor.close()
        return affected
    except mariadb.Error as e:
        print(f"[GAGAL] Kesalahan query: {e}")
        try:
            conn.rollback()
        except mariadb.Error:
            pass
        return 0


def insert(conn: mariadb.Connection | None, query: str, params: tuple) -> int:
    """Eksekusi query INSERT.

    Args:
        conn: Connection object.
        query: Query SQL parameterized.
        params: Parameter untuk query.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    return execute_write(conn, query, params)


def update(conn: mariadb.Connection | None, query: str, params: tuple) -> int:
    """Eksekusi query UPDATE.

    Args:
        conn: Connection object.
        query: Query SQL parameterized.
        params: Parameter untuk query.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    return execute_write(conn, query, params)


def delete(conn: mariadb.Connection | None, query: str, params: tuple) -> int:
    """Eksekusi query DELETE.

    Args:
        conn: Connection object.
        query: Query SQL parameterized.
        params: Parameter untuk query.

    Returns:
        Jumlah baris yang terhapus.
    """
    return execute_write(conn, query, params)