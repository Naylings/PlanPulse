"""Menu CLI untuk Admin / Tim Dokumentasi (hanya baca untuk tugas)."""

from __future__ import annotations

from planpulse.cli.tampilan import (
    alur_laporan,
    cetak_gagal,
    cetak_judul,
    cetak_menu,
    cetak_ok,
    cetak_tabel,
    minta_pilihan,
    minta_teks,
    saring_opsi_menu,
)
from planpulse.repositories.koneksi import KoneksiMariaDB
from planpulse.services import laporan, monitoring, tugas


def _alur_bukti_dan_riwayat(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Tampilkan status tugas, bukti lampiran, dan riwayat penyelesaian secara read-only (FR-11)."""
    actor_role = str(user.get("role", ""))
    while True:
        cetak_menu(
            [
                "Lihat Bukti Penyelesaian (Lampiran)",
                "Lihat Riwayat Perubahan Tugas",
                "Lihat Status Tugas (Hanya Baca)",
            ],
            "BUKTI & RIWAYAT PENYELESAIAN",
            label_keluar="Kembali",
        )
        pilih = minta_pilihan(3)
        if pilih == 0:
            return

        if pilih == 3:
            cetak_judul("STATUS TUGAS (HANYA BACA)")
            rows = tugas.daftar_semua_tugas(koneksi)
            tampilan_rows = [
                (r[0], r[1], r[3], r[10] or r[4], r[6], r[8]) for r in rows
            ]
            cetak_tabel(
                ["Task ID", "Nama Tugas", "Event", "Divisi", "Deadline", "Status"],
                tampilan_rows,
            )
            continue

        task_id = minta_teks("Filter Task ID (kosongkan untuk semua): ", wajib=False) or None
        try:
            if pilih == 1:
                cetak_judul("DAFTAR BUKTI PENYELESAIAN")
                rows = laporan.tampilkan_bukti(
                    koneksi, task_id=task_id, actor_role=actor_role
                )
                cetak_tabel(
                    ["ID", "Task ID", "Nama Tugas", "File", "Path", "Pengunggah", "Waktu"],
                    rows,
                )
            elif pilih == 2:
                cetak_judul("RIWAYAT PERUBAHAN")
                rows = laporan.tampilkan_riwayat(
                    koneksi, task_id=task_id, actor_role=actor_role
                )
                if task_id is None:
                    cetak_tabel(["History ID", "Pengguna", "Tugas", "Perubahan", "Waktu"], rows)
                else:
                    cetak_tabel(["History ID", "Pengguna", "Perubahan", "Waktu"], rows)
        except PermissionError as e:
            cetak_gagal(str(e))


def jalankan_menu_admin(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Jalankan loop menu utama untuk peran Admin / Tim Dokumentasi (NFR-SE-02)."""
    daftar_opsi: list[tuple[str, str | None, str]] = [
        ("Progres", None, "progres"),
        ("Bukti & Riwayat Penyelesaian", "audit_trail", "bukti_riwayat"),
        ("Laporan", "laporan", "laporan"),
    ]

    while True:
        opsi_aktif = saring_opsi_menu(user, daftar_opsi)
        cetak_menu([item[0] for item in opsi_aktif], f"MENU ADMIN — {user['nama']}")
        pilih = minta_pilihan(len(opsi_aktif))

        if pilih == 0:
            cetak_ok("Logout berhasil.")
            break
        aksi = opsi_aktif[pilih - 1][2]
        if aksi == "progres":
            # Admin hanya membaca ringkasan progres tanpa mengubah data tugas
            monitoring.tampilkan_dashboard(koneksi)
        elif aksi == "bukti_riwayat":
            _alur_bukti_dan_riwayat(koneksi, user)
        elif aksi == "laporan":
            alur_laporan(koneksi, user)
