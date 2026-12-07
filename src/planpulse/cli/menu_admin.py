"""Menu CLI untuk Admin / Tim Dokumentasi (hanya baca untuk tugas)."""

from __future__ import annotations

from src.planpulse.cli.tampilan import (
    alur_laporan,
    cetak_judul,
    cetak_menu,
    cetak_tabel,
    minta_pilihan,
    minta_teks,
)
from src.planpulse.repositories.koneksi import KoneksiMariaDB
from src.planpulse.services import laporan, monitoring


def _alur_bukti_dan_riwayat(koneksi: KoneksiMariaDB) -> None:
    """Tampilkan bukti lampiran dan riwayat penyelesaian secara read-only (FR-11)."""
    while True:
        cetak_menu(
            [
                "Lihat Bukti Penyelesaian (Lampiran)",
                "Lihat Riwayat Perubahan Tugas",
            ],
            "BUKTI & RIWAYAT PENYELESAIAN",
            label_keluar="Kembali",
        )
        pilih = minta_pilihan(2)
        if pilih == 0:
            return

        task_id = minta_teks("Filter Task ID (kosongkan untuk semua): ", wajib=False) or None
        if pilih == 1:
            cetak_judul("DAFTAR BUKTI PENYELESAIAN")
            rows = laporan.tampilkan_bukti(koneksi, task_id=task_id)
            cetak_tabel(
                ["ID", "Task ID", "Nama Tugas", "File", "Path", "Pengunggah", "Waktu"],
                rows,
            )
        elif pilih == 2:
            cetak_judul("RIWAYAT PERUBAHAN")
            rows = laporan.tampilkan_riwayat(koneksi, task_id=task_id)
            if task_id is None:
                cetak_tabel(["History ID", "Pengguna", "Tugas", "Perubahan", "Waktu"], rows)
            else:
                cetak_tabel(["History ID", "Pengguna", "Perubahan", "Waktu"], rows)


def jalankan_menu_admin(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Jalankan loop menu utama untuk peran Admin / Tim Dokumentasi (NFR-SE-02)."""
    opsi = [
        "Progres",
        "Bukti & Riwayat Penyelesaian",
        "Laporan",
    ]

    while True:
        cetak_menu(opsi, f"MENU ADMIN — {user['nama']}")
        pilih = minta_pilihan(len(opsi))

        if pilih == 0:
            print("Logout berhasil.")
            break
        elif pilih == 1:
            # Admin hanya membaca ringkasan progres tanpa mengubah data tugas
            monitoring.tampilkan_dashboard(koneksi)
        elif pilih == 2:
            _alur_bukti_dan_riwayat(koneksi)
        elif pilih == 3:
            alur_laporan(koneksi, user)
