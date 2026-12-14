"""Task status and Issue module (Processes 3.1, 3.2, 3.3) for PlanPulse Version 1 (MF).

Provides functions for updating task status, recording issues/problems,
and taking follow-up actions. Every data change must be recorded in the
change history per FR-03.
"""

from __future__ import annotations

from uuid import uuid4

from planpulse.config import STATUS_ESKALASI
from planpulse.repositories.division_repo import ambil_coordinator_divisi
from planpulse.repositories.issue_repo import (
    ambil_issue_theo_id,
    ambil_semua_issues,
    tambah_issue,
    ubah_issue,
)
from planpulse.repositories.notification_repo import tambah_notification
from planpulse.repositories.task_repo import ambil_task_theo_id, ubah_task
from planpulse.repositories.user_repo import ambil_pm_aktif
from planpulse.services.audit import catat_perubahan
from planpulse.services.auth import ambil_hak_akses, periksa_hak_akses
from planpulse.utils.validators import (
    validasi_bukan_kosong,
    validasi_nilai_dalam_tuple,
    validasi_status_tugas,
    validasi_urgensi,
)


def _boleh_ubah_status(
    role: str | None,
    user_id: int,
    user_division_id: str | None,
    tugas: tuple,
    koneksi=None,
) -> bool:
    """Aturan FR-07: PM semua tugas, Koordinator tugas divisinya, PIC tugas miliknya.

    ADMIN dan IT tidak pernah boleh mengubah status (NFR-SE-02).
    tugas: tuple dari ambil_task_theo_id (indeks 4 = division_id, 5 = pic_id).
    """
    if not role or not ambil_hak_akses(role, koneksi).get("update_status", False):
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
    if not _boleh_ubah_status(user_role, user_id, user_division_id, tugas, koneksi):
        raise PermissionError("Tidak berwenang mengubah status tugas ini.")

    rows = ubah_task(koneksi, task_id, status=status_baru)

    if rows > 0:
        # Riwayat ke database + satu baris ke logs/app.log (FR-03, PP-032)
        catat_perubahan(koneksi, task_id, user_id, f"Status diubah menjadi {status_baru}")

    return rows


def daftar_kendala(koneksi, division_id: str | None = None) -> list[tuple]:
    """Ambil daftar kendala, opsional dibatasi satu divisi untuk Koordinator."""
    return ambil_semua_issues(koneksi, division_id=division_id)


def catat_kendala(
    koneksi,
    task_id: str,
    pelapor_id: int,
    deskripsi: str,
    urgensi: str,
    issue_id: str | None = None,
    actor_role: str | None = None,
) -> int:
    """Catat kendala baru (FR-09), beri notifikasi ke koordinator divisi, dan catat riwayat."""
    if actor_role is not None:
        periksa_hak_akses(
            koneksi,
            actor_role,
            "update_status",
            "[GAGAL] Tidak berwenang melaporkan kendala.",
        )

    valid, pesan = validasi_bukan_kosong(deskripsi, "deskripsi kendala")
    if not valid:
        raise ValueError(pesan)

    valid, pesan = validasi_urgensi(urgensi)
    if not valid:
        raise ValueError(pesan)

    tugas = ambil_task_theo_id(koneksi, task_id)
    if tugas is None:
        raise ValueError(f"Tugas {task_id} tidak ditemukan.")

    if not issue_id:
        issue_id = f"I{uuid4().hex[:9].upper()}"

    rows = tambah_issue(
        koneksi,
        issue_id=issue_id,
        task_id=task_id,
        pelapor_id=pelapor_id,
        deskripsi=deskripsi,
        urgensi=urgensi,
    )
    if rows > 0:
        coordinator_id: int | None = None
        if isinstance(tugas, tuple) and len(tugas) > 4:
            if len(tugas) > 11 and tugas[11] is not None:
                coordinator_id = int(tugas[11])
            else:
                coordinator_id = ambil_coordinator_divisi(koneksi, str(tugas[4]))

        if coordinator_id is not None:
            tambah_notification(
                koneksi,
                user_id=coordinator_id,
                task_id=task_id,
                tipe="Kendala",
                pesan=f"Kendala baru [{urgensi}] pada {task_id}: {deskripsi}",
            )
        catat_perubahan(
            koneksi, task_id, pelapor_id, f"Melaporkan kendala {issue_id} ({urgensi})"
        )
    return rows


def tindak_lanjut(
    koneksi,
    issue_id: str,
    koordinator_id: int,
    keputusan: str,
    status_eskalasi: str = STATUS_ESKALASI[1],
    actor_role: str | None = None,
) -> int:
    """Catat tindak lanjut, eskalasi, atau keputusan PM pada kendala (FR-09)."""
    if actor_role is not None:
        periksa_hak_akses(
            koneksi,
            actor_role,
            "kelola_tugas",
            "[GAGAL] Tidak berwenang menindaklanjuti atau mengeskalasi kendala.",
        )

    valid, pesan = validasi_bukan_kosong(keputusan, "keputusan/tindak lanjut")
    if not valid:
        raise ValueError(pesan)
    valid, pesan = validasi_nilai_dalam_tuple(
        status_eskalasi, STATUS_ESKALASI, "status eskalasi"
    )
    if not valid:
        raise ValueError(pesan)

    issue = ambil_issue_theo_id(koneksi, issue_id)
    if issue is None:
        return 0

    rows = ubah_issue(
        koneksi,
        issue_id,
        status_eskalasi=status_eskalasi,
        tindak_lanjut=keputusan,
    )

    if rows > 0:
        task_id = issue[1] if isinstance(issue, tuple) and len(issue) > 1 else None
        pelapor_id = (
            int(issue[2])
            if isinstance(issue, tuple) and len(issue) > 2 and issue[2] is not None
            else None
        )
        pm_id = ambil_pm_aktif(koneksi)
        if status_eskalasi == STATUS_ESKALASI[3] and pelapor_id is not None:
            target_user_id = pelapor_id
        else:
            target_user_id = pm_id if pm_id is not None else koordinator_id

        tambah_notification(
            koneksi,
            user_id=target_user_id,
            task_id=task_id,
            tipe="Eskalasi",
            pesan=f"Issue {issue_id} [{status_eskalasi}]: {keputusan}",
        )
        catat_perubahan(
            koneksi,
            task_id,
            koordinator_id,
            f"Kendala {issue_id} -> {status_eskalasi}: {keputusan}",
        )

    return rows


def eskalasi(
    koneksi,
    issue_id: str,
    koordinator_id: int,
    alasan: str,
    actor_role: str | None = None,
) -> int:
    """Eskalasikan kendala dari Koordinator ke PM dengan status Dieskalasi (FR-09)."""
    return tindak_lanjut(
        koneksi,
        issue_id=issue_id,
        koordinator_id=koordinator_id,
        keputusan=alasan,
        status_eskalasi=STATUS_ESKALASI[2],
        actor_role=actor_role,
    )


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
