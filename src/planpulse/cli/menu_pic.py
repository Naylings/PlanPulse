"""Menu CLI untuk PIC / Staff Divisi."""

from __future__ import annotations

from src.planpulse.cli.tampilan import (
    alur_notifikasi,
    alur_update_status_tugas,
    cetak_gagal,
    cetak_judul,
    cetak_menu,
    cetak_ok,
    cetak_tabel,
    konfirmasi,
    minta_angka,
    minta_pilihan,
    minta_teks,
    pilih_urgensi,
    tampilkan_detail_tugas,
)
from src.planpulse.repositories.koneksi import KoneksiMariaDB
from src.planpulse.services import status_kendala, tugas


def _alur_tugas_saya(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Tampilkan daftar tugas milik PIC dan detail satu tugas bila diminta (FR-06)."""
    cetak_judul("TUGAS SAYA")
    rows = tugas.daftar_tugas_pic(koneksi, int(user["user_id"]))
    tampilan_rows = [
        (r[0], r[1], r[3], r[9] or r[4], r[5], r[6], r[7]) for r in rows
    ]
    cetak_tabel(
        ["ID", "Nama", "Event", "Divisi", "Deadline", "Prioritas", "Status"],
        tampilan_rows,
    )
    if not rows:
        return

    task_id = minta_teks(
        "Masukkan ID Tugas untuk melihat detail/checklist (Enter untuk kembali): ",
        wajib=False,
    )
    if task_id:
        detail = tugas.detail_tugas(koneksi, task_id)
        if detail is not None and detail[5] != int(user["user_id"]):
            cetak_gagal("Tidak berwenang melihat tugas milik PIC lain.")
            return
        tampilkan_detail_tugas(koneksi, task_id)


def _alur_update_checklist(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Perbarui status checklist item pada tugas milik PIC (PP-032)."""
    cetak_judul("UPDATE CHECKLIST")
    task_id = minta_teks("Masukkan ID Tugas (mis. T001): ")
    detail = tugas.detail_tugas(koneksi, task_id)
    if detail is None:
        cetak_gagal(f"Tugas {task_id} tidak ditemukan.")
        return
    if detail[5] != int(user["user_id"]):
        cetak_gagal("PIC hanya boleh memperbarui checklist pada tugas miliknya.")
        return

    items = tugas.daftar_checklist(koneksi, task_id)
    if not items:
        print("Belum ada item checklist pada tugas ini.")
        return

    cetak_tabel(
        ["Checklist ID", "Item", "Status"],
        [(c[0], c[1], "Selesai" if c[2] else "Belum") for c in items],
    )
    checklist_id = minta_angka("Masukkan Checklist ID yang diperbarui: ")
    if checklist_id is None:
        return
    selesai = konfirmasi("Tandai sebagai selesai?")
    updated = tugas.ubah_checklist(
        koneksi,
        task_id,
        checklist_id,
        selesai,
        actor_id=int(user["user_id"]),
    )
    if updated > 0:
        cetak_ok(f"Checklist {checklist_id} berhasil diperbarui.")
    else:
        cetak_gagal("Checklist ID tidak ditemukan.")


def _alur_lapor_kendala(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Catat kendala baru dan kirim notifikasi ke koordinator divisi (FR-09)."""
    cetak_judul("LAPOR KENDALA")
    task_id = minta_teks("Masukkan ID Tugas terkait (mis. T001): ")
    detail = tugas.detail_tugas(koneksi, task_id)
    if detail is None:
        cetak_gagal(f"Tugas {task_id} tidak ditemukan.")
        return

    deskripsi = minta_teks("Jelaskan kendala yang dialami: ")
    urgensi = pilih_urgensi()
    try:
        rows = status_kendala.catat_kendala(
            koneksi,
            task_id=task_id,
            pelapor_id=int(user["user_id"]),
            deskripsi=deskripsi,
            urgensi=urgensi,
        )
        if rows > 0:
            cetak_ok("Kendala berhasil dilaporkan dan notifikasi dikirim ke koordinator.")
        else:
            cetak_gagal("Gagal menyimpan laporan kendala.")
    except ValueError as e:
        cetak_gagal(str(e))


def jalankan_menu_pic(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Jalankan loop menu utama untuk peran PIC / Staff Divisi."""
    opsi = [
        "Tugas Saya",
        "Update Status",
        "Update Checklist",
        "Lapor Kendala",
        "Notifikasi",
    ]

    while True:
        cetak_menu(opsi, f"MENU PIC — {user['nama']}")
        pilih = minta_pilihan(len(opsi))

        if pilih == 0:
            print("Logout berhasil.")
            break
        elif pilih == 1:
            _alur_tugas_saya(koneksi, user)
        elif pilih == 2:
            alur_update_status_tugas(koneksi, user)
        elif pilih == 3:
            _alur_update_checklist(koneksi, user)
        elif pilih == 4:
            _alur_lapor_kendala(koneksi, user)
        elif pilih == 5:
            alur_notifikasi(koneksi, user)
