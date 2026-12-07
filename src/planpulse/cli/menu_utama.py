"""Menu utama dan alur login PlanPulse CLI (Proses 1.1 & router role)."""

from __future__ import annotations

from src.planpulse.cli.menu_admin import jalankan_menu_admin
from src.planpulse.cli.menu_it import jalankan_menu_it
from src.planpulse.cli.menu_koordinator import jalankan_menu_koordinator
from src.planpulse.cli.menu_pic import jalankan_menu_pic
from src.planpulse.cli.menu_pm import jalankan_menu_pm
from src.planpulse.cli.tampilan import (
    cetak_gagal,
    cetak_menu,
    minta_pilihan,
    minta_teks,
    tampilkan_notifikasi_login,
)
from src.planpulse.repositories.koneksi import KoneksiMariaDB, load_config
from src.planpulse.services.auth import login


def _proses_login(koneksi: KoneksiMariaDB) -> dict | None:
    """Jalankan loop login dengan batas maksimal 3 kali percobaan (PP-021)."""
    percobaan = 0
    maks_percobaan = 3

    while percobaan < maks_percobaan:
        email = minta_teks("Email: ")
        password = minta_teks("Password: ")
        user, pesan = login(koneksi, email, password)
        if user is not None:
            # Pesan dari auth.login sudah diawali [OK]
            print(f"{pesan} sebagai {user['nama']} ({user['role']})")
            return user

        percobaan += 1
        sisa = maks_percobaan - percobaan
        print(pesan)
        if sisa > 0:
            print(f"Sisa percobaan login: {sisa}")

    cetak_gagal("Batas percobaan login (3x) terlampaui. Kembali ke menu awal.")
    return None


def _arahkan_menu_role(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Arahkan pengguna ke menu CLI sesuai role akunnya."""
    role = str(user.get("role", ""))

    # Tampilkan ringkasan notifikasi belum dibaca segera setelah login (FR-08)
    tampilkan_notifikasi_login(koneksi, user)

    if role == "PM":
        jalankan_menu_pm(koneksi, user)
    elif role == "KOORDINATOR":
        jalankan_menu_koordinator(koneksi, user)
    elif role == "PIC":
        jalankan_menu_pic(koneksi, user)
    elif role == "ADMIN":
        jalankan_menu_admin(koneksi, user)
    elif role == "IT":
        jalankan_menu_it(koneksi, user)
    else:
        cetak_gagal(f"Role '{role}' belum memiliki menu yang terdaftar.")


def jalankan_aplikasi() -> None:
    """Titik mulai interaktif PlanPulse CLI dari login hingga keluar."""
    # Muat konfigurasi database dari file .env bila ada
    config = load_config()
    koneksi = KoneksiMariaDB(config)

    if not koneksi.sambungkan():
        cetak_gagal(
            "Tidak dapat terhubung ke MariaDB. Periksa konfigurasi .env dan pastikan server database aktif."
        )
        return

    try:
        while True:
            cetak_menu(["Login"], "PLANPULSE", label_keluar="Keluar")
            pilih = minta_pilihan(1)

            if pilih == 0:
                print("Terima kasih telah menggunakan PlanPulse.")
                break
            elif pilih == 1:
                user = _proses_login(koneksi)
                if user is not None:
                    _arahkan_menu_role(koneksi, user)
    finally:
        # Pastikan koneksi database selalu ditutup rapi saat aplikasi berhenti
        koneksi.tutup_koneksi()
