"""Repository untuk tabel tasks (D4 - Tugas) beserta relasi ke checklists dan attachments.

Mengenkapsulasi semua operasi SQL ke tabel tasks dan entitas terkait.
Semua query menggunakan parameterized query untuk keamanan.
"""

from __future__ import annotations

from planpulse.repositories.koneksi import KoneksiMariaDB


def ambil_semua_tasks(koneksi: KoneksiMariaDB) -> list[tuple]:
    """Ambil semua data tugas dengan detail PIC dan divisi."""
    query = """
        SELECT t.task_id, t.nama, t.deskripsi, t.event_id, t.division_id,
               t.pic_id, t.deadline, t.prioritas, t.status,
               u.nama AS pic_nama,
               d.nama_divisi
        FROM tasks t
        LEFT JOIN users u ON t.pic_id = u.user_id
        LEFT JOIN divisions d ON t.division_id = d.division_id
    """
    return koneksi.select(query)


def ambil_task_theo_id(koneksi: KoneksiMariaDB, task_id: str) -> tuple | None:
    """Ambil satu detail tugas berdasarkan task_id."""
    query = """
        SELECT t.task_id, t.nama, t.deskripsi, t.event_id, t.division_id,
               t.pic_id, t.deadline, t.prioritas, t.status,
               u.nama AS pic_nama,
               d.nama_divisi,
               d.coordinator_id
        FROM tasks t
        LEFT JOIN users u ON t.pic_id = u.user_id
        LEFT JOIN divisions d ON t.division_id = d.division_id
        WHERE t.task_id = ?
        LIMIT 1
    """
    results = koneksi.select(query, (task_id,))
    return results[0] if results else None


def ambil_task_pic_theo_id(
    koneksi: KoneksiMariaDB, task_id: str, pic_id: int
) -> tuple | None:
    """Ambil detail tugas hanya jika tugas dimiliki PIC tersebut."""
    query = """
        SELECT t.task_id, t.nama, t.deskripsi, t.event_id, t.division_id,
               t.pic_id, t.deadline, t.prioritas, t.status,
               u.nama AS pic_nama, d.nama_divisi
        FROM tasks t
        LEFT JOIN users u ON t.pic_id = u.user_id
        LEFT JOIN divisions d ON t.division_id = d.division_id
        WHERE t.task_id = ? AND t.pic_id = ?
        LIMIT 1
    """
    results = koneksi.select(query, (task_id, pic_id))
    return results[0] if results else None


def ambil_tasks_theo_event(koneksi: KoneksiMariaDB, event_id: str) -> list[tuple]:
    """Ambil tugas berdasarkan event_id."""
    query = """
        SELECT t.task_id, t.nama, t.deskripsi, t.event_id, t.division_id,
               t.pic_id, t.deadline, t.prioritas, t.status,
               u.nama AS pic_nama,
               d.nama_divisi
        FROM tasks t
        LEFT JOIN users u ON t.pic_id = u.user_id
        LEFT JOIN divisions d ON t.division_id = d.division_id
        WHERE t.event_id = ?
    """
    return koneksi.select(query, (event_id,))


def ambil_tasks_theo_pic(koneksi: KoneksiMariaDB, pic_id: int) -> list[tuple]:
    """Ambil tugas berdasarkan PIC."""
    query = """
        SELECT t.task_id, t.nama, t.deskripsi, t.event_id, t.division_id,
               t.deadline, t.prioritas, t.status,
               u.nama AS pic_nama,
               d.nama_divisi
        FROM tasks t
        LEFT JOIN users u ON t.pic_id = u.user_id
        LEFT JOIN divisions d ON t.division_id = d.division_id
        WHERE t.pic_id = ?
    """
    return koneksi.select(query, (pic_id,))


def ambil_tasks_theo_divisi(koneksi: KoneksiMariaDB, division_id: str) -> list[tuple]:
    """Ambil tugas berdasarkan division_id."""
    query = """
        SELECT t.task_id, t.nama, t.deskripsi, t.event_id, t.division_id,
               t.pic_id, t.deadline, t.prioritas, t.status,
               u.nama AS pic_nama,
               d.nama_divisi
        FROM tasks t
        LEFT JOIN users u ON t.pic_id = u.user_id
        LEFT JOIN divisions d ON t.division_id = d.division_id
        WHERE t.division_id = ?
    """
    return koneksi.select(query, (division_id,))


def rekap_jumlah_status_tasks(
    koneksi: KoneksiMariaDB, division_id: str | None = None
) -> list[tuple]:
    """Hitung jumlah tugas per status, opsional dibatasi satu divisi."""
    query = "SELECT status, COUNT(*) as jlh FROM tasks"
    params: list[object] = []
    if division_id is not None:
        query += " WHERE division_id = ?"
        params.append(division_id)
    query += " GROUP BY status"
    return koneksi.select(query, tuple(params) if params else None)


def rekap_status_per_divisi(
    koneksi: KoneksiMariaDB, division_id: str | None = None
) -> list[tuple]:
    """Hitung jumlah tugas per divisi dan status."""
    query = """
        SELECT d.nama_divisi, t.status, COUNT(*) as jlh
        FROM tasks t
        JOIN divisions d ON t.division_id = d.division_id
    """
    params: list[object] = []
    if division_id is not None:
        query += " WHERE t.division_id = ?"
        params.append(division_id)
    query += " GROUP BY d.nama_divisi, t.status"
    return koneksi.select(query, tuple(params) if params else None)


def ambil_status_tasks(
    koneksi: KoneksiMariaDB, division_id: str | None = None
) -> list[tuple]:
    """Ambil status setiap tugas (satu baris per tugas), opsional satu divisi."""
    query = "SELECT status FROM tasks"
    params: list[object] = []
    if division_id is not None:
        query += " WHERE division_id = ?"
        params.append(division_id)
    return koneksi.select(query, tuple(params) if params else None)


def ambil_status_divisi_tasks(
    koneksi: KoneksiMariaDB, division_id: str | None = None
) -> list[tuple]:
    """Ambil (nama_divisi, status) setiap tugas, opsional satu divisi."""
    query = """
        SELECT d.nama_divisi, t.status
        FROM tasks t
        JOIN divisions d ON t.division_id = d.division_id
    """
    params: list[object] = []
    if division_id is not None:
        query += " WHERE t.division_id = ?"
        params.append(division_id)
    return koneksi.select(query, tuple(params) if params else None)


def filter_tasks_repo(
    koneksi: KoneksiMariaDB,
    event_id: str | None = None,
    division_id: str | None = None,
    pic_id: str | int | None = None,
    status: str | None = None,
    mulai_tgl: str | None = None,
    akhir_tgl: str | None = None,
) -> list[tuple]:
    """Filter tugas berdasarkan kombinasi kriteria."""
    query = """
        SELECT t.task_id, t.nama, t.deadline, t.prioritas, t.status,
               u.nama AS pic_nama, d.nama_divisi
        FROM tasks t
        LEFT JOIN users u ON t.pic_id = u.user_id
        LEFT JOIN divisions d ON t.division_id = d.division_id
        WHERE 1=1
    """
    params: list[object] = []

    if event_id is not None:
        query += " AND t.event_id = ?"
        params.append(event_id)
    if division_id is not None:
        query += " AND t.division_id = ?"
        params.append(division_id)
    if pic_id is not None:
        pic_str = str(pic_id).strip()
        if isinstance(pic_id, int) or pic_str.isdigit():
            query += " AND t.pic_id = ?"
            params.append(int(pic_str))
        elif pic_str:
            query += " AND LOWER(u.nama) LIKE LOWER(?)"
            params.append(f"%{pic_str}%")
    if status is not None:
        query += " AND t.status = ?"
        params.append(status)
    if mulai_tgl is not None:
        query += " AND t.deadline >= ?"
        params.append(mulai_tgl)
    if akhir_tgl is not None:
        query += " AND t.deadline <= ?"
        params.append(akhir_tgl)

    return koneksi.select(query, tuple(params) if params else None)


def cari_tasks_theo_kriteria(
    koneksi: KoneksiMariaDB,
    kriteria: str,
    nilai: str,
    division_id: str | None = None,
    event_id: str | None = None,
) -> list[tuple]:
    """Cari tugas menurut id, nama, pic, atau status."""
    base = (
        "SELECT t.task_id, t.nama, t.deadline, t.prioritas, t.status "
        "FROM tasks t LEFT JOIN users u ON t.pic_id = u.user_id WHERE "
    )
    params: list[object] = []

    if kriteria == "id":
        base += "t.task_id = ?"
        params.append(nilai)
    elif kriteria == "nama":
        base += "LOWER(t.nama) LIKE LOWER(?)"
        params.append(f"%{nilai}%")
    elif kriteria == "pic":
        nilai_str = str(nilai).strip()
        if nilai_str.isdigit():
            base += "t.pic_id = ?"
            params.append(int(nilai_str))
        else:
            base += "LOWER(u.nama) LIKE LOWER(?)"
            params.append(f"%{nilai_str}%")
    elif kriteria == "status":
        base += "t.status = ?"
        params.append(nilai)
    else:
        return []

    if event_id is not None:
        base += " AND t.event_id = ?"
        params.append(event_id)
    if division_id is not None:
        base += " AND t.division_id = ?"
        params.append(division_id)

    return koneksi.select(base, tuple(params))


def ambil_tasks_untuk_sortir(
    koneksi: KoneksiMariaDB,
    event_id: str | None = None,
    division_id: str | None = None,
) -> list[tuple]:
    """Ambil tugas beserta nama PIC dan divisi untuk kebutuhan sorting."""
    query = """
        SELECT t.task_id, t.nama, t.deadline, t.prioritas, t.status,
               u.nama AS pic_nama, d.nama_divisi
        FROM tasks t
        LEFT JOIN users u ON t.pic_id = u.user_id
        LEFT JOIN divisions d ON t.division_id = d.division_id
        WHERE 1=1
    """
    params: list[object] = []
    if event_id is not None:
        query += " AND t.event_id = ?"
        params.append(event_id)
    if division_id is not None:
        query += " AND t.division_id = ?"
        params.append(division_id)

    return koneksi.select(query, tuple(params) if params else None)


def ambil_tasks_kritis(
    koneksi: KoneksiMariaDB,
    user_id: int | None = None,
    division_id: str | None = None,
    batas_hari: int = 3,
) -> list[tuple]:
    """Ambil tugas belum selesai yang terlambat atau deadline dalam batas hari."""
    query = """
        SELECT t.task_id, t.nama, t.deadline, d.nama_divisi,
               u.nama AS pic_nama, t.pic_id
        FROM tasks t
        JOIN divisions d ON t.division_id = d.division_id
        JOIN users u ON t.pic_id = u.user_id
        WHERE t.status != 'Selesai'
          AND t.deadline IS NOT NULL
          AND t.deadline > '1000-01-01'
          AND t.deadline <= DATE_ADD(CURDATE(), INTERVAL ? DAY)
    """
    params: list[object] = [batas_hari]
    if user_id is not None:
        query += " AND t.pic_id = ?"
        params.append(user_id)
    if division_id is not None:
        query += " AND t.division_id = ?"
        params.append(division_id)
    query += " ORDER BY t.deadline ASC"
    return koneksi.select(query, tuple(params))


def ambil_progres_tasks_laporan(koneksi: KoneksiMariaDB) -> list[tuple]:
    """Ambil ringkasan tugas untuk laporan progres."""
    query = """
        SELECT t.task_id, t.nama, t.status, d.nama_divisi,
               u.nama AS pic_nama
        FROM tasks t
        LEFT JOIN divisions d ON t.division_id = d.division_id
        LEFT JOIN users u ON t.pic_id = u.user_id
    """
    return koneksi.select(query)


def tambah_task(
    koneksi: KoneksiMariaDB,
    task_id: str,
    nama: str,
    deskripsi: str,
    event_id: str,
    division_id: str,
    pic_id: int,
    deadline: str,
    prioritas: str,
    status: str = "Belum Dimulai",
) -> int:
    """Tambah tugas baru ke database."""
    query = (
        "INSERT INTO tasks (task_id, nama, deskripsi, event_id, division_id, pic_id, deadline, "
        "prioritas, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )
    params = (
        task_id,
        nama,
        deskripsi,
        event_id,
        division_id,
        pic_id,
        deadline,
        prioritas,
        status,
    )
    return koneksi.insert(query, params)


def ubah_task(
    koneksi: KoneksiMariaDB,
    task_id: str,
    nama: str | None = None,
    deskripsi: str | None = None,
    prioritas: str | None = None,
    status: str | None = None,
) -> int:
    """Update data tugas."""
    updates: list[str] = []
    params: list[object] = []

    if nama is not None:
        updates.append("nama = ?")
        params.append(nama)
    if deskripsi is not None:
        updates.append("deskripsi = ?")
        params.append(deskripsi)
    if prioritas is not None:
        updates.append("prioritas = ?")
        params.append(prioritas)
    if status is not None:
        updates.append("status = ?")
        params.append(status)

    if not updates:
        return 0

    query = f"UPDATE tasks SET {', '.join(updates)} WHERE task_id = ?"
    params.append(task_id)
    return koneksi.update(query, tuple(params))


def hapus_task(koneksi: KoneksiMariaDB, task_id: str) -> int:
    """Hapus tugas dari database (checklist dan lampiran ikut terhapus CASCADE)."""
    query = "DELETE FROM tasks WHERE task_id = ?"
    return koneksi.delete(query, (task_id,))


def ambil_checklist_theo_task(koneksi: KoneksiMariaDB, task_id: str) -> list[tuple]:
    """Ambil checklist untuk tugas tertentu."""
    query = "SELECT checklist_id, item, selesai FROM task_checklists WHERE task_id = ?"
    return koneksi.select(query, (task_id,))


def tambah_checklist(
    koneksi: KoneksiMariaDB, task_id: str, item: str, selesai: bool = False
) -> int:
    """Tambah checklist item untuk tugas."""
    query = "INSERT INTO task_checklists (task_id, item, selesai) VALUES (?, ?, ?)"
    return koneksi.insert(query, (task_id, item, selesai))


def ubah_checklist(
    koneksi: KoneksiMariaDB, checklist_id: int, selesai: bool
) -> int:
    """Update status selesai pada checklist item."""
    query = "UPDATE task_checklists SET selesai = ? WHERE checklist_id = ?"
    return koneksi.update(query, (selesai, checklist_id))



def ambil_checklist_theo_task(
    koneksi: KoneksiMariaDB, task_id: str
) -> list[tuple]:
    """Ambil checklist untuk tugas tertentu."""
    query = """
        SELECT checklist_id, item, selesai
        FROM task_checklists
        WHERE task_id = ?
    """
    return koneksi.select(query, (task_id,))


def tambah_checklist(
    koneksi: KoneksiMariaDB, task_id: str, item: str, selesai: bool = False
) -> int:
    """Tambah checklist item untuk tugas."""
    query = """
        INSERT INTO task_checklists (task_id, item, selesai)
        VALUES (?, ?, ?)
    """
    return koneksi.insert(query, (task_id, item, selesai))


def ubah_checklist(
    koneksi: KoneksiMariaDB, checklist_id: int, selesai: bool
) -> int:
    """Update status selesai pada checklist item."""
    query = """
        UPDATE task_checklists
        SET selesai = ?
        WHERE checklist_id = ?
    """
    return koneksi.update(query, (selesai, checklist_id))


def ambil_attachment_theo_task(
    koneksi: KoneksiMariaDB, task_id: str
) -> list[tuple]:
    """Ambil semua lampiran untuk tugas tertentu."""
    query = """
        SELECT attachment_id, nama_file, path, diunggah_oleh, diunggah_pada
        FROM task_attachments
        WHERE task_id = ?
    """
    return koneksi.select(query, (task_id,))


def ambil_attachment_theo_id(
    koneksi: KoneksiMariaDB, attachment_id: int
) -> tuple | None:
    """Ambil satu data lampiran berdasarkan ID."""
    query = """
        SELECT attachment_id, task_id, nama_file, path
        FROM task_attachments
        WHERE attachment_id = ?
        LIMIT 1
    """
    results = koneksi.select(query, (attachment_id,))
    return results[0] if results else None


def tambah_attachment(
    koneksi: KoneksiMariaDB,
    task_id: str,
    nama_file: str,
    path: str,
    diunggah_oleh: int,
) -> int:
    """Tambah lampiran untuk tugas."""
    query = """
        INSERT INTO task_attachments
        (task_id, nama_file, path, diunggah_oleh, diunggah_pada)
        VALUES (?, ?, ?, ?, NOW())
    """
    return koneksi.insert(query, (task_id, nama_file, path, diunggah_oleh))

def hapus_attachment(
    koneksi: KoneksiMariaDB, attachment_id: int
) -> int:
    """Hapus lampiran berdasarkan ID."""
    query = """
        DELETE FROM task_attachments
        WHERE attachment_id = ?
    """
    return koneksi.delete(query, (attachment_id,))
