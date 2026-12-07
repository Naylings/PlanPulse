"""Repository untuk tabel tasks (D4 - Tugas) beserta relasi ke checklists dan attachments.

Mengenkapsulasi semua operasi SQL ke tabel tasks dan entitas terkitas.
Semua query menggunakan parameterized query dan function procedural dari database.
"""

from __future__ import annotations

from src.planpulse.repositories.database import (
    load_config, sambungkan, tutup_koneksi, select, execute_write, insert, update, delete
)


def ambil_semua_tasks(config_path: str | None = None) -> list[tuple]:
    """Ambil semua data tugas dengan detail lengkap.

    Args:
        config_path: Path ke file konfigurasi database.

    Returns:
        List of tuples dari tabel tasks beserta info pic dan status.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = """
            SELECT t.task_id, t.nama, t.deskripsi, t.event_id, t.division_id,
                   t.pic_id, t.deadline, t.prioritas, t.status,
                   u.nama AS pic_nama,
                   d.nama_divisi
            FROM tasks t
            LEFT JOIN users u ON t.pic_id = u.user_id
            LEFT JOIN divisions d ON t.division_id = d.division_id
        """
        return select(conn, query)
    finally:
        tutup_koneksi(conn)


def ambil_tasks_theo_event(config_path: str | None = None, event_id: str | None = None) -> list[tuple] | None:
    """Ambil tugas berdasarkan event_id.

    Args:
        config_path: Path ke file konfigurasi database.
        event_id: ID event.

    Returns:
        List of tuples tugas untuk event tertentu.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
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
        results = select(conn, query, (event_id,))
        return results if results else None
    finally:
        tutup_koneksi(conn)


def ambil_tasks_theo_pic(config_path: str | None = None, pic_id: int | None = None) -> list[tuple] | None:
    """Ambil tugas berdasarkan PIC.

    Args:
        config_path: Path ke file konfigurasi database.
        pic_id: ID PIC.

    Returns:
        List of tuples tugas untuk PIC tertentu.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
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
        results = select(conn, query, (pic_id,))
        return results if results else None
    finally:
        tutup_koneksi(conn)


def ambil_tasks_theo_divisi(config_path: str | None = None, division_id: str | None = None) -> list[tuple] | None:
    """Ambil tugas berdasarkan division_id.

    Args:
        config_path: Path ke file konfigurasi database.
        division_id: ID divisi.

    Returns:
        List of tuples tugas untuk divisi tertentu.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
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
        results = select(conn, query, (division_id,))
        return results if results else None
    finally:
        tutup_koneksi(conn)


def tambah_task(config_path: str | None = None, task_id: str | None = None, nama: str | None = None,
                deskripsi: str | None = None, event_id: str | None = None, division_id: str | None = None,
                pic_id: int | None = None, deadline: str | None = None, prioritas: str | None = None,
                status: str | None = "Belum Mulai") -> int:
    """Tambah tugas baru ke database.

    Args:
        config_path: Path ke file konfigurasi database.
        task_id: ID tugas unik.
        nama: Nama tugas.
        deskripsi: Deskripsi tugas.
        event_id: ID event.
        division_id: ID divisi.
        pic_id: ID PIC (user).
        deadline: Tanggal deadline.
        prioritas: Prioritas (Rendah, Sedang, Tinggi).
        status: Status (Belum Mulai, Sedang Dikerjakan, Selesai, Tertunda).

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = (
            "INSERT INTO tasks (task_id, nama, deskripsi, event_id, division_id, pic_id, deadline, "
            "prioritas, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
        )
        params = (task_id, nama, deskripsi, event_id, division_id, pic_id, deadline, prioritas, status)
        return execute_write(conn, query, params)
    finally:
        tutup_koneksi(conn)


def ubah_task(config_path: str | None = None, task_id: str | None = None, nama: str | None = None,
              deskripsi: str | None = None, prioritas: str | None = None,
              status: str | None = None) -> int:
    """Update data tugas.

    Args:
        config_path: Path ke file konfigurasi database.
        task_id: ID tugas yang akan diupdate.
        nama: Nama baru (opsional).
        deskripsi: Deskripsi baru (opsional).
        prioritas: Prioritas baru (opsional).
        status: Status baru (opsional).

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        updates = []
        params = []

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
        return execute_write(conn, query, params)
    finally:
        tutup_koneksi(conn)


def hapus_task(config_path: str | None = None, task_id: str | None = None) -> int:
    """Hapus tugas dari database.

    Args:
        config_path: Path ke file konfigurasi database.
        task_id: ID tugas.

    Returns:
        Jumlah baris yang terhapus.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "DELETE FROM tasks WHERE task_id = ?"
        return execute_write(conn, query, (task_id,))
    finally:
        tutup_koneksi(conn)


def ambil_checklist_theo_task(config_path: str | None = None, task_id: str | None = None) -> list[tuple]:
    """Ambil checklist untuk tugas tertentu.

    Args:
        config_path: Path ke file konfigurasi database.
        task_id: ID tugas.

    Returns:
        List of tuples checklist.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "SELECT checklist_id, item, selesai FROM task_checklists WHERE task_id = ?"
        return select(conn, query, (task_id,))
    finally:
        tutup_koneksi(conn)


def tambah_checklist(config_path: str | None = None, task_id: str | None = None, item: str | None = None,
                     selesai: bool | None = None) -> int:
    """Tambah checklist item untuk tugas.

    Args:
        config_path: Path ke file konfigurasi database.
        task_id: ID tugas.
        item: Item checklist.
        selesai: Sudah selesai (default False).

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "INSERT INTO task_checklists (task_id, item, selesai) VALUES (?, ?, ?)"
        params = (task_id, item, selesai)
        return execute_write(conn, query, params)
    finally:
        tutup_koneksi(conn)


def ubah_checklist(config_path: str | None = None, checklist_id: int | None = None, selesai: bool | None = None) -> int:
    """Update status checklist item.

    Args:
        config_path: Path ke file konfigurasi database.
        checklist_id: ID checklist.
        selesai: Status selesai.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "UPDATE task_checklists SET selesai = ? WHERE checklist_id = ?"
        return execute_write(conn, query, (selesai, checklist_id))
    finally:
        tutup_koneksi(conn)


def ambil_attachment_theo_task(config_path: str | None = None, task_id: str | None = None) -> list[tuple]:
    """Ambil lampiran untuk tugas tertentu.

    Args:
        config_path: Path ke file konfigurasi database.
        task_id: ID tugas.

    Returns:
        List of tuples lampiran.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "SELECT attachment_id, nama_file, path, diunggah_oleh, diunggah_pada FROM task_attachments WHERE task_id = ?"
        return select(conn, query, (task_id,))
    finally:
        tutup_koneksi(conn)


def tambah_attachment(config_path: str | None = None, task_id: str | None = None, nama_file: str | None = None,
                      path: str | None = None, diunggah_oleh: int | None = None) -> int:
    """Tambah lampiran untuk tugas.

    Args:
        config_path: Path ke file konfigurasi database.
        task_id: ID tugas.
        nama_file: Nama file lampiran.
        path: Path file di disk.
        diunggah_oleh: ID pengguna yang mengunggah.

    Returns:
        Jumlah baris yang terpengaruh.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "INSERT INTO task_attachments (task_id, nama_file, path, diunggah_oleh, diunggah_pada) VALUES (?, ?, ?, ?, NOW())"
        params = (task_id, nama_file, path, diunggah_oleh)
        return execute_write(conn, query, params)
    finally:
        tutup_koneksi(conn)


def hapus_attachment(config_path: str | None = None, attachment_id: int | None = None) -> int:
    """Hapus lampiran berdasarkan ID.

    Args:
        config_path: Path ke file konfigurasi database.
        attachment_id: ID attachment.

    Returns:
        Jumlah baris yang terhapus.
    """
    config = load_config() if config_path is None else load_config(config_path)
    conn = sambungkan(config)
    try:
        query = "DELETE FROM task_attachments WHERE attachment_id = ?"
        return execute_write(conn, query, (attachment_id,))
    finally:
        tutup_koneksi(conn)