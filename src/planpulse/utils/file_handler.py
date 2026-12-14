"""Modul operasi file untuk PlanPulse Versi 1 (MF).

Menyediakan fungsi baca/tulis file untuk kebutuhan aplikasi,
terutama untuk operasi lampiran (attachments) dan penulisan log aktivitas.

Aturan:
- Hanya boleh diakses dari layer `services`, bukan langsung dari `cli`.
- Operasi file harus menggunakan `open()` dengan mode yang tepat.
- Log aktivitas ditulis dengan mode append ("a") agar log tidak overscribe.
- Lampiran disimpan di folder `attachments/`; database hanya menyimpan path.
"""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo


def baca_file(path: str) -> str:
    """Baca konten file teks.

    Args:
        path: Path ke file yang dibaca.

    Returns:
        Konten file sebagai string. Jika file tidak ditemukan, kembalikan string kosong.
    """
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def tulis_file(path: str, konten: str, mode: str = "w") -> bool:
    """Tulis konten ke file teks.

    Args:
        path: Path file tujuan.
        konten: Konten yang ditulis.
        mode: Mode tulis ("w" untuk tulis baru, "a" untuk tambah/append).

    Returns:
        True jika berhasil ditulis.
    """
    try:
        with open(path, mode, encoding="utf-8") as f:
            f.write(konten)
        return True
    except OSError as e:
        print(f"[GAGAL] Gagal menulis file {path}: {e}")
        return False


def salin_lampiran(path_sumber: str, path_tujuan: str) -> bool:
    """Salin berkas lampiran dari sumber ke tujuan.

    Digunakan saat pengguna menyimpan lampiran tugas.
    File dibaca dalam mode biner ("rb") dan ditulis kembali dalam mode biner.

    Args:
        path_sumber: Path file sumber.
        path_tujuan: Path file tujuan.

    Returns:
        True jika berhasil disalin.
    """
    try:
        with open(path_sumber, "rb") as src, open(path_tujuan, "wb") as dst:
            dst.write(src.read())
        return True
    except FileNotFoundError:
        print(f"[GAGAL] File sumber tidak ditemukan: {path_sumber}")
        return False
    except OSError as e:
        print(f"[GAGAL] Gagal menyalin lampiran: {e}")
        return False


def buat_log_aktivitas(path_log: str, pesan: str, user_id: int | None = None) -> bool:
    """Tulis log aktivitas ke file log.

    Log ditambahkan (append) ke akhir file agar history preserved.
    Format log: [timestamp] user_id - pesan

    Args:
        path_log: Path file log (mis. logs/app.log).
        pesan: Deskripsi aktivitas.
        user_id: ID pengguna yang melakukan aktivitas (opsional).

    Returns:
        True jika berhasil menulis log.
    """
    try:
        timestamp = datetime.now(ZoneInfo("Asia/Jakarta")).strftime("%Y-%m-%d %H:%M:%S")
        user_info = f"[User {user_id}] " if user_id is not None else ""
        konten = f"[{timestamp}] {user_info}{pesan}\n"
        return tulis_file(path_log, konten, mode="a")
    except OSError as e:
        print(f"[GAGAL] Gagal membuat log: {e}")
        return False
