"""Menu CLI untuk PIC / Staff Divisi."""

from __future__ import annotations

from planpulse.cli.tampilan import (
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
    saring_opsi_menu,
    tampilkan_detail_tugas,
)
from planpulse.repositories.koneksi import KoneksiMariaDB
from planpulse.services import status_kendala, tugas


def _ambil_detail_tugas(koneksi: KoneksiMariaDB, task_id: str) -> tuple | None:
    """Ambil satu baris data tugas berdasarkan task_id."""
    rows = koneksi.select(
        "SELECT task_id, nama, deskripsi, event_id, division_id, pic_id, "
        "deadline, prioritas, status FROM tasks WHERE task_id = ? LIMIT 1",
        (task_id,),
    )
    return rows[0] if rows else None


def _ekstrak_user_id(user: dict[str, object]) -> int | None:
    """Ambil dan konversi user_id dari dictionary sesi pengguna."""
    raw_id = user.get("user_id")
    if raw_id is None:
        cetak_gagal("Data pengguna tidak valid (user_id tidak ditemukan).")
        return None
    try:
        return int(str(raw_id))
    except ValueError:
        cetak_gagal("Format user_id tidak valid.")
        return None


def _alur_tugas_saya(koneksi: KoneksiMariaDB, user: dict[str, object]) -> None:
    """Tampilkan daftar tugas milik PIC dan detail satu tugas bila diminta (FR-06)."""
    user_id = _ekstrak_user_id(user)
    if user_id is None:
        return

    cetak_judul("TUGAS SAYA")
    rows = tugas.daftar_tugas_pic(koneksi, user_id)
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
        detail = _ambil_detail_tugas(koneksi, task_id)
        if detail is not None and detail[5] != user_id:
            cetak_gagal("Tidak berwenang melihat tugas milik PIC lain.")
            return
        tampilkan_detail_tugas(koneksi, task_id)


def _alur_update_checklist(koneksi: KoneksiMariaDB, user: dict[str, object]) -> None:
    """Perbarui status checklist item pada tugas milik PIC (PP-032)."""
    user_id = _ekstrak_user_id(user)
    if user_id is None:
        return

    cetak_judul("UPDATE CHECKLIST")
    task_id = minta_teks("Masukkan ID Tugas (mis. T001): ")
    detail = _ambil_detail_tugas(koneksi, task_id)
    if detail is None:
        cetak_gagal(f"Tugas {task_id} tidak ditemukan.")
        return
    if detail[5] != user_id:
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
    try:
        updated = tugas.ubah_checklist(
            koneksi,
            task_id,
            checklist_id,
            selesai,
            actor_role=str(user.get("role", "")),
            actor_id=user_id,
        )
        if updated > 0:
            cetak_ok(f"Checklist {checklist_id} berhasil diperbarui.")
        else:
            cetak_gagal("Checklist ID tidak ditemukan.")
    except PermissionError as e:
        cetak_gagal(str(e))


def _alur_lapor_kendala(koneksi: KoneksiMariaDB, user: dict[str, object]) -> None:
    """Catat kendala baru dan kirim notifikasi ke koordinator divisi (FR-09)."""
    user_id = _ekstrak_user_id(user)
    if user_id is None:
        return

    cetak_judul("LAPOR KENDALA")
    task_id = minta_teks("Masukkan ID Tugas terkait (mis. T001): ")
    detail = _ambil_detail_tugas(koneksi, task_id)
    if detail is None:
        cetak_gagal(f"Tugas {task_id} tidak ditemukan.")
        return

    deskripsi = minta_teks("Jelaskan kendala yang dialami: ")
    urgensi = pilih_urgensi()
    try:
        rows = status_kendala.catat_kendala(
            koneksi,
            task_id=task_id,
            pelapor_id=user_id,
            deskripsi=deskripsi,
            urgensi=urgensi,
            actor_role=str(user.get("role", "")),
        )
        if rows > 0:
            cetak_ok("Kendala berhasil dilaporkan dan notifikasi dikirim ke koordinator.")
        else:
            cetak_gagal("Gagal menyimpan laporan kendala.")
    except (ValueError, PermissionError) as e:
        cetak_gagal(str(e))


def jalankan_menu_pic(koneksi: KoneksiMariaDB, user: dict[str, object]) -> None:
    """Jalankan loop menu utama untuk peran PIC / Staff Divisi."""
    daftar_opsi: list[tuple[str, str | None, str]] = [
        ("Tugas Saya", None, "tugas_saya"),
        ("Update Status", "update_status", "update_status"),
        ("Update Checklist", "update_status", "update_checklist"),
        ("Lapor Kendala", "update_status", "lapor_kendala"),
        ("Notifikasi", None, "notifikasi"),
    ]
    nama_user = str(user.get("nama", "PIC"))

    while True:
        opsi_aktif = saring_opsi_menu(user, daftar_opsi)
        cetak_menu([item[0] for item in opsi_aktif], f"MENU PIC — {nama_user}")
        pilih = minta_pilihan(len(opsi_aktif))

        if pilih == 0:
            print("Logout berhasil.")
            break
        aksi = opsi_aktif[pilih - 1][2]
        if aksi == "tugas_saya":
            _alur_tugas_saya(koneksi, user)
        elif aksi == "update_status":
            alur_update_status_tugas(koneksi, user)
        elif aksi == "update_checklist":
            _alur_update_checklist(koneksi, user)
        elif aksi == "lapor_kendala":
            _alur_lapor_kendala(koneksi, user)
        elif aksi == "notifikasi":
            alur_notifikasi(koneksi, user)