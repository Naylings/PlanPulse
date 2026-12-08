"""Task status and Issue module (Processes 3.1, 3.2, 3.3) for PlanPulse Version 1 (MF).

Provides functions for updating task status, recording issues/problems,
and taking follow-up actions. Every data change must be recorded in the
change history per FR-03.
"""

from __future__ import annotations

from uuid import uuid4

from planpulse.config import ROLE_PERMISSIONS
from planpulse.repositories.issue_repo import tambah_issue, ubah_issue
from planpulse.repositories.notification_repo import tambah_notification
from planpulse.services.audit import catat_perubahan
from planpulse.repositories.task_repo import ambil_task_theo_id, ubah_task
from planpulse.utils.validators import validasi_status_tugas, validasi_urgensi


def _boleh_ubah_status(
    role: str | None, user_id: int, user_division_id: str | None, tugas: tuple
) -> bool:
    """Aturan FR-07: PM semua tugas, Koordinator tugas divisinya, PIC tugas miliknya.

    ADMIN dan IT tidak pernah boleh mengubah status (NFR-SE-02).
    tugas: tuple dari ambil_task_theo_id (indeks 4 = division_id, 5 = pic_id).
    """
    if not role or not ROLE_PERMISSIONS.get(role, {}).get("update_status", False):
        return False
    if role == "PM":
        return True
    if role == "KOORDINATOR":
        return user_division_id is not None and str(tugas[4]) == str(user_division_id)
    if role == "PIC":
        return int(tugas[5]) == int(user_id)
    return False


def ubah_status_tugas(
    koneksi,
    task_id: str,
    status_baru: str,
    user_id: int,
    user_role: str | None = None,
    user_division_id: str | None = None,
) -> int:
    """Perbarui status tugas (FR-07) dengan pemeriksaan hak akses.

    Setiap perubahan status dicatat ke riwayat perubahan (FR-03).

    Args:
        koneksi: Instance KoneksiMariaDB.
        task_id: ID tugas.
        status_baru: Status baru (Belum Dimulai, Sedang Dikerjakan, Selesai, Tertunda).
        user_id: ID pengguna yang melakukan perubahan.
        user_role: Role pengguna. Tanpa role, perubahan ditolak (aman secara default).
        user_division_id: Divisi pengguna (dipakai untuk KOORDINATOR).

    Returns:
        Jumlah baris yang terpengaruh (0 bila tugas tidak ditemukan).

    Raises:
        ValueError: status baru tidak valid.
        PermissionError: pengguna tidak berwenang mengubah tugas ini.
    """
    valid, pesan = validasi_status_tugas(status_baru)
    if not valid:
        raise ValueError(pesan)

    tugas = ambil_task_theo_id(koneksi, task_id)
    if tugas is None:
        return 0
    if not _boleh_ubah_status(user_role, user_id, user_division_id, tugas):
        raise PermissionError("Tidak berwenang mengubah status tugas ini.")

    rows = ubah_task(koneksi, task_id, status=status_baru)

    if rows > 0:
        # Riwayat ke database + satu baris ke logs/app.log (FR-03, PP-032)
        catat_perubahan(koneksi, task_id, user_id, f"Status diubah menjadi {status_baru}")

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
