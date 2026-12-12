"""Unit test modul validasi input (PP-014)."""

from __future__ import annotations

import unittest

from planpulse.utils.validators import (
    validasi_bukan_kosong,
    validasi_email,
    validasi_jenis_laporan,
    validasi_nilai_dalam_tuple,
    validasi_prioritas,
    validasi_role,
    validasi_status_tugas,
    validasi_tanggal_YYYY_MM_DD,
    validasi_urgensi,
)


class TestValidators(unittest.TestCase):
    """Menguji semua fungsi validasi di utils/validators.py."""

    def testValidasiBukanKosong(self) -> None:
        """String non-kosong valid; None, string kosong, dan spasi saja ditolak."""
        isValid, pesan = validasi_bukan_kosong("PlanPulse", "nama")
        self.assertTrue(isValid)
        self.assertIsNone(pesan)

        for nilaiInvalid in (None, "", "   ", "\t\n"):
            with self.subTest(nilai=nilaiInvalid):
                isValid, pesan = validasi_bukan_kosong(nilaiInvalid, "judul")
                self.assertFalse(isValid)
                self.assertEqual(pesan, "judul tidak boleh kosong.")

    def testValidasiEmail(self) -> None:
        """Email berformat valid atau None diterima; format tanpa @ atau domain ditolak."""
        for emailValid in (None, "fadli@student.upi.edu", "admin.it@planpulse.id"):
            with self.subTest(email=emailValid):
                isValid, pesan = validasi_email(emailValid)
                self.assertTrue(isValid)
                self.assertIsNone(pesan)

        for emailInvalid in ("fadlistudent.upi.edu", "fadli@localhost", "fadli @upi.edu", "@upi.edu"):
            with self.subTest(email=emailInvalid):
                isValid, pesan = validasi_email(emailInvalid)
                self.assertFalse(isValid)
                self.assertIn("Format email tidak valid", pesan or "")

    def testValidasiTanggalYyyyMmDd(self) -> None:
        """Tanggal berformat YYYY-MM-DD valid atau None diterima; format salah ditolak."""
        for tanggalValid in (None, "2026-12-12", "2026-01-01"):
            with self.subTest(tanggal=tanggalValid):
                isValid, pesan = validasi_tanggal_YYYY_MM_DD(tanggalValid, "deadline")
                self.assertTrue(isValid)
                self.assertIsNone(pesan)

        for tanggalInvalid in ("12-12-2026", "2026/12/12", "2026-02-30", "bukan-tanggal"):
            with self.subTest(tanggal=tanggalInvalid):
                isValid, pesan = validasi_tanggal_YYYY_MM_DD(tanggalInvalid, "deadline")
                self.assertFalse(isValid)
                self.assertIn("deadline harus format YYYY-MM-DD", pesan or "")

    def testValidasiNilaiDalamTuple(self) -> None:
        """Nilai di dalam tuple baku diterima; nilai di luar tuple ditolak."""
        tuplePilihan = ("Opsi A", "Opsi B")

        isValid, pesan = validasi_nilai_dalam_tuple("Opsi A", tuplePilihan, "pilihan")
        self.assertTrue(isValid)
        self.assertIsNone(pesan)

        isValidNone, pesanNone = validasi_nilai_dalam_tuple(None, tuplePilihan, "pilihan")
        self.assertTrue(isValidNone)
        self.assertIsNone(pesanNone)

        isValidInvalid, pesanInvalid = validasi_nilai_dalam_tuple(
            "Opsi C", tuplePilihan, "pilihan"
        )
        self.assertFalse(isValidInvalid)
        self.assertIn("pilihan harus salah satu dari", pesanInvalid or "")

    def testValidasiRole(self) -> None:
        """Lima role baku dan None diterima; role asing atau huruf kecil ditolak."""
        for roleValid in (None, "PM", "KOORDINATOR", "PIC", "ADMIN", "IT"):
            with self.subTest(role=roleValid):
                isValid, pesan = validasi_role(roleValid)
                self.assertTrue(isValid)
                self.assertIsNone(pesan)

        for roleInvalid in ("SUPERADMIN", "pm", "GUEST", ""):
            with self.subTest(role=roleInvalid):
                isValid, pesan = validasi_role(roleInvalid)
                self.assertFalse(isValid)
                self.assertIn("Role harus salah satu dari", pesan or "")

    def testValidasiPrioritasDanUrgensi(self) -> None:
        """Nilai Rendah, Sedang, Tinggi, dan None diterima; nilai lain ditolak."""
        for nilaiValid in (None, "Rendah", "Sedang", "Tinggi"):
            with self.subTest(nilai=nilaiValid):
                validPrio, pesanPrio = validasi_prioritas(nilaiValid)
                validUrg, pesanUrg = validasi_urgensi(nilaiValid)
                self.assertTrue(validPrio)
                self.assertIsNone(pesanPrio)
                self.assertTrue(validUrg)
                self.assertIsNone(pesanUrg)

        validPrioInvalid, pesanPrioInvalid = validasi_prioritas("Mendesak")
        self.assertFalse(validPrioInvalid)
        self.assertIn("Prioritas harus salah satu dari", pesanPrioInvalid or "")

        validUrgInvalid, pesanUrgInvalid = validasi_urgensi("Kritis")
        self.assertFalse(validUrgInvalid)
        self.assertIn("Urgensi harus salah satu dari", pesanUrgInvalid or "")

    def testValidasiStatusTugas(self) -> None:
        """Empat status baku tugas dan None diterima; status asing ditolak."""
        statusBaku = ("Belum Dimulai", "Sedang Dikerjakan", "Selesai", "Tertunda")
        for statusValid in (None, *statusBaku):
            with self.subTest(status=statusValid):
                isValid, pesan = validasi_status_tugas(statusValid)
                self.assertTrue(isValid)
                self.assertIsNone(pesan)

        isValidInvalid, pesanInvalid = validasi_status_tugas("Dibatalkan")
        self.assertFalse(isValidInvalid)
        self.assertIn("Status tugas harus salah satu dari", pesanInvalid or "")

    def testValidasiJenisLaporan(self) -> None:
        """Tiga jenis laporan baku dan None diterima; jenis asing ditolak."""
        for jenisValid in (None, "Progres", "Kendala", "Tugas Selesai"):
            with self.subTest(jenis=jenisValid):
                isValid, pesan = validasi_jenis_laporan(jenisValid)
                self.assertTrue(isValid)
                self.assertIsNone(pesan)

        isValidInvalid, pesanInvalid = validasi_jenis_laporan("Keuangan")
        self.assertFalse(isValidInvalid)
        self.assertIn("Jenis laporan harus salah satu dari", pesanInvalid or "")


if __name__ == "__main__":
    unittest.main()