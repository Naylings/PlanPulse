"""Task status and Issue module (Processes 3.1, 3.2, 3.3) for PlanPulse Version 1 (MF).

Provides functions for updating task status, recording issues/problems,
and taking follow-up actions. Every data change must be recorded in the
change history per FR-03.
"""

from __future__ import annotations

from uuid import uuid4

from src.planpulse.repositories.history_repo import tambah_history
from src.planpulse.repositories.issue_repo import tambah_issue, ubah_issue
from src.planpulse.repositories.notification_repo import tambah_notification
from src.planpulse.repositories.task_repo import ubah_task
from src.planpulse.utils.validators import validasi_status_tugas, validasi_urgensi


def ubah_status_tugas(koneksi, task_id: str, status_baru: str, user_id: int) -> int:
    """Perbarui status tugas.

    Setiap perubahan status harus dicatat ke riwayat perubahan (FR-03).

    Args:
        koneksi: Instance KoneksiMariaDB.
        task_id: ID tugas.
        status_baru: Status baru (Belum Mulai, Sedang Dikerjakan, Selesai, Tertunda).
        user_id: ID pengguna yang melakukan perubahan.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    valid, pesan = validasi_status_tugas(status_baru)
    if not valid:
        raise ValueError(pesan)

    rows = ubah_task(koneksi, task_id, status=status_baru)

    if rows > 0:
        tambah_history(koneksi, task_id, user_id, f"Status diubah menjadi {status_baru}")

    return rows


def catat_kendala(
    koneksi,
    task_id: str,
    pelapor_id: int,
    deskripsi: str,
    urgensi: str,
    issue_id: str | None = None,
) -> int:
    """Catat kendala/tugas kritis baru.

    Args:
        koneksi: Instance KoneksiMariaDB.
        task_id: ID tugas yang berkaitan.
        pelapor_id: ID pengguna pelapor.
        deskripsi: Deskripsi kendala.
        urgensi: Urgensi (Rendah, Sedang, Tinggi).
        issue_id: ID issue opsional (dibuat otomatis jika tidak diberikan).

    Returns:
        Jumlah baris yang terpengaruh.
    """
    valid, pesan = validasi_urgensi(urgensi)
    if not valid:
        raise ValueError(pesan)

    if not issue_id:
        issue_id = f"I{uuid4().hex[:9].upper()}"

    return tambah_issue(
        koneksi,
        issue_id=issue_id,
        task_id=task_id,
        pelapor_id=pelapor_id,
        deskripsi=deskripsi,
        urgensi=urgensi,
    )


def tindak_lanjut(koneksi, issue_id: str, koordinator_id: int, keputusan: str) -> int:
    """Catat tindak lanjut eskalasi ke PM.

    Args:
        koneksi: Instance KoneksiMariaDB.
        issue_id: ID issue terkait.
        koordinator_id: ID koordinator yang melakukan tindak lanjut.
        keputusan: Keputusan eskalasi.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    rows = ubah_issue(
        koneksi,
        issue_id,
        status_eskalasi="Ditindaklanjuti",
        tindak_lanjut=keputusan,
    )

    if rows > 0:
        pm_rows = koneksi.select(
            "SELECT user_id FROM users WHERE role = 'PM' AND aktif = 1 LIMIT 1"
        )
        target_user_id = pm_rows[0][0] if pm_rows else koordinator_id
        issue_rows = koneksi.select(
            "SELECT task_id FROM issues WHERE issue_id = ? LIMIT 1", (issue_id,)
        )
        task_id = issue_rows[0][0] if issue_rows else None
        tambah_notification(
            koneksi,
            user_id=target_user_id,
            task_id=task_id,
            tipe="Eskalasi",
            pesan=f"Issue {issue_id} ditindaklanjuti: {keputusan}",
        )

    return rows


def cek_tugas_kritis(koneksi, user_id: int | None = None) -> list[tuple]:
    """Daftar tugas kritis (terlambat/mendekati deadline).

    Digunakan oleh dashboard (FR-08).

    Args:
        koneksi: Instance KoneksiMariaDB.
        user_id: ID user opsional (untuk filter berdasarkan PIC).

    Returns:
        List of tuples tugas kritis (task_id, nama, deadline, nama_divisi, pic_nama).
    """
    dari_query = """
        SELECT t.task_id, t.nama, t.deadline, d.nama_divisi,
               u.nama AS pic_nama
        FROM tasks t
        JOIN divisions d ON t.division_id = d.division_id
        JOIN users u ON t.pic_id = u.user_id
        WHERE t.status != 'Selesai'
          AND t.deadline <= DATE_ADD(CURDATE(), INTERVAL 3 DAY)
    """
    params: list[object] = []
    if user_id is not None:
        dari_query += " AND t.pic_id = ?"
        params.append(user_id)
    dari_query += " ORDER BY t.deadline ASC"
    return koneksi.select(dari_query, tuple(params) if params else None)
