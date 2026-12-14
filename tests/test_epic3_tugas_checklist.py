"""Unit test Epic 3: buat/ubah tugas (PP-031), checklist (PP-032), lampiran (PP-033), dan tugas PIC (PP-034)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from planpulse.repositories import task_repo
from planpulse.services import tugas


class TestUbahTugasDanValidasiPP031(unittest.TestCase):
    """Menguji buat_tugas dan ubah_tugas termasuk proteksi divisi Koordinator (PP-031)."""

    def test_ubah_task_repo_menerima_semua_parameter_opsional(self) -> None:
        koneksi = MagicMock()
        koneksi.update.return_value = 1
        rows = task_repo.ubah_task(
            koneksi,
            "T001",
            nama="Venue Baru",
            deskripsi="Update deskripsi",
            prioritas="Tinggi",
            status="Sedang Dikerjakan",
            event_id="EV002",
            division_id="D002",
            pic_id=7,
            deadline="2026-12-30",
        )
        self.assertEqual(rows, 1)
        query, params = koneksi.update.call_args[0]
        self.assertIn("event_id = ?", query)
        self.assertIn("division_id = ?", query)
        self.assertIn("pic_id = ?", query)
        self.assertIn("deadline = ?", query)
        self.assertEqual(params[-1], "T001")

    @patch("planpulse.services.tugas.ambil_status_aktif_user", return_value=("PIC", 1))
    @patch("planpulse.services.tugas.tambah_task", return_value=1)
    def test_buat_tugas_mengizinkan_deskripsi_kosong(
        self, mock_tambah_task: MagicMock, _mock_pic: MagicMock
    ) -> None:
        koneksi = MagicMock()
        rows = tugas.buat_tugas(
            koneksi,
            "T950",
            "Tugas Tanpa Deskripsi",
            "",
            "EV001",
            "D001",
            3,
            "2026-12-25",
            "Sedang",
            actor_role="PM",
        )
        self.assertEqual(rows, 1)
        self.assertEqual(mock_tambah_task.call_args[0][3], "")

    @patch(
        "planpulse.services.tugas.ambil_task_theo_id",
        return_value=("T003", "Nama", "Desc", "EV001", "D002", 7, None, "Rendah", "Belum Dimulai"),
    )
    def test_koordinator_tidak_bisa_bypass_divisi_saat_ubah_tugas(
        self, _mock_ambil: MagicMock
    ) -> None:
        koneksi = MagicMock()
        with self.assertRaises(PermissionError):
            tugas.ubah_tugas(
                koneksi,
                "T003",
                nama="Dibajak",
                division_id="D001",
                actor_role="KOORDINATOR",
                actor_division_id="D001",
            )


class TestChecklistTugasPP032(unittest.TestCase):
    """Menguji checklist tugas bebas dan perhitungan persentase selesai (PP-032)."""

    @patch(
        "planpulse.services.tugas.ambil_checklist_theo_task",
        return_value=[(1, "A", 1), (2, "B", 0), (3, "C", 1), (4, "D", 0)],
    )
    def test_hitung_persentase_checklist(self, _mock_cl: MagicMock) -> None:
        koneksi = MagicMock()
        self.assertEqual(tugas.hitung_persentase_checklist(koneksi, "T001"), 50)

    @patch("planpulse.services.tugas.ambil_checklist_theo_task", return_value=[])
    def test_hitung_persentase_checklist_kosong(self, _mock_cl: MagicMock) -> None:
        koneksi = MagicMock()
        self.assertEqual(tugas.hitung_persentase_checklist(koneksi, "T001"), 0)

    def test_tambah_checklist_menolak_item_kosong(self) -> None:
        koneksi = MagicMock()
        with self.assertRaises(ValueError):
            tugas.tambah_checklist(koneksi, "T001", "   ", actor_role="PM")


class TestBukaLampiranDanDetailPicPP033PP034(unittest.TestCase):
    """Menguji buka_lampiran (PP-033) dan detail_tugas_pic (PP-034)."""

    def test_buka_lampiran_berhasil_dan_file_hilang_ditolak(self) -> None:
        koneksi = MagicMock()
        with tempfile.TemporaryDirectory() as tmp:
            berkas = Path(tmp) / "bukti.txt"
            berkas.write_bytes(b"bukti-ok")
            with patch(
                "planpulse.services.tugas.ambil_attachment_theo_id",
                return_value=(1, "T001", "bukti.txt", str(berkas)),
            ):
                self.assertEqual(tugas.buka_lampiran(koneksi, 1), b"bukti-ok")

            with (
                patch(
                    "planpulse.services.tugas.ambil_attachment_theo_id",
                    return_value=(2, "T001", "hilang.txt", str(Path(tmp) / "hilang.txt")),
                ),
                self.assertRaises(FileNotFoundError),
            ):
                tugas.buka_lampiran(koneksi, 2)

        with (
            patch("planpulse.services.tugas.ambil_attachment_theo_id", return_value=None),
            self.assertRaises(FileNotFoundError),
        ):
            tugas.buka_lampiran(koneksi, 99)

    def test_detail_tugas_pic_terbatas_pada_pemilik(self) -> None:
        koneksi = MagicMock()
        row_pic3 = ("T001", "Siapkan venue", "Desc", "EV001", "D001", 3, "2026-12-20", "Tinggi", "Belum Dimulai", "PIC Raihan", "Acara")
        with patch(
            "planpulse.services.tugas.ambil_task_pic_theo_id",
            side_effect=lambda _db, tid, pid: row_pic3 if (tid, pid) == ("T001", 3) else None,
        ):
            self.assertEqual(tugas.detail_tugas_pic(koneksi, "T001", 3), row_pic3)
            self.assertIsNone(tugas.detail_tugas_pic(koneksi, "T001", 7))


if __name__ == "__main__":
    unittest.main()
