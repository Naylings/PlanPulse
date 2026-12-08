"""Koneksi database MariaDB untuk layer repositories.

Membaca konfigurasi dari file .env dan menggunakan parameterized query
untuk seluruh query SQL. Menangani error koneksi dan menutup cursor/connection
setelah operasi selesai sesuai NFR-MA-01 (modular dan terdokumentasi).
"""

from __future__ import annotations

import os
from pathlib import Path

import mariadb


def _cari_env() -> Path:
    """Cari file .env: folder kerja dulu, lalu root proyek (tiga level di atas modul ini).

    Returns:
        Path .env pertama yang ada; bila tidak ada, Path(".env") (akan dilewati).
    """
    root_proyek = Path(__file__).resolve().parents[3]
    for kandidat in (Path(".env"), root_proyek / ".env"):
        if kandidat.exists():
            return kandidat
    return Path(".env")


def load_config(path: str | None = None) -> dict[str, str | int]:
    """Muat konfigurasi database dari file .env atau variabel environment.

    Args:
        path: Path ke file .env. Jika None, otomatis mencari .env di direktori kerja.

    Returns:
        Dictionary berisi host, port, user, password, name.
    """
    # Tanpa path eksplisit: cari .env di folder kerja, lalu di root proyek.
    # (README menjalankan aplikasi dari src/, sedangkan .env berada di root proyek.)
    env_path = Path(path) if path else _cari_env()
    env_values: dict[str, str] = {}
    if env_path.exists():
        # utf-8-sig: aman bila editor Windows menambahkan BOM di awal file
        with open(env_path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                # Lewati baris kosong atau komentar
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    env_values[key.strip()] = value.strip().strip('"').strip("'")

    def get_val(key: str, default: str) -> str:
        # Prioritaskan nilai dari file .env lalu environment variable sistem
        return env_values.get(key) or os.getenv(key, default)

    raw_port = get_val("DB_PORT", "3306")
    try:
        port: int | str = int(raw_port)
    except ValueError:
        port = raw_port

    return {
        "host": get_val("DB_HOST", "localhost"),
        "port": port,
        "user": get_val("DB_USER", "planpulse_user"),
        "password": get_val("DB_PASSWORD", ""),
        "name": get_val("DB_NAME", "planpulse_db"),
    }


class KoneksiMariaDB:
    """Mengelola koneksi MariaDB dan operasi CRUD dasar."""

    def __init__(self, config: dict[str, str | int] | None = None) -> None:
        self.config: dict[str, str | int] = config or load_config()
        self.conn: mariadb.Connection | None = None
        self.cursor: mariadb.Cursor | None = None

    def sambungkan(self) -> bool:
        """Buat koneksi ke MariaDB.

        Returns:
            True jika koneksi berhasil, False jika gagal.
        """
        try:
            self.conn = mariadb.connect(
                host=str(self.config.get("host", "localhost")),
                port=int(self.config.get("port", 3306)),
                user=str(self.config.get("user", "planpulse_user")),
                password=str(self.config.get("password", "")),
                database=str(self.config.get("name", "planpulse_db")),
            )
            self.cursor = self.conn.cursor()
            return True
        except mariadb.Error as e:
            print(f"[GAGAL] Kesalahan koneksi MariaDB: {e}")
            self.conn = None
            self.cursor = None
            return False

    def tutup_koneksi(self) -> None:
        """Tutup cursor dan koneksi database dengan aman."""
        try:
            if self.cursor is not None:
                self.cursor.close()
        except mariadb.Error as e:
            print(f"[GAGAL] Kesalahan saat menutup cursor: {e}")
        finally:
            self.cursor = None

        try:
            if self.conn is not None:
                self.conn.close()
        except mariadb.Error as e:
            print(f"[GAGAL] Kesalahan saat menutup koneksi: {e}")
        finally:
            self.conn = None

    def _ensure_ready(self) -> tuple[mariadb.Connection, mariadb.Cursor] | None:
        # Pastikan koneksi dan cursor sudah aktif sebelum query dijalankan
        if self.conn is None or self.cursor is None:
            print(
                "[GAGAL] Koneksi database belum aktif. Panggil sambungkan() terlebih dahulu."
            )
            return None
        return self.conn, self.cursor

    def select(self, query: str, params: tuple | None = None) -> list[tuple]:
        """Eksekusi query SELECT dengan parameterized query.

        Args:
            query: Query SQL parameterized.
            params: Parameter untuk query (opsional).

        Returns:
            List of tuples hasil query.
        """
        ready = self._ensure_ready()
        if ready is None:
            return []
        _, cursor = ready

        try:
            if params is not None:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            return list(cursor.fetchall())
        except mariadb.Error as e:
            print(f"[GAGAL] Kesalahan query SELECT: {e}")
            return []

    def _execute_write(self, action: str, query: str, params: tuple) -> int:
        # Jalankan INSERT/UPDATE/DELETE dalam satu transaksi dan rollback jika gagal
        ready = self._ensure_ready()
        if ready is None:
            return 0
        conn, cursor = ready

        try:
            cursor.execute(query, params)
            conn.commit()
            return cursor.rowcount
        except mariadb.Error as e:
            print(f"[GAGAL] Kesalahan query {action}: {e}")
            try:
                conn.rollback()
            except mariadb.Error:
                pass
            return 0

    def insert(self, query: str, params: tuple) -> int:
        """Eksekusi query INSERT dengan parameterized query."""
        return self._execute_write("INSERT", query, params)

    def update(self, query: str, params: tuple) -> int:
        """Eksekusi query UPDATE dengan parameterized query."""
        return self._execute_write("UPDATE", query, params)

    def delete(self, query: str, params: tuple) -> int:
        """Eksekusi query DELETE dengan parameterized query."""
        return self._execute_write("DELETE", query, params)
