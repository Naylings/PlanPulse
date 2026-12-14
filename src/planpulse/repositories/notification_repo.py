"""Repository untuk tabel notifications (D8 - Notifikasi).

Mengenkapsulasi semua operasi SQL ke tabel notifications.
"""

from __future__ import annotations

from planpulse.repositories.koneksi import KoneksiMariaDB


def ambil_semua_notifications(
    koneksi: KoneksiMariaDB, user_id: int | None = None
) -> list[tuple]:
    """Ambil semua notifikasi, opsional difilter menurut user_id."""
    if user_id is not None:
        query = (
            "SELECT notification_id, user_id, task_id, tipe, pesan, dibaca, dibuat "
            "FROM notifications WHERE user_id = ? "
            "ORDER BY dibuat DESC, notification_id DESC"
        )
        return koneksi.select(query, (user_id,))
    query = (
        "SELECT notification_id, user_id, task_id, tipe, pesan, dibaca, dibuat "
        "FROM notifications ORDER BY dibuat DESC, notification_id DESC"
    )
    return koneksi.select(query)


def ambil_notifications_belum_dibaca(
    koneksi: KoneksiMariaDB, user_id: int
) -> list[tuple]:
    """Ambil notifikasi milik pengguna yang belum dibaca."""
    query = (
        "SELECT notification_id, user_id, task_id, tipe, pesan, dibaca, dibuat "
        "FROM notifications WHERE user_id = ? AND dibaca = 0 "
        "ORDER BY dibuat DESC, notification_id DESC"
    )
    return koneksi.select(query, (user_id,))


def cek_notifikasi_hari_ini(
    koneksi: KoneksiMariaDB, user_id: int, task_id: str, tipe: str
) -> bool:
    """Cek apakah notifikasi serupa sudah dibuat hari ini agar tidak dobel."""
    query = (
        "SELECT COUNT(*) FROM notifications "
        "WHERE user_id = ? AND task_id = ? AND tipe = ? AND DATE(dibuat) = CURDATE()"
    )
    results = koneksi.select(query, (user_id, task_id, tipe))
    return bool(results and results[0][0] > 0)


def ambil_notification_theo_id(
    koneksi: KoneksiMariaDB, notification_id: int
) -> list[tuple] | None:
    """Ambil notifikasi berdasarkan ID."""
    query = (
        "SELECT notification_id, user_id, task_id, tipe, pesan, dibaca, dibuat "
        "FROM notifications WHERE notification_id = ?"
    )
    results = koneksi.select(query, (notification_id,))
    return results if results else None


def tambah_notification(
    koneksi: KoneksiMariaDB,
    user_id: int,
    task_id: str | None,
    tipe: str,
    pesan: str,
) -> int:
    """Tambah notifikasi baru ke database."""
    query = (
        "INSERT INTO notifications (user_id, task_id, tipe, pesan, dibaca, dibuat) "
        "VALUES (?, ?, ?, ?, 0, NOW())"
    )
    return koneksi.insert(query, (user_id, task_id, tipe, pesan))


def tandai_dibaca(
    koneksi: KoneksiMariaDB, notification_id: int, user_id: int | None = None
) -> int:
    """Tandai notifikasi sebagai sudah dibaca."""
    if user_id is not None:
        query = (
            "UPDATE notifications SET dibaca = 1 "
            "WHERE notification_id = ? AND user_id = ?"
        )
        return koneksi.update(query, (notification_id, user_id))
    query = "UPDATE notifications SET dibaca = 1 WHERE notification_id = ?"
    return koneksi.update(query, (notification_id,))


def tandai_semua_dibaca(koneksi: KoneksiMariaDB, user_id: int) -> int:
    """Tandai semua notifikasi belum dibaca milik pengguna sebagai sudah dibaca."""
    query = "UPDATE notifications SET dibaca = 1 WHERE user_id = ? AND dibaca = 0"
    return koneksi.update(query, (user_id,))


def hapus_notification(koneksi: KoneksiMariaDB, notification_id: int) -> int:
    """Hapus notifikasi dari database."""
    query = "DELETE FROM notifications WHERE notification_id = ?"
    return koneksi.delete(query, (notification_id,))
