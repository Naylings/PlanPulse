"""Menu utama dan navigasi untuk PlanPulse CLI."""

from __future__ import annotations

from collections.abc import Callable


def tampilkan_menu(daftar_opsi: list[str], judul: str = "Menu") -> None:
    """Tampilkan menu dengan daftar opsi.

    Args:
        daftar_opsi: List teks opsi menu (tanpa nomor).
        judul: Judul ditampilkan di atas menu.
    """
    print(f"\n{judul}")
    print("-" * len(judul))
    for i, opsi in enumerate(daftar_opsi, start=1):
        print(f"{i}. {opsi}")
    print("0. Keluar")


def dapatkan_pilihan(max_pilihan: int) -> int:
    """Minta input pilihan pengguna dan validasi angka.

    Args:
        max_pilihan: Nomor opsi maksimal yang valid (0 untuk keluar).

    Returns:
        Nomor pilihan yang valid dalam rentang 0 hingga max_pilihan.
    """
    while True:
        raw = input("Pilih menu: ").strip()
        try:
            pilihan = int(raw)
        except ValueError:
            input("Input tidak valid. Tekan Enter untuk melanjutkan...")
            continue

        if 0 <= pilihan <= max_pilihan:
            return pilihan
        print(f"Pilihan harus antara 0 dan {max_pilihan}.")


def menu_ulang(
    ulang: Callable[[], None],
    max_pilihan: int = 1,
    pesan_keluar: str = "Keluar",
) -> None:
    """Jalankan function dalam loop sampai pengguna memilih keluar.

    Args:
        ulang: Function yang dipanggil setiap iterasi.
        max_pilihan: Batas atas pilihan yang valid pada tiap iterasi.
        pesan_keluar: Pesan yang ditampilkan saat keluar.
    """
    while True:
        ulang()
        pilihan = dapatkan_pilihan(max_pilihan)
        if pilihan == 0:
            print(pesan_keluar)
            break