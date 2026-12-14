"""Unit test Epic 4: catat kendala (PP-041), tindak lanjut & eskalasi (PP-042), audit trail (PP-043)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from planpulse.config import STATUS_ESKALASI
from planpulse.services import audit, status_kendala, tugas


class TestCatatKendalaPP041(unittest.TestCase):
    """Menguji pelaporan kendala dan notifikasi ke koordinator divisi (PP-041)."""

    @patch("planpulse.services.status_kendala.catat_perubahan")
    @patch("planpulse.services.status_kendala.tambah_notification", return_value=1)
    @patch("planpulse.services.status_kendala.tambah_issue", return_value=1)
    @patch(
        "planpulse.services.status_kendala.ambil_task_theo_id",
        return_value=(
            "T001",
            "Siapkan venue",
            "Desc",
            "EV001",
            "D001",
            3,
            "2026-12-20",
            "Tinggi",
            "Belum Dimulai",
            "PIC Raihan",
            "Acara",
            2,
        ),
    )
    def test_catat_kendala_simpan_dan_kirim_notifikasi_koordinator(
        self,
        _mock_ambil_task: MagicMock,
        mock_tambah_issue: MagicMock,
        mock_notif: MagicMock,
        mock_audit: MagicMock,
    ) -> None:
        koneksi = MagicMock()
        rows = status_kendala.catat_kendala(
            koneksi,
            task_id="T001",
            pelapor_id=3,
            deskripsi="Vendor sound terlambat",
            urgensi="Tinggi",
            issue_id="I901",
            actor_role="PIC",
        )
        self.assertEqual(rows, 1)
        mock_tambah_issue.assert_called_once()
        mock_notif.assert_called_once()
        notif_kwargs = mock_notif.call_args[1]
        self.assertEqual(notif_kwargs["user_id"], 2)
        self.assertEqual(notif_kwargs["task_id"], "T001")
        self.assertEqual(notif_kwargs["tipe"], "Kendala")
        mock_audit.assert_called_once()

    @patch("planpulse.services.status_kendala.ambil_task_theo_id", return_value=None)
    def test_catat_kendala_validasi_input_dan_tugas_tidak_ada(
        self, _mock_ambil_task: MagicMock
    ) -> None:
        koneksi = MagicMock()
        with self.assertRaises(ValueError):
            status_kendala.catat_kendala(
                koneksi, "T001", 3, "   ", "Tinggi", actor_role="PIC"
            )
        with self.assertRaises(ValueError):
            status_kendala.catat_kendala(
                koneksi, "T001", 3, "Kendala", "Kritis", actor_role="PIC"
            )
        with self.assertRaises(ValueError):
            status_kendala.catat_kendala(
                koneksi, "T999", 3, "Kendala", "Sedang", actor_role="PIC"
            )


class TestTindakLanjutEskalasiPP042(unittest.TestCase):
    """Menguji tindak lanjut, eskalasi ke PM, keputusan PM, dan scope divisi (PP-042)."""

    @patch("planpulse.services.status_kendala.catat_perubahan")
    @patch("planpulse.services.status_kendala.tambah_notification", return_value=1)
    @patch("planpulse.services.status_kendala.ambil_pm_aktif", return_value=1)
    @patch("planpulse.services.status_kendala.ubah_issue", return_value=1)
    @patch(
        "planpulse.services.status_kendala.ambil_issue_theo_id",
        return_value=("I001", "T001", 3, "Desc", "Tinggi", "Dilaporkan", None, None),
    )
    def test_eskalasi_koordinator_dan_keputusan_pm(
        self,
        _mock_ambil_issue: MagicMock,
        mock_ubah_issue: MagicMock,
        _mock_pm: MagicMock,
        mock_notif: MagicMock,
        mock_audit: MagicMock,
    ) -> None:
        koneksi = MagicMock()

        # Koordinator mengeskalasi ke PM -> status Dieskalasi & notifikasi ke PM (user_id=1)
        rows = status_kendala.eskalasi(
            koneksi,
            issue_id="I001",
            koordinator_id=2,
            alasan="Butuh tambahan anggaran",
            actor_role="KOORDINATOR",
        )
        self.assertEqual(rows, 1)
        self.assertEqual(mock_ubah_issue.call_args[1]["status_eskalasi"], STATUS_ESKALASI[2])
        self.assertEqual(mock_notif.call_args[1]["user_id"], 1)
        self.assertEqual(mock_notif.call_args[1]["tipe"], "Eskalasi")

        # PM memberi keputusan Selesai -> status Selesai & notifikasi ke pelapor (user_id=3)
        rows_pm = status_kendala.tindak_lanjut(
            koneksi,
            issue_id="I001",
            koordinator_id=1,
            keputusan="Anggaran disetujui",
            status_eskalasi=STATUS_ESKALASI[3],
            actor_role="PM",
        )
        self.assertEqual(rows_pm, 1)
        self.assertEqual(mock_ubah_issue.call_args[1]["status_eskalasi"], STATUS_ESKALASI[3])
        self.assertEqual(mock_notif.call_args[1]["user_id"], 3)
        self.assertEqual(mock_audit.call_count, 2)

    @patch("planpulse.services.status_kendala.ambil_semua_issues", return_value=[])
    def test_daftar_kendala_dan_validasi_status_eskalasi(
        self, mock_ambil_issues: MagicMock
    ) -> None:
        koneksi = MagicMock()
        status_kendala.daftar_kendala(koneksi, division_id="D001")
        mock_ambil_issues.assert_called_once_with(koneksi, division_id="D001")

        with self.assertRaises(ValueError):
            status_kendala.tindak_lanjut(
                koneksi,
                "I001",
                1,
                "Keputusan",
                status_eskalasi="StatusNgawur",
                actor_role="PM",
            )


class TestAuditTrailPP043(unittest.TestCase):
    """Menguji audit.catat_perubahan() dari mutasi tugas dan akses baca-saja (PP-043)."""

    @patch(
        "planpulse.services.tugas.ambil_status_aktif_user",
        return_value=("PIC", 1),
    )
    @patch("planpulse.services.tugas.catat_perubahan")
    @patch("planpulse.services.tugas.hapus_attachment", return_value=1)
    @patch("planpulse.services.tugas.repo_ubah_checklist", return_value=1)
    @patch("planpulse.services.tugas.repo_tambah_checklist", return_value=1)
    @patch("planpulse.services.tugas.hapus_task", return_value=1)
    @patch("planpulse.services.tugas.ubah_task", return_value=1)
    @patch("planpulse.services.tugas.tambah_task", return_value=1)
    def test_semua_mutasi_tugas_memanggil_catat_perubahan(
        self,
        _mock_tambah_task: MagicMock,
        _mock_ubah_task: MagicMock,
        _mock_hapus_task: MagicMock,
        _mock_tambah_cl: MagicMock,
        _mock_ubah_cl: MagicMock,
        _mock_hapus_att: MagicMock,
        mock_audit: MagicMock,
        mock_ambil_status_aktif_user: MagicMock,
    ) -> None:
        koneksi = MagicMock()
        tugas.buat_tugas(
            koneksi,
            "T910",
            "Tugas Uji",
            "Desc",
            "EV001",
            "D001",
            3,
            "2026-12-20",
            "Tinggi",
            actor_role="PM",
            actor_id=1,
        )
        tugas.ubah_tugas(
            koneksi, "T910", status="Sedang Dikerjakan", actor_role="PM", actor_id=1
        )
        tugas.tambah_checklist(koneksi, "T910", "Cek", actor_role="PM", actor_id=1)
        tugas.ubah_checklist(koneksi, "T910", 1, True, actor_role="PIC", actor_id=3)
        tugas.hapus_lampiran(koneksi, 1, actor_role="PM", actor_id=1)
        tugas.hapus_tugas(koneksi, "T910", actor_role="PM", actor_id=1)

        self.assertEqual(mock_audit.call_count, 6)
        # Hapus tugas harus mencatat task_id=None agar lolos FK change_history
        self.assertIsNone(mock_audit.call_args[0][1])

    @patch("planpulse.services.audit.tambah_history", return_value=1)
    def test_catat_perubahan_menulis_db_dan_log_file(
        self, mock_tambah_history: MagicMock
    ) -> None:
        koneksi = MagicMock()
        with tempfile.TemporaryDirectory() as tmp:
            log_file = Path(tmp) / "app.log"
            with patch("planpulse.services.audit.LOG_PATH", str(log_file)):
                rows = audit.catat_perubahan(koneksi, "T001", 1, "Update status")
                self.assertEqual(rows, 1)
                mock_tambah_history.assert_called_once_with(
                    koneksi, "T001", 1, "Update status"
                )
                isi = log_file.read_text(encoding="utf-8")
                self.assertIn("[User 1] [Task T001] Update status", isi)

    @patch("planpulse.services.audit.ambil_semua_history", return_value=[(1, "PM", "T1", "x", "now")])
    def test_tampilkan_riwayat_hanya_pm_dan_admin_dan_tanpa_mutasi(
        self, _mock_history: MagicMock
    ) -> None:
        koneksi = MagicMock()
        self.assertEqual(len(audit.tampilkan_riwayat(koneksi, actor_role="PM")), 1)
        self.assertEqual(len(audit.tampilkan_riwayat(koneksi, actor_role="ADMIN")), 1)
        for role_ditolak in ("PIC", "KOORDINATOR", "IT"):
            with self.assertRaises(PermissionError):
                audit.tampilkan_riwayat(koneksi, actor_role=role_ditolak)

        # Pastikan service audit tidak menyediakan fungsi ubah/hapus riwayat
        self.assertFalse(hasattr(audit, "hapus_riwayat"))
        self.assertFalse(hasattr(audit, "ubah_riwayat"))


if __name__ == "__main__":
    unittest.main()
