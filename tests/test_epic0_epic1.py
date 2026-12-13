"""Unit test untuk fondasi Epic 0 & Epic 1: config (PP-004), repository CRUD (PP-012), dan file handler (PP-015)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from planpulse.config import (
    BATAS_HARI,
    JENIS_LAPORAN,
    PRIORITAS_TUGAS,
    ROLE_PERMISSIONS,
    STATUS_ESKALASI,
    STATUS_EVENT,
    STATUS_TUGAS,
    URGENSI_KENDALA,
)
from planpulse.repositories import (
    division_repo,
    event_repo,
    history_repo,
    issue_repo,
    notification_repo,
    report_repo,
    task_repo,
    user_repo,
)
from planpulse.services import tugas
from planpulse.utils.file_handler import (
    baca_file,
    buat_log_aktivitas,
    salin_lampiran,
    tulis_file,
)
from planpulse.utils.search_sort import cek_urutan_status


class TestKonstantaConfigPP004(unittest.TestCase):
    """Memastikan konstanta baku config.py bertipe tuple/dict dan dipakai konsisten."""

    def test_konstanta_tuple_dan_batas_hari(self) -> None:
        for konstanta in (
            STATUS_TUGAS,
            PRIORITAS_TUGAS,
            URGENSI_KENDALA,
            STATUS_EVENT,
            STATUS_ESKALASI,
            JENIS_LAPORAN,
        ):
            self.assertIsInstance(konstanta, tuple)
            self.assertGreater(len(konstanta), 0)
        self.assertIsInstance(BATAS_HARI, int)
        self.assertGreater(BATAS_HARI, 0)

    def test_role_permissions_seragam_dan_urutan_status(self) -> None:
        self.assertEqual(
            set(ROLE_PERMISSIONS.keys()),
            {"PM", "KOORDINATOR", "PIC", "ADMIN", "IT"},
        )
        kunci_referensi = set(ROLE_PERMISSIONS["PM"].keys())
        for role, matriks in ROLE_PERMISSIONS.items():
            self.assertEqual(set(matriks.keys()), kunci_referensi, role)
            for val in matriks.values():
                self.assertIsInstance(val, bool)

        for idx, status in enumerate(STATUS_TUGAS, start=1):
            self.assertEqual(cek_urutan_status(status), idx)
        self.assertEqual(cek_urutan_status("StatusAsing"), 0)


class TestRepositoryCrudPP012(unittest.TestCase):
    """Memastikan operasi CRUD seluruh repository memakai parameterized query."""

    def _mock_koneksi(self) -> MagicMock:
        koneksi = MagicMock()
        koneksi.insert.return_value = 1
        koneksi.update.return_value = 1
        koneksi.delete.return_value = 1
        koneksi.select.return_value = []
        return koneksi

    def test_user_dan_role_permissions_repo_parameterized(self) -> None:
        koneksi = self._mock_koneksi()
        user_repo.tambah_user(
            koneksi, "Budi", "budi@planpulse.test", "h", "s", "PIC", "D001"
        )
        query_ins, params_ins = koneksi.insert.call_args[0]
        self.assertIn("?", query_ins)
        self.assertNotIn("budi@planpulse.test", query_ins)
        self.assertEqual(params_ins[1], "budi@planpulse.test")

        self.assertEqual(user_repo.ubah_user(koneksi, 1), 0)
        user_repo.ubah_user(koneksi, 1, nama="Budi Update")
        query_upd, params_upd = koneksi.update.call_args[0]
        self.assertIn("nama = ?", query_upd)
        self.assertEqual(params_upd, ("Budi Update", 1))

        user_repo.nonaktifkan_user(koneksi, 1)
        self.assertIn("aktif = 0", koneksi.update.call_args[0][0])

        user_repo.tambah_role_permission(koneksi, "PIC", "dashboard")
        self.assertIn("role_permissions", koneksi.insert.call_args[0][0])
        user_repo.hapus_role_permission(koneksi, "PIC", "dashboard")
        self.assertIn("role_permissions", koneksi.delete.call_args[0][0])

    def test_event_divisi_task_issue_history_notif_report_repo(self) -> None:
        koneksi = self._mock_koneksi()

        event_repo.tambah_event(koneksi, "EV01", "Expo", "2026-12-20", "Persiapan")
        self.assertIn("VALUES (?, ?, ?, ?)", koneksi.insert.call_args[0][0])
        self.assertEqual(event_repo.ubah_event(koneksi, "EV01"), 0)
        event_repo.ubah_event(koneksi, "EV01", status="Berjalan")
        event_repo.hapus_event(koneksi, "EV01")

        division_repo.tambah_divisi(koneksi, "D01", "Acara", 2)
        self.assertEqual(division_repo.ubah_divisi(koneksi, "D01"), 0)
        division_repo.ubah_divisi(koneksi, "D01", nama_divisi="Acara Baru")

        task_repo.tambah_task(
            koneksi, "T01", "Judul", "Desc", "EV01", "D01", 3, "2026-12-20", "Tinggi"
        )
        self.assertEqual(task_repo.ubah_task(koneksi, "T01"), 0)
        task_repo.ubah_task(koneksi, "T01", status="Selesai")
        task_repo.hapus_task(koneksi, "T01")
        task_repo.tambah_checklist(koneksi, "T01", "Cek mic")
        task_repo.ubah_checklist(koneksi, 1, True)
        task_repo.tambah_attachment(koneksi, "T01", "a.txt", "attachments/a.txt", 3)
        task_repo.hapus_attachment(koneksi, 1)

        issue_repo.tambah_issue(koneksi, "I01", "T01", 3, "Rusak", "Tinggi")
        self.assertEqual(issue_repo.ubah_issue(koneksi, "I01"), 0)
        issue_repo.ubah_issue(koneksi, "I01", status_eskalasi="Selesai")

        history_repo.tambah_history(koneksi, "T01", 3, "Ubah status")
        history_repo.hapus_history(koneksi, 1)

        notification_repo.tambah_notification(koneksi, 3, "T01", "Deadline", "Segera")
        notification_repo.tandai_dibaca(koneksi, 1)
        notification_repo.hapus_notification(koneksi, 1)

        report_repo.tambah_report(
            koneksi, "Progres", "EV01", None, None, None, "CSV", "data/exports/a.csv", 1
        )
        report_repo.hapus_report(koneksi, 1)

        self.assertGreaterEqual(koneksi.insert.call_count, 9)
        self.assertGreaterEqual(koneksi.update.call_count, 6)
        self.assertGreaterEqual(koneksi.delete.call_count, 6)


class TestFileHandlerPP015(unittest.TestCase):
    """Menguji baca/tulis/append log aktivitas dan salin lampiran biner (PP-015)."""

    def test_tulis_baca_dan_file_tidak_ada(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catatan.txt"
            self.assertEqual(baca_file(str(path)), "")
            self.assertTrue(tulis_file(str(path), "baris 1\n", mode="w"))
            self.assertTrue(tulis_file(str(path), "baris 2\n", mode="a"))
            self.assertEqual(baca_file(str(path)), "baris 1\nbaris 2\n")

    def test_buat_log_aktivitas_menambah_baris_tanpa_menimpa(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "app.log"
            self.assertTrue(buat_log_aktivitas(str(log_path), "Login berhasil", user_id=1))
            self.assertTrue(buat_log_aktivitas(str(log_path), "Status diperbarui"))

            baris = log_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(baris), 2)
            self.assertIn("[User 1] Login berhasil", baris[0])
            self.assertIn("Status diperbarui", baris[1])

    def test_salin_lampiran_biner_utuh_dan_sumber_hilang(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sumber = Path(tmp) / "bukti.bin"
            tujuan = Path(tmp) / "salinan.bin"
            isi_biner = bytes(range(256)) + b"\x00\xffplanpulse"
            sumber.write_bytes(isi_biner)

            self.assertTrue(salin_lampiran(str(sumber), str(tujuan)))
            self.assertEqual(tujuan.read_bytes(), isi_biner)
            self.assertFalse(salin_lampiran(str(Path(tmp) / "tidak_ada.bin"), str(tujuan)))

    @patch("planpulse.services.tugas.tambah_attachment", return_value=1)
    def test_tambah_lampiran_menyalin_ke_attachments_dir(
        self, mock_tambah_attachment: MagicMock
    ) -> None:
        koneksi = MagicMock()
        with tempfile.TemporaryDirectory() as tmp:
            sumber = Path(tmp) / "laporan_foto.jpg"
            sumber.write_bytes(b"\xff\xd8\xff\xe0DEMO")
            attach_dir = Path(tmp) / "attachments"

            with patch("planpulse.services.tugas.ATTACHMENTS_DIR", str(attach_dir)):
                rows = tugas.tambah_lampiran(
                    koneksi,
                    task_id="T001",
                    nama_file="laporan_foto.jpg",
                    path=str(sumber),
                    diunggah_oleh=1,
                    actor_role="PM",
                )
                self.assertEqual(rows, 1)
                path_tersimpan = Path(mock_tambah_attachment.call_args[0][3])
                self.assertTrue(path_tersimpan.is_file())
                self.assertEqual(path_tersimpan.parent, attach_dir)
                self.assertEqual(path_tersimpan.read_bytes(), b"\xff\xd8\xff\xe0DEMO")

                with self.assertRaises(FileNotFoundError):
                    tugas.tambah_lampiran(
                        koneksi,
                        task_id="T001",
                        nama_file="hilang.pdf",
                        path=str(Path(tmp) / "hilang.pdf"),
                        diunggah_oleh=1,
                        actor_role="PM",
                    )


if __name__ == "__main__":
    unittest.main()
