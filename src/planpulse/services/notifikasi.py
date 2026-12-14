"""Modul notifikasi dalam aplikasi (Proses 4.3 dan 4.4, FR-08, FR-09).

Menangani pembuatan pengingat deadline/kendala/eskalasi, pengecekan
notifikasi belum dibaca saat login, dan penandaan sudah dibaca.
"""

from __future__ import annotations

from planpulse.config import BATAS_HARI
from planpulse.repositories.koneksi import KoneksiMariaDB
from planpulse.repositories.notification_repo import (
    ambil_notification_theo_id,
    ambil_notifications_belum_dibaca,
    ambil_semua_notifications,
    cek_notifikasi_hari_ini,
    tambah_notification,
    tandai_dibaca,
    tandai_semua_dibaca,
)
from planpulse.repositories.task_repo import ambil_tasks_kritis


def buat_notifikasi_deadline(
    koneksi: KoneksiMariaDB, user_id: int | None = None
) -> int:
    """Periksa tugas yang mendekati deadline atau terlambat lalu buat notifikasinya.

    Tugas yang berstatus 'Selesai' tidak diproses. Jika notifikasi deadline
    untuk tugas dan user yang sama sudah dibuat hari ini, tidak dibuat ulang.

    Args:
        koneksi: Instance koneksi MariaDB.
        user_id: Jika diisi, hanya periksa tugas milik PIC tersebut.

    Returns:
        Jumlah notifikasi baru yang berhasil dibuat.
    """
    tugas_kritis = ambil_tasks_kritis(
        koneksi, user_id=user_id, batas_hari=BATAS_HARI
    )
    dibuat = 0

    for row in tugas_kritis:
        task_id, nama_tugas, deadline, _divisi, _pic_nama, pic_id = row
        # Cegah duplikasi notifikasi deadline pada hari yang sama
        if cek_notifikasi_hari_ini(koneksi, int(pic_id), str(task_id), "Deadline"):
            continue
        pesan = (
            f"Pengingat deadline tugas {task_id} ({nama_tugas}) pada {deadline}."
        )
        dibuat += tambah_notification(
            koneksi,
            user_id=int(pic_id),
            task_id=str(task_id),
            tipe="Deadline",
            pesan=pesan,
        )

    return dibuat


def buat_notifikasi_kendala(
    koneksi: KoneksiMariaDB, user_id: int, task_id: str | None, pesan: str
) -> int:
    """Buat notifikasi kendala baru untuk koordinator atau PM."""
    return tambah_notification(
        koneksi, user_id=user_id, task_id=task_id, tipe="Kendala", pesan=pesan
    )


def buat_notifikasi_eskalasi(
    koneksi: KoneksiMariaDB, user_id: int, task_id: str | None, pesan: str
) -> int:
    """Buat notifikasi eskalasi kendala ke PM."""
    return tambah_notification(
        koneksi, user_id=user_id, task_id=task_id, tipe="Eskalasi", pesan=pesan
    )


def notifikasi_belum_dibaca(
    koneksi: KoneksiMariaDB, user_id: int
) -> list[tuple]:
    """Ambil seluruh notifikasi milik user yang belum dibaca."""
    return ambil_notifications_belum_dibaca(koneksi, user_id)


def semua_notifikasi(
    koneksi: KoneksiMariaDB, user_id: int | None = None
) -> list[tuple]:
    """Ambil semua riwayat notifikasi user (dibaca maupun belum)."""
    return ambil_semua_notifications(koneksi, user_id)


def tandai_notifikasi_dibaca(
    koneksi: KoneksiMariaDB,
    notification_id: int,
    user_id: int | None = None,
) -> int:
    """Tandai satu notifikasi sebagai sudah dibaca (validasi kepemilikan jika user_id diisi)."""
    if user_id is not None:
        ada = ambil_notification_theo_id(koneksi, notification_id)
        if ada and int(ada[0][1]) != int(user_id):
            raise PermissionError(
                "[GAGAL] Tidak berwenang menandai notifikasi milik pengguna lain."
            )
    return tandai_dibaca(koneksi, notification_id, user_id=user_id)


def tandai_semua_notifikasi_dibaca(koneksi: KoneksiMariaDB, user_id: int) -> int:
    """Tandai seluruh notifikasi belum dibaca milik pengguna sebagai sudah dibaca."""
    return tandai_semua_dibaca(koneksi, user_id)
