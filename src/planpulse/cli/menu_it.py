"""Menu CLI untuk Tim IT (Pengelolaan Akun, Role, dan Hak Akses)."""

from __future__ import annotations

from src.planpulse.cli.tampilan import (
    cetak_gagal,
    cetak_judul,
    cetak_menu,
    cetak_ok,
    cetak_tabel,
    konfirmasi,
    minta_angka,
    minta_pilihan,
    minta_teks,
    pilih_dari_daftar,
)
from src.planpulse.repositories.koneksi import KoneksiMariaDB
from src.planpulse.services import akun


def _tampilkan_daftar_akun(koneksi: KoneksiMariaDB) -> None:
    """Cetak daftar semua akun beserta role dan status aktifnya."""
    rows = akun.daftar_role_pengguna(koneksi)
    tampilan_rows = [
        (r[0], r[1], r[2], r[3], "Aktif" if r[4] else "Nonaktif") for r in rows
    ]
    cetak_tabel(["User ID", "Nama", "Email", "Role", "Status"], tampilan_rows)


def _alur_tambah_akun(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Tambah akun pengguna baru oleh Tim IT (FR-12)."""
    cetak_judul("TAMBAH AKUN")
    nama = minta_teks("Nama lengkap: ")
    email = minta_teks("Email: ")
    password = minta_teks("Password awal: ")
    role = pilih_dari_daftar("Pilih role", tuple(akun.tampilkan_daftar_role()))
    if role is None:
        return
    division_id = minta_teks("Division ID (kosongkan jika tidak ada): ", wajib=False) or None

    try:
        rows = akun.tambah_akun(
            koneksi,
            nama=nama,
            email=email,
            password=password,
            role=role,
            division_id=division_id,
            actor_id=int(user["user_id"]),
            actor_role=str(user["role"]),
        )
        if rows > 0:
            cetak_ok(f"Akun {email} dengan role {role} berhasil dibuat.")
        else:
            cetak_gagal("Gagal membuat akun.")
    except (ValueError, PermissionError) as e:
        cetak_gagal(str(e))


def _alur_ubah_akun(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Ubah data akun pengguna yang sudah terdaftar."""
    cetak_judul("UBAH AKUN")
    _tampilkan_daftar_akun(koneksi)
    user_id = minta_angka("Masukkan User ID yang akan diubah: ")
    if user_id is None:
        return

    nama = minta_teks("Nama baru (Enter jika tidak diubah): ", wajib=False) or None
    email = minta_teks("Email baru (Enter jika tidak diubah): ", wajib=False) or None
    password = minta_teks("Password baru (Enter jika tidak diubah): ", wajib=False) or None
    role = pilih_dari_daftar(
        "Role baru (opsional)", tuple(akun.tampilkan_daftar_role()), opsional=True
    )
    division_id = (
        minta_teks("Division ID baru (Enter jika tidak diubah): ", wajib=False) or None
    )
    status_raw = (
        minta_teks("Aktifkan akun? (y/n, Enter jika tidak diubah): ", wajib=False)
        .lower()
    )
    aktif: bool | None = None
    if status_raw == "y":
        aktif = True
    elif status_raw == "n":
        aktif = False

    try:
        rows = akun.ubah_akun(
            koneksi,
            user_id=user_id,
            nama=nama,
            email=email,
            password=password,
            role=role,
            division_id=division_id,
            aktif=aktif,
            actor_id=int(user["user_id"]),
            actor_role=str(user["role"]),
        )
        if rows > 0:
            cetak_ok(f"Data akun user_id={user_id} berhasil diperbarui.")
        else:
            cetak_gagal("Akun tidak ditemukan atau tidak ada perubahan.")
    except (ValueError, PermissionError) as e:
        cetak_gagal(str(e))


def _alur_ubah_role(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Ubah role pengguna dan tampilkan ringkasan hak akses role tersebut."""
    cetak_judul("UBAH ROLE & HAK AKSES")
    _tampilkan_daftar_akun(koneksi)

    # Tampilkan ringkasan hak akses per role agar Tim IT mudah memeriksa matriks
    print("\nRingkasan hak akses per role:")
    for r in akun.tampilkan_daftar_role():
        perms = [k for k, v in akun.get_role_permissions(r).items() if v]
        print(f"  {r:<12}: {', '.join(perms) if perms else '-'}")

    user_id = minta_angka("\nMasukkan User ID yang diubah rolenya (Enter untuk batal): ", opsional=True)
    if user_id is None:
        return
    role_baru = pilih_dari_daftar("Pilih role baru", tuple(akun.tampilkan_daftar_role()))
    if role_baru is None:
        return

    try:
        rows = akun.ubah_role_dan_permission(
            koneksi,
            user_id=user_id,
            role_baru=role_baru,
            actor_id=int(user["user_id"]),
            actor_role=str(user["role"]),
        )
        if rows > 0:
            cetak_ok(f"Role user_id={user_id} diubah menjadi {role_baru}.")
        else:
            cetak_gagal("User ID tidak ditemukan.")
    except (ValueError, PermissionError) as e:
        cetak_gagal(str(e))


def _alur_nonaktifkan_akun(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Nonaktifkan akun tanpa menghapus data historis dari database."""
    cetak_judul("NONAKTIFKAN AKUN")
    _tampilkan_daftar_akun(koneksi)
    user_id = minta_angka("Masukkan User ID yang akan dinonaktifkan: ")
    if user_id is None:
        return

    if not konfirmasi(f"Yakin menonaktifkan akun user_id={user_id}?"):
        print("Aksi dibatalkan.")
        return

    try:
        rows = akun.nonaktifkan_akun(
            koneksi,
            user_id=user_id,
            actor_id=int(user["user_id"]),
            actor_role=str(user["role"]),
        )
        if rows > 0:
            cetak_ok(f"Akun user_id={user_id} berhasil dinonaktifkan.")
        else:
            cetak_gagal("User ID tidak ditemukan.")
    except (ValueError, PermissionError) as e:
        cetak_gagal(str(e))


def jalankan_menu_it(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Jalankan loop menu utama untuk peran Tim IT."""
    opsi = [
        "Tambah Akun",
        "Ubah Akun",
        "Ubah Role & Hak Akses",
        "Nonaktifkan Akun",
    ]

    while True:
        cetak_menu(opsi, f"MENU TIM IT — {user['nama']}")
        pilih = minta_pilihan(len(opsi))

        if pilih == 0:
            print("Logout berhasil.")
            break
        elif pilih == 1:
            _alur_tambah_akun(koneksi, user)
        elif pilih == 2:
            _alur_ubah_akun(koneksi, user)
        elif pilih == 3:
            _alur_ubah_role(koneksi, user)
        elif pilih == 4:
            _alur_nonaktifkan_akun(koneksi, user)
