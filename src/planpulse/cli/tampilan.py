"""Komponen tampilan dan input terminal bersama untuk layer CLI PlanPulse."""

from __future__ import annotations

from collections.abc import Sequence

from planpulse.config import (
    JENIS_LAPORAN,
    PRIORITAS_TUGAS,
    STATUS_EVENT,
    STATUS_TUGAS,
    URGENSI_KENDALA,
)
from planpulse.repositories.koneksi import KoneksiMariaDB
from planpulse.services.laporan import ekspor_csv, ekspor_pdf, susun_laporan
from planpulse.services.monitoring import cari_tugas, filter_tugas, sortir_tugas
from planpulse.services.notifikasi import (
    buat_notifikasi_deadline,
    notifikasi_belum_dibaca,
    semua_notifikasi,
    tandai_notifikasi_dibaca,
    tandai_semua_notifikasi_dibaca,
)
from planpulse.services.status_kendala import ubah_status_tugas
from planpulse.services.tugas import (
    daftar_checklist,
    daftar_lampiran,
    detail_tugas,
    hitung_persentase_checklist,
)


def cetak_judul(judul: str) -> None:
    """Cetak header menu di terminal."""
    print(f"\n=== {judul} ===")


def cetak_menu(opsi: list[str], judul: str, label_keluar: str = "Logout") -> None:
    """Cetak daftar menu bernomor dengan opsi 0 untuk keluar/logout."""
    cetak_judul(judul)
    for i, item in enumerate(opsi, start=1):
        print(f"{i}. {item}")
    print(f"0. {label_keluar}")


def minta_pilihan(maks: int) -> int:
    """Minta pilihan angka dari pengguna sampai nilainya valid (0..maks)."""
    while True:
        raw = input("Pilih menu: ").strip()
        try:
            nilai = int(raw)
        except ValueError:
            print("[GAGAL] Masukkan angka yang valid.")
            continue
        if 0 <= nilai <= maks:
            return nilai
        print(f"[GAGAL] Pilihan harus antara 0 dan {maks}.")


def minta_teks(prompt: str, wajib: bool = True) -> str:
    """Minta input teks; ulangi jika wajib diisi tetapi masih kosong."""
    while True:
        nilai = input(prompt).strip()
        if nilai or not wajib:
            return nilai
        print("[GAGAL] Input tidak boleh kosong.")


def minta_angka(prompt: str, opsional: bool = False) -> int | None:
    """Minta input bilangan bulat; bisa dikosongkan bila opsional=True."""
    while True:
        raw = input(prompt).strip()
        if not raw and opsional:
            return None
        try:
            return int(raw)
        except ValueError:
            print("[GAGAL] Masukkan angka bulat yang valid.")


def pilih_dari_daftar(
    judul: str, daftar: tuple[str, ...], opsional: bool = False
) -> str | None:
    """Tampilkan daftar pilihan baku dan kembalikan nilai teks yang dipilih."""
    print(f"\n{judul}:")
    for idx, item in enumerate(daftar, start=1):
        print(f"  {idx}. {item}")
    if opsional:
        print("  0. Lewati")

    while True:
        raw = input("Pilih nomor: ").strip()
        if opsional and (raw == "" or raw == "0"):
            return None
        try:
            nomor = int(raw)
            if 1 <= nomor <= len(daftar):
                return daftar[nomor - 1]
        except ValueError:
            pass
        print("[GAGAL] Nomor pilihan tidak valid.")


def cetak_tabel(headers: Sequence[str], rows: Sequence[Sequence[object]]) -> None:
    """Cetak data berbentuk tabel rapi di terminal."""
    if not rows:
        print("(Tidak ada data)")
        return

    # Hitung lebar tiap kolom berdasarkan header dan isi baris
    widths = [len(str(h)) for h in headers]
    str_rows = [[str(cell) if cell is not None else "-" for cell in r] for r in rows]
    for row in str_rows:
        for i, cell in enumerate(row):
            if i < len(widths):
                widths[i] = max(widths[i], len(cell))

    garis = "-+-".join("-" * w for w in widths)
    header_line = " | ".join(str(h).ljust(widths[i]) for i, h in enumerate(headers))
    print(header_line)
    print(garis)
    for row in str_rows:
        line = " | ".join(
            (row[i] if i < len(row) else "-").ljust(widths[i])
            for i in range(len(headers))
        )
        print(line)


def konfirmasi(pesan: str) -> bool:
    """Minta konfirmasi y/n sebelum menjalankan aksi penting/destruktif."""
    jawab = input(f"{pesan} (y/n): ").strip().lower()
    return jawab == "y"


def cetak_ok(pesan: str) -> None:
    """Tampilkan pesan sukses seragam sesuai NFR-O-01."""
    if pesan.startswith("[OK]"):
        print(pesan)
    else:
        print(f"[OK] {pesan}")


def cetak_gagal(pesan: str) -> None:
    """Tampilkan pesan gagal seragam sesuai NFR-O-01."""
    if pesan.startswith("[GAGAL]"):
        print(pesan)
    else:
        print(f"[GAGAL] {pesan}")


def saring_opsi_menu(
    user: dict[str, object],
    daftar_opsi: list[tuple[str, str | None, str]],
) -> list[tuple[str, str | None, str]]:
    """Saring daftar opsi menu berdasarkan hak akses pada sesi login (PP-023)."""
    perms = user.get("permissions")
    if not isinstance(perms, dict):
        return daftar_opsi
    return [
        (label, fitur, aksi)
        for label, fitur, aksi in daftar_opsi
        if fitur is None or bool(perms.get(fitur, False))
    ]


def tampilkan_detail_tugas(koneksi: KoneksiMariaDB, task_id: str) -> bool:
    """Tampilkan detail lengkap satu tugas beserta checklist dan lampirannya."""
    detail = detail_tugas(koneksi, task_id)
    if detail is None:
        cetak_gagal(f"Tugas {task_id} tidak ditemukan.")
        return False

    (
        t_id,
        nama,
        deskripsi,
        event_id,
        division_id,
        pic_id,
        deadline,
        prioritas,
        status,
        pic_nama,
        nama_divisi,
        _coord_id,
    ) = detail

    cetak_judul(f"DETAIL TUGAS {t_id}")
    print(f"Nama       : {nama}")
    print(f"Deskripsi  : {deskripsi or '-'}")
    print(f"Event      : {event_id}")
    print(f"Divisi     : {nama_divisi or division_id} ({division_id})")
    print(f"PIC        : {pic_nama or pic_id} (ID: {pic_id})")
    print(f"Deadline   : {deadline}")
    print(f"Prioritas  : {prioritas}")
    print(f"Status     : {status}")

    # Tampilkan checklist item dan persentase penyelesaiannya
    checklists = daftar_checklist(koneksi, task_id)
    print("\nChecklist:")
    if checklists:
        selesai_count = sum(1 for c in checklists if c[2])
        persen = hitung_persentase_checklist(koneksi, task_id)
        print(f"Progres checklist: {selesai_count}/{len(checklists)} ({persen}%)")
        cetak_tabel(
            ["Checklist ID", "Item", "Status"],
            [(c[0], c[1], "Selesai" if c[2] else "Belum") for c in checklists],
        )
    else:
        print("  (Belum ada checklist)")

    # Tampilkan daftar file lampiran yang tertaut pada tugas
    lampiran = daftar_lampiran(koneksi, task_id)
    print("\nLampiran:")
    if lampiran:
        cetak_tabel(
            ["Attachment ID", "Nama File", "Path", "Diunggah Oleh", "Waktu"],
            lampiran,
        )
    else:
        print("  (Belum ada lampiran)")
    return True


def alur_notifikasi(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Tampilkan notifikasi user dan beri opsi menandai sudah dibaca."""
    raw_id = user.get("user_id")
    if raw_id is None:
        cetak_gagal("Data pengguna tidak valid (user_id tidak ditemukan).")
        return
    try:
        user_id = int(str(raw_id))
    except ValueError:
        cetak_gagal("Format user_id tidak valid.")
        return

    # Buat pengingat deadline otomatis bila ada tugas mendekati batas waktu
    buat_notifikasi_deadline(koneksi, user_id=user_id)

    daftar = semua_notifikasi(koneksi, user_id=user_id)
    cetak_judul("NOTIFIKASI")
    if not daftar:
        print("Belum ada notifikasi.")
        return

    rows = [
        (r[0], r[2] or "-", r[3], r[4], "Sudah" if r[5] else "Belum", r[6])
        for r in daftar
    ]
    cetak_tabel(["ID", "Task", "Tipe", "Pesan", "Dibaca", "Waktu"], rows)

    aksi_notif = minta_teks(
        "Masukkan ID notifikasi dibaca ('semua' untuk semua, Enter untuk kembali): ",
        wajib=False,
    )
    if not aksi_notif:
        return
    if aksi_notif.lower() == "semua":
        jumlah = tandai_semua_notifikasi_dibaca(koneksi, user_id)
        if jumlah > 0:
            cetak_ok(f"{jumlah} notifikasi ditandai sudah dibaca.")
        else:
            print("Semua notifikasi sudah dibaca.")
        return

    try:
        notif_id = int(aksi_notif)
        if tandai_notifikasi_dibaca(koneksi, notif_id, user_id=user_id) > 0:
            cetak_ok(f"Notifikasi {notif_id} ditandai sudah dibaca.")
        else:
            cetak_gagal("ID notifikasi tidak ditemukan.")
    except ValueError:
        cetak_gagal("Masukkan angka ID yang valid atau 'semua'.")
    except PermissionError as e:
        cetak_gagal(str(e))


def tampilkan_notifikasi_login(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Tampilkan ringkasan notifikasi belum dibaca tepat setelah login."""
    raw_id = user.get("user_id")
    if raw_id is None:
        return
    try:
        user_id = int(str(raw_id))
    except ValueError:
        return

    buat_notifikasi_deadline(koneksi, user_id=user_id)
    belum = notifikasi_belum_dibaca(koneksi, user_id)
    if belum:
        print(f"\nAnda memiliki {len(belum)} notifikasi belum dibaca:")
        for row in belum[:5]:
            print(f"  - [{row[3]}] {row[4]}")
        if len(belum) > 5:
            print(
                f"  ... dan {len(belum) - 5} notifikasi lainnya (buka menu Notifikasi)."
            )


def alur_filter_cari_tugas(
    koneksi: KoneksiMariaDB,
    division_id: str | None = None,
    user: dict[str, object] | None = None,
) -> None:
    """Alur interaktif filter, pencarian, dan sorting tugas (FR-02)."""
    actor_role = str(user.get("role", "")) if user else None
    raw_div = user.get("division_id") if user else None
    actor_division_id = str(raw_div) if raw_div is not None else division_id

    cetak_judul("FILTER / CARI / SORTIR TUGAS")
    print("1. Filter tugas (divisi/event/PIC/status/tanggal/kata kunci)")
    print("2. Cari tugas (id/nama/pic/status)")
    print("3. Sortir tugas (deadline/priority/nama/status)")
    print("0. Kembali")
    pilih = minta_pilihan(3)
    if pilih == 0:
        return

    try:
        if pilih == 1:
            event_id = minta_teks("Filter Event ID (kosongkan jika semua): ", wajib=False) or None
            div_filter = division_id
            if division_id is None:
                div_filter = (
                    minta_teks("Filter Division ID (kosongkan jika semua): ", wajib=False)
                    or None
                )
            pic_filter = (
                minta_teks("Filter PIC (User ID atau nama, opsional): ", wajib=False)
                or None
            )
            status = pilih_dari_daftar("Filter status", STATUS_TUGAS, opsional=True)
            mulai = minta_teks("Deadline mulai YYYY-MM-DD (opsional): ", wajib=False) or None
            akhir = minta_teks("Deadline akhir YYYY-MM-DD (opsional): ", wajib=False) or None
            keyword = (
                minta_teks("Kata kunci nama tugas (opsional): ", wajib=False) or None
            )
            hasil = filter_tugas(
                koneksi,
                event_id=event_id,
                pic=pic_filter,
                status=status,
                mulai_tgl=mulai,
                akhir_tgl=akhir,
                division_id=div_filter,
                keyword=keyword,
                actor_role=actor_role,
                actor_division_id=actor_division_id,
            )
            cetak_tabel(
                ["ID", "Nama", "Deadline", "Prioritas", "Status", "PIC", "Divisi"],
                hasil,
            )
        elif pilih == 2:
            kriteria = minta_teks("Kriteria (id/nama/pic/status): ").lower()
            nilai = minta_teks("Kata kunci / nilai yang dicari: ")
            hasil = cari_tugas(
                koneksi,
                kriteria,
                nilai,
                division_id=division_id,
                actor_role=actor_role,
                actor_division_id=actor_division_id,
            )
            cetak_tabel(["ID", "Nama", "Deadline", "Prioritas", "Status"], hasil)
        elif pilih == 3:
            kunci = minta_teks(
                "Urutkan menurut (deadline/priority/nama/status): "
            ).lower()
            metode = (
                minta_teks(
                    "Metode sortir (manual/numpy, Enter=manual): ", wajib=False
                ).lower()
                or "manual"
            )
            event_id = minta_teks("Event ID (opsional): ", wajib=False) or None
            df = sortir_tugas(
                koneksi,
                event_id=event_id,
                theo=kunci,
                division_id=division_id,
                metode=metode,
                actor_role=actor_role,
                actor_division_id=actor_division_id,
            )
            if df.empty:
                print("(Tidak ada data)")
            else:
                print(df.to_string(index=False))
    except (ValueError, PermissionError) as e:
        cetak_gagal(str(e))


def alur_update_status_tugas(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Alur update status tugas dalam 3 langkah sederhana (NFR-US-02)."""
    task_id = minta_teks("Masukkan ID Tugas (mis. T001): ")
    status_baru = pilih_dari_daftar("Pilih status baru", STATUS_TUGAS)
    if status_baru is None:
        return
    try:
        rows = ubah_status_tugas(
            koneksi,
            task_id,
            status_baru,
            user_id=int(user["user_id"]),
            user_role=str(user["role"]),
            user_division_id=user.get("division_id"),
        )
        if rows > 0:
            cetak_ok(f"Status tugas {task_id} diperbarui menjadi '{status_baru}'.")
        else:
            cetak_gagal(f"Tugas {task_id} tidak ditemukan atau status tidak berubah.")
    except (ValueError, PermissionError) as e:
        cetak_gagal(str(e))


def alur_laporan(koneksi: KoneksiMariaDB, user: dict) -> None:
    """Alur bersama penyusunan dan ekspor laporan PDF/CSV untuk PM dan ADMIN (FR-10)."""
    actor_role = str(user.get("role", ""))
    perms = user.get("permissions")
    if isinstance(perms, dict) and not perms.get("laporan", False):
        cetak_gagal("Tidak berwenang membuka laporan.")
        return

    cetak_judul("LAPORAN PROGRES & EKSPOR")
    jenis = pilih_dari_daftar("Pilih jenis laporan", JENIS_LAPORAN)
    if jenis is None:
        return

    # Parameter filter laporan bersifat opsional agar fleksibel
    event_id = minta_teks("Filter Event ID (opsional): ", wajib=False) or None
    division_id = minta_teks("Filter Divisi ID (opsional): ", wajib=False) or None
    tgl_awal = minta_teks("Tanggal deadline awal YYYY-MM-DD (opsional): ", wajib=False) or None
    tgl_akhir = minta_teks("Tanggal deadline akhir YYYY-MM-DD (opsional): ", wajib=False) or None

    try:
        df = susun_laporan(
            koneksi,
            jenis=jenis,
            event_id=event_id,
            division_id=division_id,
            tgl_awal=tgl_awal,
            tgl_akhir=tgl_akhir,
            dibuat_oleh=int(user["user_id"]),
            actor_role=actor_role,
        )
    except (ValueError, PermissionError) as e:
        cetak_gagal(str(e))
        return

    if df.empty:
        print("(Tidak ada data untuk laporan tersebut)")
        return

    print(f"\nPratinjau Laporan {jenis}:")
    print(df.to_string(index=False))

    # Tawarkan ekspor ke CSV atau PDF setelah pratinjau tampil
    print("\n1. Ekspor ke CSV")
    print("2. Ekspor ke PDF")
    print("0. Kembali")
    pilih = minta_pilihan(2)
    try:
        if pilih == 1:
            path_csv = ekspor_csv(
                koneksi,
                jenis=jenis,
                event_id=event_id,
                division_id=division_id,
                tgl_awal=tgl_awal,
                tgl_akhir=tgl_akhir,
                dibuat_oleh=int(user["user_id"]),
                actor_role=actor_role,
            )
            cetak_ok(f"Laporan CSV tersimpan di: {path_csv}")
        elif pilih == 2:
            path_pdf = ekspor_pdf(
                koneksi,
                jenis=jenis,
                event_id=event_id,
                division_id=division_id,
                tgl_awal=tgl_awal,
                tgl_akhir=tgl_akhir,
                dibuat_oleh=int(user["user_id"]),
                actor_role=actor_role,
            )
            cetak_ok(f"Laporan PDF tersimpan di: {path_pdf}")
    except (ValueError, PermissionError, ImportError, OSError) as e:
        cetak_gagal(str(e))


def pilih_prioritas() -> str:
    """Bantu pengguna memilih prioritas dari daftar baku."""
    return pilih_dari_daftar("Pilih prioritas", PRIORITAS_TUGAS) or "Rendah"


def pilih_urgensi() -> str:
    """Bantu pengguna memilih tingkat urgensi kendala dari daftar baku."""
    return pilih_dari_daftar("Pilih urgensi", URGENSI_KENDALA) or "Rendah"


def pilih_status_event() -> str:
    """Bantu pengguna memilih status event dari daftar baku."""
    return pilih_dari_daftar("Pilih status event", STATUS_EVENT) or "Persiapan"
