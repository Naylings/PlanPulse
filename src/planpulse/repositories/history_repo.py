"""Repository untuk tabel change_history (D6 - Riwayat Perubahan).

Mengenkapsulasi semua operasi SQL ke tabel change_history.
"""

from __future__ import annotations

from src.planpulse.repositories.koneksi import KoneksiMariaDB


def ambil_semua_history(koneksi: KoneksiMariaDB) -> list[tuple]:
    """Ambil seluruh riwayat perubahan.

    Returns:
        List of tuples dari tabel change_history beserta nama pengguna dan task.
    """
    query = """
        SELECT ch.history_id, u.nama AS pengguna_nama, t.nama AS task_nama,
               ch.perubahan, ch.waktu
        FROM change_history ch
        LEFT JOIN users u ON ch.user_id = u.user_id
        LEFT JOIN tasks t ON ch.task_id = t.task_id
    """
    return koneksi.select(query)


def ambil_history_theo_task(koneksi: KoneksiMariaDB, task_id: str) -> list[tuple]:
    """Ambil riwayat perubahan untuk tugas tertentu.

    Args:
        koneksi: Instance KoneksiMariaDB.
        task_id: ID task.

    Returns:
        List of tuples riwayat untuk task tertentu.
    """
    query = """
        SELECT ch.history_id, u.nama AS pengguna_nama, ch.perubahan, ch.waktu
        FROM change_history ch
        LEFT JOIN users u ON ch.user_id = u.user_id
        WHERE ch.task_id = ?
    """
    return koneksi.select(query, (task_id,))


def tambah_history(
    koneksi: KoneksiMariaDB, task_id: str | int | None, user_id: int, perubahan: str
) -> int:
    """Catat perubahan ke riwayat.

    Args:
        koneksi: Instance KoneksiMariaDB.
        task_id: ID task yang diubah (bisa None untuk perubahan umum).
        user_id: ID pengguna yang melakukan perubahan.
        perubahan: Deskripsi perubahan yang dilakukan.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    query = (
        "INSERT INTO change_history (task_id, user_id, perubahan, waktu) "
        "VALUES (?, ?, ?, NOW())"
    )
    params = (task_id, user_id, perubahan)
    return koneksi.insert(query, params)


def hapus_history(koneksi: KoneksiMariaDB, history_id: int) -> int:
    """Hapus catatan riwayat (hanya untuk admin).

    Args:
        koneksi: Instance KoneksiMariaDB.
        history_id: ID riwayat.

    Returns:
        Jumlah baris yang terhapus.
    """
    query = "DELETE FROM change_history WHERE history_id = ?"
    return koneksi.delete(query, (history_id,))
