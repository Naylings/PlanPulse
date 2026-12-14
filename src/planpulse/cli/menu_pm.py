"""Menu CLI untuk Ketua EO / Project Manager (PM)."""

from __future__ import annotations

from pathlib import Path

from planpulse.cli.tampilan import (
    alur_filter_cari_tugas,
    alur_laporan,
    alur_notifikasi,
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
    pilih_status_event,
    saring_opsi_menu,
    tampilkan_detail_tugas,
)
from planpulse.config import PRIORITAS_TUGAS, STATUS_ESKALASI, STATUS_TUGAS
from planpulse.repositories.koneksi import KoneksiMariaDB
from planpulse.services import (
    audit,
    event_divisi,
    monitoring,
    status_kendala,
    tugas,
)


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


def _alur_kelola_event_divisi(
    koneksi: KoneksiMariaDB, user: dict[str, object]
) -> None:
    """Submenu pengelolaan event dan divisi untuk PM (FR-04)."""
    actor_id = _ekstrak_user_id(user)
    if actor_id is None:
        return
    actor_role = str(user.get("role", ""))

    while True:
        cetak_menu(
            [
                "Lihat Semua Event",
                "Tambah Event",
                "Ubah Event",
                "Hapus Event",
                "Lihat Semua Divisi",
                "Tambah Divisi",
                "Ubah Divisi / Set Koordinator",
            ],
            "KELOLA EVENT & DIVISI",
            label_keluar="Kembali",
        )
        pilih = minta_pilihan(7)
        if pilih == 0:
            return

        try:
            if pilih == 1:
                rows = event_divisi.ambil_semua_event(koneksi)
                cetak_tabel(["Event ID", "Nama Event", "Tanggal", "Status"], rows)
            elif pilih == 2:
                ev_id = minta_teks("Event ID (mis. EV003): ")
                nama = minta_teks("Nama Event: ")
                tanggal = minta_teks("Tanggal (YYYY-MM-DD): ")
                status = pilih_status_event()
                rows = event_divisi.tambah_event(
                    koneksi,
                    ev_id,
                    nama,
                    tanggal,
                    status=status,
                    actor_id=actor_id,
                    actor_role=actor_role,
                )
                if rows > 0:
                    cetak_ok(f"Event {ev_id} berhasil ditambahkan.")
                else:
                    cetak_gagal("Gagal menambahkan event.")
            elif pilih == 3:
                ev_id = minta_teks("Event ID yang diubah: ")
                nama = (
                    minta_teks("Nama baru (Enter jika tidak diubah): ", wajib=False)
                    or None
                )
                tanggal = (
                    minta_teks("Tanggal baru YYYY-MM-DD (opsional): ", wajib=False)
                    or None
                )
                status = pilih_dari_daftar(
                    "Status baru (opsional)",
                    ("Persiapan", "Berjalan", "Selesai"),
                    opsional=True,
                )
                rows = event_divisi.ubah_event(
                    koneksi,
                    ev_id,
                    nama_event=nama,
                    tanggal=tanggal,
                    status=status,
                    actor_id=actor_id,
                    actor_role=actor_role,
                )
                if rows > 0:
                    cetak_ok(f"Event {ev_id} berhasil diperbarui.")
                else:
                    cetak_gagal("Event tidak ditemukan atau tidak ada perubahan.")
            elif pilih == 4:
                ev_id = minta_teks("Event ID yang akan dihapus: ")
                if not konfirmasi(f"Yakin menghapus event {ev_id}?"):
                    print("Penghapusan dibatalkan.")
                    continue
                rows = event_divisi.hapus_event(
                    koneksi, ev_id, actor_id=actor_id, actor_role=actor_role
                )
                if rows > 0:
                    cetak_ok(f"Event {ev_id} berhasil dihapus.")
                else:
                    cetak_gagal("Event tidak ditemukan atau masih memiliki tugas.")
            elif pilih == 5:
                rows = event_divisi.ambil_semua_divisi(koneksi)
                cetak_tabel(["Division ID", "Nama Divisi", "Koordinator ID"], rows)
            elif pilih == 6:
                div_id = minta_teks("Division ID (mis. D005): ")
                nama = minta_teks("Nama Divisi: ")
                coord_id = minta_angka(
                    "User ID Koordinator (Enter jika belum): ", opsional=True
                )
                rows = event_divisi.tambah_divisi(
                    koneksi,
                    div_id,
                    nama,
                    coordinator_id=coord_id,
                    actor_id=actor_id,
                    actor_role=actor_role,
                )
                if rows > 0:
                    cetak_ok(f"Divisi {div_id} berhasil ditambahkan.")
                else:
                    cetak_gagal("Gagal menambahkan divisi.")
            elif pilih == 7:
                div_id = minta_teks("Division ID yang diubah: ")
                nama = (
                    minta_teks(
                        "Nama divisi baru (Enter jika tidak diubah): ", wajib=False
                    )
                    or None
                )
                coord_id = minta_angka(
                    "User ID Koordinator baru (Enter jika tidak diubah): ", opsional=True
                )
                rows = event_divisi.ubah_divisi(
                    koneksi,
                    div_id,
                    nama_divisi=nama,
                    coordinator_id=coord_id,
                    actor_id=actor_id,
                    actor_role=actor_role,
                )
                if rows > 0:
                    cetak_ok(f"Divisi {div_id} berhasil diperbarui.")
                else:
                    cetak_gagal("Divisi tidak ditemukan atau tidak ada perubahan.")
        except (ValueError, PermissionError) as e:
            cetak_gagal(str(e))


def _alur_kelola_tugas(koneksi: KoneksiMariaDB, user: dict[str, object]) -> None:
    """Submenu manajemen tugas, checklist, dan lampiran untuk PM (FR-05)."""
    actor_id = _ekstrak_user_id(user)
    if actor_id is None:
        return
    actor_role = str(user.get("role", ""))

    while True:
        cetak_menu(
            [
                "Lihat Semua Tugas",
                "Lihat Detail Tugas",
                "Buat Tugas Baru",
                "Ubah Tugas",
                "Hapus Tugas",
                "Tambah Checklist Tugas",
                "Tambah Lampiran Tugas",
            ],
            "KELOLA TUGAS",
            label_keluar="Kembali",
        )
        pilih = minta_pilihan(7)
        if pilih == 0:
            return

        try:
            if pilih == 1:
                rows = tugas.daftar_semua_tugas(koneksi)
                tampilan_rows = [
                    (r[0], r[1], r[3], r[10] or r[4], r[9] or r[5], r[6], r[7], r[8])
                    for r in rows
                ]
                cetak_tabel(
                    ["ID", "Nama", "Event", "Divisi", "PIC", "Deadline", "Prioritas", "Status"],
                    tampilan_rows,
                )
            elif pilih == 2:
                task_id = minta_teks("Masukkan ID Tugas: ")
                tampilkan_detail_tugas(koneksi, task_id)
            elif pilih == 3:
                task_id = minta_teks("Task ID baru (mis. T031): ")
                nama = minta_teks("Nama tugas: ")
                deskripsi = minta_teks("Deskripsi tugas: ", wajib=False)
                event_id = minta_teks("Event ID: ")
                division_id = minta_teks("Division ID: ")
                pic_id = minta_angka("User ID PIC: ")
                if pic_id is None:
                    cetak_gagal("User ID PIC wajib diisi.")
                    continue
                deadline = minta_teks("Deadline (YYYY-MM-DD): ")
                prioritas = pilih_prioritas()
                rows = tugas.buat_tugas(
                    koneksi,
                    task_id,
                    nama,
                    deskripsi,
                    event_id,
                    division_id,
                    pic_id,
                    deadline,
                    prioritas,
                    actor_role=actor_role,
                )
                if rows > 0:
                    cetak_ok(f"Tugas {task_id} berhasil dibuat.")
                else:
                    cetak_gagal("Gagal membuat tugas.")
            elif pilih == 4:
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
                    PRIORITAS_TUGAS,
                    opsional=True,
                )
                status = pilih_dari_daftar(
                    "Status baru (opsional)", STATUS_TUGAS, opsional=True
                )
                rows = tugas.ubah_tugas(
                    koneksi,
                    task_id,
                    nama=nama,
                    deskripsi=deskripsi,
                    prioritas=prioritas,
                    status=status,
                    actor_role=actor_role,
                )
                if rows > 0:
                    cetak_ok(f"Tugas {task_id} berhasil diperbarui.")
                else:
                    cetak_gagal("Tugas tidak ditemukan atau tidak ada perubahan.")
            elif pilih == 5:
                task_id = minta_teks("Task ID yang akan dihapus: ")
                if not konfirmasi(f"Yakin menghapus tugas {task_id}?"):
                    print("Penghapusan dibatalkan.")
                    continue
                rows = tugas.hapus_tugas(koneksi, task_id, actor_role=actor_role)
                if rows > 0:
                    cetak_ok(f"Tugas {task_id} berhasil dihapus.")
                else:
                    cetak_gagal("Tugas tidak ditemukan.")
            elif pilih == 6:
                task_id = minta_teks("Task ID: ")
                item = minta_teks("Nama item checklist: ")
                rows = tugas.tambah_checklist(
                    koneksi, task_id, item, actor_role=actor_role
                )
                if rows > 0:
                    cetak_ok("Item checklist berhasil ditambahkan.")
                else:
                    cetak_gagal("Gagal menambah item checklist.")
            elif pilih == 7:
                task_id = minta_teks("Task ID: ")
                path_sumber = minta_teks("Path file sumber lampiran: ")
                nama_input = minta_teks("Nama tampilan file (opsional): ", wajib=False)
                nama_file = nama_input or Path(path_sumber).name
                _ = konfirmasi("Konfirmasi lampirkan berkas ini?")
                rows = tugas.tambah_lampiran(
                    koneksi,
                    task_id,
                    nama_file,
                    path_sumber,
                    diunggah_oleh=actor_id,
                    actor_role=actor_role,
                )
                if rows > 0:
                    cetak_ok("Lampiran tugas berhasil disimpan.")
                else:
                    cetak_gagal("Gagal menyimpan lampiran.")
        except (ValueError, PermissionError, FileNotFoundError, OSError) as e:
            cetak_gagal(str(e))


def _alur_kendala_eskalasi(
    koneksi: KoneksiMariaDB, user: dict[str, object]
) -> None:
    """Tampilkan daftar kendala dan beri keputusan / ubah status eskalasi (FR-09)."""
    cetak_judul("KENDALA & ESKALASI")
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

    if not konfirmasi("Apakah ingin memberi keputusan / memperbarui status kendala?"):
        return

    actor_id = _ekstrak_user_id(user)
    if actor_id is None:
        return

    issue_id = minta_teks("Masukkan Issue ID: ")
    status_baru = pilih_dari_daftar("Pilih status eskalasi", STATUS_ESKALASI)
    if status_baru is None:
        return
    keputusan = minta_teks("Catatan keputusan / tindak lanjut: ")
    try:
        updated = status_kendala.tindak_lanjut(
            koneksi,
            issue_id,
            actor_id,
            f"[{status_baru}] {keputusan}",
            actor_role=str(user.get("role", "")),
        )
        if updated > 0:
            cetak_ok(f"Kendala {issue_id} diperbarui menjadi '{status_baru}'.")
        else:
            cetak_gagal(f"Kendala {issue_id} tidak ditemukan.")
    except PermissionError as e:
        cetak_gagal(str(e))


def _alur_riwayat_perubahan(koneksi: KoneksiMariaDB, user: dict[str, object]) -> None:
    """Tampilkan riwayat perubahan (audit trail) hanya-baca untuk PM (FR-03)."""
    cetak_judul("RIWAYAT PERUBAHAN (AUDIT TRAIL)")
    task_id = minta_teks("Filter Task ID (kosongkan untuk semua): ", wajib=False) or None
    try:
        rows = audit.tampilkan_riwayat(
            koneksi, task_id=task_id, actor_role=str(user.get("role", ""))
        )
        if task_id is None:
            cetak_tabel(["History ID", "Pengguna", "Tugas", "Perubahan", "Waktu"], rows)
        else:
            cetak_tabel(["History ID", "Pengguna", "Perubahan", "Waktu"], rows)
    except PermissionError as e:
        cetak_gagal(str(e))


def jalankan_menu_pm(koneksi: KoneksiMariaDB, user: dict[str, object]) -> None:
    """Jalankan loop menu utama untuk peran Project Manager (PM)."""
    daftar_opsi: list[tuple[str, str | None, str]] = [
        ("Dashboard", "dashboard", "dashboard"),
        ("Filter / Cari Tugas", "filter_cari", "filter_cari"),
        ("Tugas Kritis / Terlambat", "dashboard", "kritis"),
        ("Kelola Event & Divisi", "kelola_event", "event_divisi"),
        ("Kelola Tugas", "kelola_tugas", "tugas"),
        ("Kendala & Eskalasi", "kelola_tugas", "kendala"),
        ("Laporan (PDF/CSV)", "laporan", "laporan"),
        ("Riwayat Perubahan (Audit Trail)", "audit_trail", "audit"),
        ("Notifikasi", None, "notifikasi"),
    ]
    nama_user = str(user.get("nama", "PM"))

    while True:
        opsi_aktif = saring_opsi_menu(user, daftar_opsi)
        cetak_menu([item[0] for item in opsi_aktif], f"MENU PM — {nama_user}")
        pilih = minta_pilihan(len(opsi_aktif))

        if pilih == 0:
            print("Logout berhasil.")
            break
        aksi = opsi_aktif[pilih - 1][2]
        if aksi == "dashboard":
            monitoring.tampilkan_dashboard(koneksi)
        elif aksi == "filter_cari":
            alur_filter_cari_tugas(koneksi)
        elif aksi == "kritis":
            cetak_judul("TUGAS KRITIS / TERLAMBAT")
            kritis = status_kendala.cek_tugas_kritis(koneksi)
            cetak_tabel(["Task ID", "Nama Tugas", "Deadline", "Divisi", "PIC"], kritis)
        elif aksi == "event_divisi":
            _alur_kelola_event_divisi(koneksi, user)
        elif aksi == "tugas":
            _alur_kelola_tugas(koneksi, user)
        elif aksi == "kendala":
            _alur_kendala_eskalasi(koneksi, user)
        elif aksi == "laporan":
            alur_laporan(koneksi, user)
        elif aksi == "audit":
            _alur_riwayat_perubahan(koneksi, user)
        elif aksi == "notifikasi":
            alur_notifikasi(koneksi, user)