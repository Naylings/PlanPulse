"""Menu CLI untuk Koordinator Divisi."""

from __future__ import annotations

from pathlib import Path

from planpulse.cli.tampilan import (
    alur_filter_cari_tugas,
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
    pilih_dari_daftar,
    pilih_prioritas,
    tampilkan_detail_tugas,
)
from planpulse.config import STATUS_TUGAS
from planpulse.repositories.koneksi import KoneksiMariaDB
from planpulse.services import monitoring, status_kendala, tugas


def _alur_buat_tugas_divisi(koneksi: KoneksiMariaDB, user: dict[str, object]) -> None:
    """Alur pembuatan tugas baru oleh Koordinator untuk divisinya sendiri (FR-05)."""
    cetak_judul("BUAT TUGAS DIVISI")
    actor_div = user.get("division_id")
    if actor_div:
        print(f"Divisi aktif Anda: {actor_div}")
        division_id = str(actor_div)
    else:
        division_id = minta_teks("Division ID: ")

    task_id = minta_teks("Task ID baru (mis. T031): ")
    nama = minta_teks("Nama tugas: ")
    deskripsi = minta_teks("Deskripsi tugas: ", wajib=False)
    event_id = minta_teks("Event ID: ")
    pic_id = minta_angka("User ID PIC: ")
    if pic_id is None:
        cetak_gagal("User ID PIC wajib diisi.")
        return
    deadline = minta_teks("Deadline (YYYY-MM-DD): ")
    prioritas = pilih_prioritas()

    raw_user_id = user.get("user_id")
    if raw_user_id is None:
        cetak_gagal("Data pengguna tidak valid (user_id tidak ditemukan).")
        return

    try:
        rows = tugas.buat_tugas(
            koneksi,
            task_id=task_id,
            nama=nama,
            deskripsi=deskripsi,
            event_id=event_id,
            division_id=division_id,
            pic_id=pic_id,
            deadline=deadline,
            prioritas=prioritas,
        )
        if rows > 0:
            cetak_ok(f"Tugas {task_id} berhasil dibuat untuk divisi {division_id}.")
        else:
            cetak_gagal("Gagal membuat tugas.")
    except (ValueError, PermissionError) as e:
        cetak_gagal(str(e))


def _alur_tugas_divisi(koneksi: KoneksiMariaDB, user: dict[str, object]) -> None:
    """Tampilkan daftar tugas divisi dan sediakan aksi detail, ubah, dan checklist."""
    div_id = user.get("division_id")
    raw_user_id = user.get("user_id")
    if raw_user_id is None:
        cetak_gagal("Data pengguna tidak valid (user_id tidak ditemukan).")
        return
    actor_id = int(str(raw_user_id))

    while True:
        cetak_judul("TUGAS DIVISI")
        rows = (
            tugas.daftar_tugas_divisi(koneksi, str(div_id))
            if div_id
            else tugas.daftar_semua_tugas(koneksi)
        )
        tampilan_rows = [
            (r[0], r[1], r[3], r[10] or r[4], r[9] or r[5], r[6], r[7], r[8])
            for r in rows
        ]
        cetak_tabel(
            ["ID", "Nama", "Event", "Divisi", "PIC", "Deadline", "Prioritas", "Status"],
            tampilan_rows,
        )

        cetak_menu(
            [
                "Lihat Detail Tugas",
                "Ubah Tugas Divisi",
                "Tambah Checklist Tugas",
                "Tambah Lampiran Tugas",
            ],
            "AKSI TUGAS DIVISI",
            label_keluar="Kembali",
        )
        pilih = minta_pilihan(4)
        if pilih == 0:
            return

        try:
            if pilih == 1:
                task_id = minta_teks("Masukkan ID Tugas: ")
                tampilkan_detail_tugas(koneksi, task_id)
            elif pilih == 2:
                task_id = minta_teks("Task ID yang diubah: ")
                nama = (
                    minta_teks("Nama baru (Enter jika tidak diubah): ", wajib=False)
                    or None
                )
                deskripsi = (
                    minta_teks(
                        "Deskripsi baru (Enter jika tidak diubah): ", wajib=False
                    )
                    or None
                )
                prioritas = pilih_dari_daftar(
                    "Prioritas baru (opsional)",
                    ("Rendah", "Sedang", "Tinggi"),
                    opsional=True,
                )
                status = pilih_dari_daftar(
                    "Status baru (opsional)", STATUS_TUGAS, opsional=True
                )
                updated = tugas.ubah_tugas(
                    koneksi,
                    task_id,
                    nama=nama,
                    deskripsi=deskripsi,
                    prioritas=prioritas,
                    status=status,
                )
                if updated > 0:
                    cetak_ok(f"Tugas {task_id} berhasil diperbarui.")
                else:
                    cetak_gagal("Tugas tidak ditemukan atau tidak ada perubahan.")
            elif pilih == 3:
                task_id = minta_teks("Task ID: ")
                item = minta_teks("Nama item checklist: ")
                added = tugas.tambah_checklist(koneksi, task_id, item)
                if added > 0:
                    cetak_ok("Item checklist berhasil ditambahkan.")
                else:
                    cetak_gagal("Gagal menambah checklist.")
            elif pilih == 4:
                task_id = minta_teks("Task ID: ")
                path_sumber = minta_teks("Path file sumber lampiran: ")
                nama_input = minta_teks("Nama tampilan file (opsional): ", wajib=False)
                nama_file = nama_input or Path(path_sumber).name
                _ = konfirmasi("Konfirmasi lampirkan berkas ini?")
                added = tugas.tambah_lampiran(
                    koneksi,
                    task_id,
                    nama_file,
                    path_sumber,
                    diunggah_oleh=actor_id,
                )
                if added > 0:
                    cetak_ok("Lampiran tugas berhasil disimpan.")
                else:
                    cetak_gagal("Gagal menyimpan lampiran.")
        except (ValueError, PermissionError, FileNotFoundError, OSError) as e:
            cetak_gagal(str(e))


def _alur_tindak_lanjut_kendala(
    koneksi: KoneksiMariaDB, user: dict[str, object]
) -> None:
    """Alur tindak lanjut atau eskalasi kendala ke PM oleh Koordinator (FR-09)."""
    cetak_judul("TINDAK LANJUT KENDALA")
    query = """
        SELECT i.issue_id, i.task_id, t.nama AS nama_tugas, u.nama AS pelapor,
               i.urgensi, i.status_eskalasi, i.tindak_lanjut, i.deskripsi
        FROM issues i
        LEFT JOIN tasks t ON i.task_id = t.task_id
        LEFT JOIN users u ON i.pelapor_id = u.user_id
        ORDER BY i.issue_id DESC
    """
    rows = koneksi.select(query)
    tampilan_rows = [
        (
            r[0],
            r[1],
            r[2] or "-",
            r[3] or "-",
            r[4],
            r[5] or "-",
            r[6] or "-",
            r[7],
        )
        for r in rows
    ]
    cetak_tabel(
        [
            "Issue ID",
            "Task ID",
            "Nama Tugas",
            "Pelapor",
            "Urgensi",
            "Status",
            "Tindak Lanjut",
            "Deskripsi",
        ],
        tampilan_rows,
    )
    if not rows:
        return

    print("\n1. Catat Tindak Lanjut")
    print("2. Eskalasi ke PM")
    print("0. Kembali")
    pilih = minta_pilihan(2)
    if pilih == 0:
        return

    raw_user_id = user.get("user_id")
    if raw_user_id is None:
        cetak_gagal("Data pengguna tidak valid (user_id tidak ditemukan).")
        return
    actor_id = int(str(raw_user_id))

    issue_id = minta_teks("Masukkan Issue ID: ")
    catatan = minta_teks("Catatan tindak lanjut / alasan eskalasi: ")
    if pilih == 1:
        updated = status_kendala.tindak_lanjut(koneksi, issue_id, actor_id, catatan)
        if updated > 0:
            cetak_ok(f"Kendala {issue_id} berhasil ditindaklanjuti.")
        else:
            cetak_gagal(f"Kendala {issue_id} tidak ditemukan.")
    else:
        updated = status_kendala.tindak_lanjut(
            koneksi, issue_id, actor_id, f"[ESKALASI PM] {catatan}"
        )
        if updated > 0:
            cetak_ok(f"Kendala {issue_id} berhasil dieskalasi ke PM.")
        else:
            cetak_gagal(f"Kendala {issue_id} tidak ditemukan.")


def jalankan_menu_koordinator(koneksi: KoneksiMariaDB, user: dict[str, object]) -> None:
    """Jalankan loop menu utama untuk peran Koordinator Divisi."""
    opsi = [
        "Dashboard Divisi",
        "Buat Tugas",
        "Tugas Divisi",
        "Update Status",
        "Tindak Lanjut Kendala",
        "Filter / Cari",
        "Notifikasi",
    ]
    div_id = user.get("division_id")
    div_str = str(div_id) if div_id is not None else None
    nama_user = str(user.get("nama", "Koordinator"))

    while True:
        cetak_menu(opsi, f"MENU KOORDINATOR — {nama_user}")
        pilih = minta_pilihan(len(opsi))

        if pilih == 0:
            print("Logout berhasil.")
            break
        elif pilih == 1:
            monitoring.tampilkan_dashboard(koneksi, division_id=div_str)
        elif pilih == 2:
            _alur_buat_tugas_divisi(koneksi, user)
        elif pilih == 3:
            _alur_tugas_divisi(koneksi, user)
        elif pilih == 4:
            alur_update_status_tugas(koneksi, user)
        elif pilih == 5:
            _alur_tindak_lanjut_kendala(koneksi, user)
        elif pilih == 6:
            alur_filter_cari_tugas(koneksi, division_id=div_str)
        elif pilih == 7:
            alur_notifikasi(koneksi, user)
