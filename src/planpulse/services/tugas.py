"""Tugas SOP and PIC module (Processes 2.2, 2.3) for PlanPulse Version 1 (MF).

Provides functions for creating tasks, updating tasks, checklists, and attachments,
referencing DFD Processes 2.2 (Manage Tasks & PIC) and 2.3 (Display Task List).
"""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from planpulse.config import ATTACHMENTS_DIR, STATUS_TUGAS
from planpulse.repositories.task_repo import (
    ambil_attachment_theo_id,
    ambil_attachment_theo_task,
    ambil_checklist_theo_task,
    ambil_semua_tasks,
    ambil_task_pic_theo_id,
    ambil_task_theo_id,
    ambil_tasks_theo_divisi,
    ambil_tasks_theo_event,
    ambil_tasks_theo_pic,
    hapus_attachment,
    hapus_task,
    tambah_attachment,
    tambah_task,
    ubah_task,
)
from planpulse.repositories.task_repo import (
    tambah_checklist as repo_tambah_checklist,
)
from planpulse.repositories.task_repo import (
    ubah_checklist as repo_ubah_checklist,
)
from planpulse.repositories.user_repo import ambil_status_aktif_user
from planpulse.services.audit import catat_perubahan
from planpulse.services.auth import ambil_hak_akses, periksa_hak_akses
from planpulse.utils.file_handler import salin_lampiran
from planpulse.utils.validators import (
    validasi_bukan_kosong,
    validasi_prioritas,
    validasi_status_tugas,
    validasi_tanggal_YYYY_MM_DD,
)


def _pastikan_hak_kelola_tugas(
    koneksi,
    actor_role: str | None,
    actor_division_id: str | None = None,
    division_id: str | None = None,
    task_id: str | None = None,
) -> None:
    """Pastikan aktor berwenang mengelola tugas (dan berada dalam divisi sendiri untuk KOORDINATOR)."""
    if actor_role is None:
        return
    periksa_hak_akses(
        koneksi,
        actor_role,
        "kelola_tugas",
        "[GAGAL] Tidak berwenang mengelola tugas.",
    )
    if actor_role == "KOORDINATOR":
        if task_id is not None:
            tugas_row = ambil_task_theo_id(koneksi, task_id)
            if isinstance(tugas_row, tuple) and len(tugas_row) > 4:
                div_tugas = str(tugas_row[4])
                if not actor_division_id or div_tugas != str(actor_division_id):
                    raise PermissionError(
                        "[GAGAL] Koordinator hanya dapat mengelola tugas di divisinya sendiri."
                    )
        if division_id is not None and (
            not actor_division_id or str(division_id) != str(actor_division_id)
        ):
            raise PermissionError(
                "[GAGAL] Koordinator hanya dapat mengelola tugas di divisinya sendiri."
            )


def buat_tugas(
    koneksi,
    task_id: str,
    nama: str,
    deskripsi: str,
    event_id: str,
    division_id: str,
    pic_id: int,
    deadline,
    prioritas: str,
    status: str = STATUS_TUGAS[0],
    actor_role: str | None = None,
    actor_division_id: str | None = None,
    actor_id: int | None = None,
) -> int:
    """Buat tugas SOP baru dengan validasi PIC aktif."""

    _pastikan_hak_kelola_tugas(
        koneksi,
        actor_role,
        actor_division_id=actor_division_id,
        division_id=division_id,
    )

    for nilai, field in (
        (task_id, "task_id"),
        (nama, "nama tugas"),
        (event_id, "event_id"),
        (division_id, "division_id"),
    ):
        valid, pesan = validasi_bukan_kosong(nilai, field)
        if not valid:
            raise ValueError(pesan)

    deskripsi = deskripsi or ""

    valid, pesan = validasi_prioritas(prioritas)
    if not valid:
        raise ValueError(pesan)

    valid, pesan = validasi_status_tugas(status)
    if not valid:
        raise ValueError(pesan)

    valid, pesan = validasi_tanggal_YYYY_MM_DD(
        str(deadline), "deadline"
    )
    if not valid or deadline is None:
        raise ValueError(pesan or "Deadline wajib diisi.")

    pic = ambil_status_aktif_user(koneksi, pic_id)

    if not pic:
        raise ValueError("PIC tidak ditemukan.")

    if pic[0] != "PIC" or not bool(pic[1]):
        raise ValueError("PIC harus pengguna aktif dengan role PIC.")

    rows = tambah_task(
        koneksi,
        task_id,
        nama,
        deskripsi,
        event_id,
        division_id,
        pic_id,
        deadline,
        prioritas,
        status,
    )

    if rows > 0 and actor_id is not None:
        catat_perubahan(
            koneksi, task_id, actor_id,
            f"Membuat tugas {task_id}: {nama}"
        )

    return rows


def ubah_tugas(
    koneksi,
    task_id: str,
    nama: str | None = None,
    deskripsi: str | None = None,
    prioritas: str | None = None,
    status: str | None = None,
    actor_role: str | None = None,
    actor_division_id: str | None = None,
    event_id: str | None = None,
    division_id: str | None = None,
    pic_id: int | None = None,
    deadline=None,
    actor_id: int | None = None,
) -> int:
    """Update data tugas SOP."""

    _pastikan_hak_kelola_tugas(
        koneksi,
        actor_role,
        actor_division_id=actor_division_id,
        division_id=division_id,
        task_id=task_id,
    )

    if nama is not None:
        valid, pesan = validasi_bukan_kosong(nama, "nama tugas")
        if not valid:
            raise ValueError(pesan)

    if deskripsi is not None:
        valid, pesan = validasi_bukan_kosong(deskripsi, "deskripsi")
        if not valid:
            raise ValueError(pesan)

    if event_id is not None:
        valid, pesan = validasi_bukan_kosong(event_id, "event_id")
        if not valid:
            raise ValueError(pesan)

    if division_id is not None:
        valid, pesan = validasi_bukan_kosong(division_id, "division_id")
        if not valid:
            raise ValueError(pesan)

    if prioritas is not None:
        valid, pesan = validasi_prioritas(prioritas)
        if not valid:
            raise ValueError(pesan)

    if status is not None:
        valid, pesan = validasi_status_tugas(status)
        if not valid:
            raise ValueError(pesan)

    if deadline is not None:
        valid, pesan = validasi_tanggal_YYYY_MM_DD(
            str(deadline), "deadline"
        )
        if not valid:
            raise ValueError(pesan)

    if pic_id is not None:
        pic = ambil_status_aktif_user(koneksi, pic_id)
        if not pic or pic[0] != "PIC" or not bool(pic[1]):
            raise ValueError("PIC harus pengguna aktif dengan role PIC.")

    rows = ubah_task(
        koneksi,
        task_id,
        nama,
        deskripsi,
        prioritas,
        status,
        event_id,
        division_id,
        pic_id,
        deadline,
    )

    if rows > 0 and actor_id is not None:
        catat_perubahan(
            koneksi, task_id, actor_id,
            f"Mengubah data tugas {task_id}"
        )

    return rows



def hapus_tugas(
    koneksi,
    task_id: str,
    actor_role: str | None = None,
    actor_division_id: str | None = None,
    actor_id: int | None = None,
) -> int:
    """Hapus tugas berdasarkan ID."""
    _pastikan_hak_kelola_tugas(
        koneksi,
        actor_role,
        actor_division_id=actor_division_id,
        task_id=task_id,
    )
    rows = hapus_task(koneksi, task_id)
    if rows > 0 and actor_id is not None:
        # Gunakan task_id=None karena baris tugas sudah dihapus (menjaga log audit tetap utuh)
        catat_perubahan(koneksi, None, actor_id, f"Menghapus tugas {task_id}")
    return rows

def detail_tugas(koneksi, task_id: str) -> tuple | None:
    """Ambil detail lengkap satu tugas."""
    return ambil_task_theo_id(koneksi, task_id)


def detail_tugas_pic(koneksi, task_id: str, pic_id: int) -> tuple | None:
    """Detail tugas hanya dapat dilihat PIC pemilik tugas."""
    return ambil_task_pic_theo_id(koneksi, task_id, pic_id)


def daftar_semua_tugas(koneksi) -> list[tuple]:
    """Ambil semua tugas."""
    return ambil_semua_tasks(koneksi)


def daftar_tugas_event(koneksi, event_id: str) -> list[tuple]:
    """Daftar tugas untuk event tertentu."""
    return ambil_tasks_theo_event(koneksi, event_id)


def daftar_tugas_pic(koneksi, pic_id: int) -> list[tuple]:
    """Daftar tugas milik PIC tertentu.

    Hanya menampilkan tugas milik PIC ini.

    Args:
        koneksi: Instance KoneksiMariaDB.
        pic_id: ID PIC.

    Returns:
        List of tuples tugas milik PIC.
    """
    return ambil_tasks_theo_pic(koneksi, pic_id)


def daftar_tugas_divisi(koneksi, division_id: str) -> list[tuple]:
    """Daftar tugas divisi tertentu.

    Hanya menampilkan tugas di divisinya.

    Args:
        koneksi: Instance KoneksiMariaDB.
        division_id: ID divisi.

    Returns:
        List of tuples tugas divisi.
    """
    return ambil_tasks_theo_divisi(koneksi, division_id)


def daftar_checklist(koneksi, task_id: str) -> list[tuple]:
    """Ambil daftar checklist untuk tugas tertentu."""
    return ambil_checklist_theo_task(koneksi, task_id)

def hitung_persentase_checklist(koneksi, task_id: str) -> int:
    """Hitung persentase checklist yang sudah selesai."""
    checklist = daftar_checklist(koneksi, task_id)

    if not checklist:
        return 0

    jumlah_selesai = sum(1 for item in checklist if bool(item[2]))
    return round((jumlah_selesai / len(checklist)) * 100)


def tambah_checklist(
    koneksi,
    task_id: str,
    item: str,
    selesai: bool = False,
    actor_role: str | None = None,
    actor_division_id: str | None = None,
    actor_id: int | None = None,
) -> int:
    """Tambah item checklist ke tugas.

    Hanya KOORDINATOR atau PM yang boleh menambah checklist.
    """
    if not isinstance(item, str) or not item.strip():
        raise ValueError("Item checklist tidak boleh kosong.")
    _pastikan_hak_kelola_tugas(
        koneksi,
        actor_role,
        actor_division_id=actor_division_id,
        task_id=task_id,
    )
    rows = repo_tambah_checklist(koneksi, task_id, item, selesai)
    if rows > 0 and actor_id is not None:
        catat_perubahan(koneksi, task_id, actor_id, f"Menambah checklist: {item}")
    return rows


def ubah_checklist(
    koneksi,
    task_id: str | int | None,
    checklist_id: int,
    selesai: bool,
    actor_role: str | None = None,
    actor_id: int | None = None,
) -> int:
    """Update status checklist item (hanya role dengan update_status atau kelola_tugas)."""
    if actor_role is not None:
        perms = ambil_hak_akses(actor_role, koneksi)
        if not (perms.get("update_status", False) or perms.get("kelola_tugas", False)):
            raise PermissionError("[GAGAL] Tidak berwenang mengubah checklist tugas.")
    rows = repo_ubah_checklist(koneksi, checklist_id, selesai)
    if rows > 0 and actor_id is not None:
        status_teks = "selesai" if selesai else "belum selesai"
        catat_perubahan(
            koneksi,
            task_id,
            actor_id,
            f"Mengubah checklist #{checklist_id} menjadi {status_teks}",
        )
    return rows


def daftar_lampiran(koneksi, task_id: str) -> list[tuple]:
    """Ambil daftar lampiran untuk tugas tertentu."""
    return ambil_attachment_theo_task(koneksi, task_id)

def buka_lampiran(koneksi, attachment_id: int) -> bytes:
    """Buka kembali file lampiran berdasarkan ID."""
    lampiran = ambil_attachment_theo_id(koneksi, attachment_id)

    if not lampiran:
        raise FileNotFoundError(
            f"Lampiran dengan ID {attachment_id} tidak ditemukan."
        )

    path = Path(lampiran[3])

    if not path.is_file():
        raise FileNotFoundError(
            f"File lampiran '{lampiran[2]}' tidak ditemukan di penyimpanan."
        )

    with open(path, "rb") as file:
        return file.read()

def tambah_lampiran(
    koneksi,
    task_id: str,
    nama_file: str,
    path: str,
    diunggah_oleh: int,
    actor_role: str | None = None,
    actor_division_id: str | None = None,
) -> int:
    """Salin berkas lampiran ke folder ATTACHMENTS_DIR lalu simpan metadata ke database."""
    _pastikan_hak_kelola_tugas(
        koneksi,
        actor_role,
        actor_division_id=actor_division_id,
        task_id=task_id,
    )
    sumber = Path(path)
    if not sumber.is_file():
        raise FileNotFoundError(f"File lampiran tidak ditemukan: {path}")

    folder_tujuan = Path(ATTACHMENTS_DIR)
    folder_tujuan.mkdir(parents=True, exist_ok=True)
    nama_aman = Path(nama_file).name or sumber.name
    tujuan = folder_tujuan / f"{task_id}_{uuid4().hex[:8]}_{nama_aman}"
    if not salin_lampiran(str(sumber), str(tujuan)):
        raise OSError(f"Gagal menyalin file lampiran ke: {tujuan}")

    rows = tambah_attachment(
        koneksi, task_id, nama_aman, str(tujuan), diunggah_oleh
    )
    if rows > 0:
        catat_perubahan(
            koneksi, task_id, diunggah_oleh, f"Menambah lampiran: {nama_aman}"
        )
    return rows


def hapus_lampiran(
    koneksi,
    attachment_id: int,
    actor_role: str | None = None,
    actor_id: int | None = None,
) -> int:
    """Hapus lampiran tugas."""
    _pastikan_hak_kelola_tugas(koneksi, actor_role)
    rows = hapus_attachment(koneksi, attachment_id)
    if rows > 0 and actor_id is not None:
        catat_perubahan(
            koneksi, None, actor_id, f"Menghapus lampiran #{attachment_id}"
        )
    return rows


def cek_permission_tugas(koneksi, role: str, user_id: int | None = None) -> bool:
    """Cek apakah role boleh mengelola tugas."""
    _ = user_id
    return bool(ambil_hak_akses(role, koneksi).get("kelola_tugas", False))
