"""Repository untuk tabel reports (D7 - Laporan).

Mengenkapsulasi semua operasi SQL ke tabel reports beserta query rekap laporan.
"""

from __future__ import annotations

from src.planpulse.repositories.koneksi import KoneksiMariaDB


def ambil_semua_reports(
    koneksi: KoneksiMariaDB,
    jenis: str | None = None,
    event_id: int | str | None = None,
    division_id: int | str | None = None,
    dibuat_oleh: int | None = None,
) -> list[tuple]:
    """Ambil metadata laporan dari tabel reports dengan filter opsional."""
    query = (
        "SELECT report_id, jenis, event_id, division_id, tgl_awal, tgl_akhir, "
        "format, file_path, dibuat_oleh, dibuat_pada "
        "FROM reports WHERE 1=1"
    )
    params: list[object] = []

    if jenis is not None:
        query += " AND jenis = ?"
        params.append(jenis)
    if event_id is not None:
        query += " AND event_id = ?"
        params.append(event_id)
    if division_id is not None:
        query += " AND division_id = ?"
        params.append(division_id)
    if dibuat_oleh is not None:
        query += " AND dibuat_oleh = ?"
        params.append(dibuat_oleh)

    return koneksi.select(query, tuple(params))


def ambil_data_laporan_progres(
    koneksi: KoneksiMariaDB,
    event_id: str | int | None = None,
    division_id: str | int | None = None,
    tgl_awal: str | None = None,
    tgl_akhir: str | None = None,
) -> list[tuple]:
    """Ambil data tugas untuk laporan Progres atau Tugas Selesai."""
    query = (
        "SELECT t.task_id, t.nama, t.status, d.nama_divisi, "
        "u.nama AS pic_nama, t.deadline "
        "FROM tasks t "
        "LEFT JOIN divisions d ON t.division_id = d.division_id "
        "LEFT JOIN users u ON t.pic_id = u.user_id "
        "WHERE 1=1"
    )
    params: list[object] = []

    if event_id is not None:
        query += " AND t.event_id = ?"
        params.append(event_id)
    if division_id is not None:
        query += " AND t.division_id = ?"
        params.append(division_id)
    if tgl_awal is not None:
        query += " AND t.deadline >= ?"
        params.append(tgl_awal)
    if tgl_akhir is not None:
        query += " AND t.deadline <= ?"
        params.append(tgl_akhir)

    return koneksi.select(query, tuple(params))


def ambil_data_laporan_kendala(
    koneksi: KoneksiMariaDB,
    event_id: str | int | None = None,
    division_id: str | int | None = None,
) -> list[tuple]:
    """Ambil data kendala (issues) untuk penyusunan laporan Kendala."""
    query = (
        "SELECT i.issue_id, i.task_id, t.nama AS nama_tugas, d.nama_divisi, "
        "u.nama AS pelapor, i.urgensi, i.status_eskalasi, i.tindak_lanjut "
        "FROM issues i "
        "LEFT JOIN tasks t ON i.task_id = t.task_id "
        "LEFT JOIN divisions d ON t.division_id = d.division_id "
        "LEFT JOIN users u ON i.pelapor_id = u.user_id "
        "WHERE 1=1"
    )
    params: list[object] = []

    if event_id is not None:
        query += " AND t.event_id = ?"
        params.append(event_id)
    if division_id is not None:
        query += " AND t.division_id = ?"
        params.append(division_id)

    return koneksi.select(query, tuple(params))


def ambil_semua_lampiran_bukti(
    koneksi: KoneksiMariaDB, task_id: str | None = None
) -> list[tuple]:
    """Ambil daftar lampiran penyelesaian tugas untuk Admin (FR-11)."""
    query = (
        "SELECT ta.attachment_id, ta.task_id, t.nama AS nama_tugas, "
        "ta.nama_file, ta.path, u.nama AS pengunggah, ta.diunggah_pada "
        "FROM task_attachments ta "
        "LEFT JOIN tasks t ON ta.task_id = t.task_id "
        "LEFT JOIN users u ON ta.diunggah_oleh = u.user_id "
        "WHERE 1=1"
    )
    params: list[object] = []
    if task_id is not None:
        query += " AND ta.task_id = ?"
        params.append(task_id)
    query += " ORDER BY ta.diunggah_pada DESC"
    return koneksi.select(query, tuple(params))


def tambah_report(
    koneksi: KoneksiMariaDB,
    jenis: str,
    event_id: int | str | None = None,
    division_id: int | str | None = None,
    tgl_awal: str | None = None,
    tgl_akhir: str | None = None,
    format_laporan: str = "CSV",
    file_path: str | None = None,
    dibuat_oleh: int | None = None,
) -> int:
    """Tambah laporan baru ke database."""
    query = (
        "INSERT INTO reports "
        "(jenis, event_id, division_id, tgl_awal, tgl_akhir, format, "
        "file_path, dibuat_oleh, dibuat_pada) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, NOW())"
    )
    params = (
        jenis,
        event_id,
        division_id,
        tgl_awal,
        tgl_akhir,
        format_laporan,
        file_path,
        dibuat_oleh,
    )
    return koneksi.insert(query, params)


def hapus_report(koneksi: KoneksiMariaDB, report_id: int) -> int:
    """Hapus laporan dari database berdasarkan report_id."""
    query = "DELETE FROM reports WHERE report_id = ?"
    return koneksi.delete(query, (report_id,))
