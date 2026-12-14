"""Unit test Epic 6: ekspor CSV (PP-061), ekspor PDF (PP-062), dan bukti/riwayat ADMIN (PP-063)."""

from __future__ import annotations

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd

from planpulse.cli import menu_admin
from planpulse.services import laporan, tugas

_ADA_FPDF = importlib.util.find_spec("fpdf") is not None


class TestEksporCsvPP061(unittest.TestCase):
    """Menguji ekspor CSV ke data/exports/ dan pencatatan metadata reports (PP-061)."""

    @patch("planpulse.services.laporan.tambah_report", return_value=1)
    @patch("planpulse.services.laporan.ambil_satu_event_id", return_value="EV001")
    @patch(
        "planpulse.services.laporan.ambil_data_laporan_progres",
        return_value=[
            ("T001", "Siapkan venue", "Selesai", "Acara", "PIC Raihan", "2026-12-20"),
            ("T002", "Cetak banner", "Belum Dimulai", "Humas", "PIC Sinta", "2026-12-22"),
        ],
    )
    def test_ekspor_csv_header_sesuai_dan_tidak_menimpa_file_lama(
        self,
        _mock_data: MagicMock,
        _mock_event: MagicMock,
        mock_tambah_report: MagicMock,
    ) -> None:
        koneksi = MagicMock()
        cwd_asal = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                path1 = laporan.ekspor_csv(
                    koneksi, "Progres", dibuat_oleh=1, actor_role="ADMIN"
                )
                path2 = laporan.ekspor_csv(
                    koneksi, "Progres", dibuat_oleh=1, actor_role="PM"
                )

                self.assertNotEqual(path1, path2)
                self.assertTrue(Path(path1).is_file())
                self.assertTrue(Path(path2).is_file())
                self.assertIn("exports", Path(path1).parts)

                df_csv = pd.read_csv(path1)
                self.assertEqual(
                    list(df_csv.columns),
                    ["task_id", "nama_tugas", "status", "divisi", "pic", "deadline"],
                )
                self.assertEqual(len(df_csv), 2)
                self.assertEqual(df_csv.iloc[0]["task_id"], "T001")
                self.assertEqual(mock_tambah_report.call_count, 2)
                self.assertEqual(mock_tambah_report.call_args[0][6], "CSV")
            finally:
                os.chdir(cwd_asal)

    @patch("planpulse.services.laporan.ambil_data_laporan_progres", return_value=[])
    def test_ekspor_csv_data_kosong_dan_validasi_tanggal(
        self, _mock_data: MagicMock
    ) -> None:
        koneksi = MagicMock()
        with self.assertRaises(ValueError):
            laporan.ekspor_csv(koneksi, "Progres", actor_role="ADMIN")
        with self.assertRaises(ValueError):
            laporan.susun_laporan(
                koneksi, "Progres", tgl_awal="20-12-2026", actor_role="ADMIN"
            )


class TestEksporPdfPP062(unittest.TestCase):
    """Menguji ekspor tabel ringkasan PDF dengan fpdf2 (PP-062)."""

    @unittest.skipUnless(_ADA_FPDF, "fpdf2 tidak tersedia pada interpreter ini")
    @patch("planpulse.services.laporan.tambah_report", return_value=1)
    @patch("planpulse.services.laporan.ambil_satu_event_id", return_value="EV001")
    @patch(
        "planpulse.services.laporan.ambil_data_laporan_kendala",
        return_value=[
            (
                "I001",
                "T001",
                "Siapkan venue",
                "Acara",
                "PIC Raihan",
                "Tinggi",
                "Ditindaklanjuti",
                "Hubungi vendor cadangan",
            )
        ],
    )
    def test_ekspor_pdf_menghasilkan_file_pdf_valid_dan_tercatat(
        self,
        _mock_data: MagicMock,
        _mock_event: MagicMock,
        mock_tambah_report: MagicMock,
    ) -> None:
        koneksi = MagicMock()
        with tempfile.TemporaryDirectory() as tmp:
            target_pdf = Path(tmp) / "ringkasan_kendala.pdf"
            hasil_path = laporan.ekspor_pdf(
                koneksi,
                "Kendala",
                dibuat_oleh=4,
                path_file=str(target_pdf),
                actor_role="ADMIN",
            )
            self.assertEqual(hasil_path, str(target_pdf))
            isi_bytes = target_pdf.read_bytes()
            self.assertTrue(isi_bytes.startswith(b"%PDF-"))
            self.assertGreater(len(isi_bytes), 500)
            mock_tambah_report.assert_called_once()
            self.assertEqual(mock_tambah_report.call_args[0][6], "PDF")

    @unittest.skipUnless(_ADA_FPDF, "fpdf2 tidak tersedia pada interpreter ini")
    @patch("planpulse.services.laporan.ambil_data_laporan_progres", return_value=[])
    def test_ekspor_pdf_data_kosong_ditolak(self, _mock_data: MagicMock) -> None:
        koneksi = MagicMock()
        with self.assertRaises(ValueError):
            laporan.ekspor_pdf(koneksi, "Progres", actor_role="PM")


class TestBuktiRiwayatAdminPP063(unittest.TestCase):
    """Menguji akses baca-saja ADMIN untuk status, riwayat, dan bukti lampiran (PP-063)."""

    @patch(
        "planpulse.services.laporan.ambil_semua_lampiran_bukti",
        return_value=[(1, "T001", "Siapkan venue", "foto.jpg", "attachments/foto.jpg", "PM", "2026-12-14")],
    )
    @patch(
        "planpulse.services.laporan.ambil_semua_history",
        return_value=[(1, "PM", "Siapkan venue", "Status diubah menjadi Selesai", "2026-12-14")],
    )
    def test_admin_bisa_baca_bukti_dan_riwayat_tapi_ditolak_mutasi(
        self,
        _mock_history: MagicMock,
        _mock_bukti: MagicMock,
    ) -> None:
        koneksi = MagicMock()
        bukti = laporan.tampilkan_bukti(koneksi, actor_role="ADMIN")
        riwayat = laporan.tampilkan_riwayat(koneksi, actor_role="ADMIN")
        self.assertEqual(len(bukti), 1)
        self.assertEqual(len(riwayat), 1)

        with self.assertRaises(PermissionError):
            tugas.ubah_tugas(koneksi, "T001", status="Selesai", actor_role="ADMIN")
        with self.assertRaises(PermissionError):
            tugas.hapus_lampiran(koneksi, 1, actor_role="ADMIN")

    def test_menu_admin_tidak_memiliki_menu_ubah_atau_hapus(self) -> None:
        user_admin = {
            "user_id": 4,
            "nama": "Admin Azka",
            "role": "ADMIN",
            "permissions": {
                "laporan": True,
                "audit_trail": True,
                "ekspor_csv": True,
                "ekspor_pdf": True,
            },
        }
        koneksi = MagicMock()
        with patch("planpulse.cli.menu_admin.minta_pilihan", return_value=0), patch(
            "planpulse.cli.menu_admin.cetak_menu"
        ) as mock_menu:
            menu_admin.jalankan_menu_admin(koneksi, user_admin)
        opsi_tampil = mock_menu.call_args[0][0]
        self.assertEqual(
            opsi_tampil, ["Progres", "Bukti & Riwayat Penyelesaian", "Laporan"]
        )
        for label in opsi_tampil:
            self.assertNotIn("Ubah", label)
            self.assertNotIn("Hapus", label)
            self.assertNotIn("Tambah", label)


if __name__ == "__main__":
    unittest.main()
