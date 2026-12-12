"""Unit test untuk modul autentikasi pengguna (PP-021)."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from planpulse.config import ROLE_PERMISSIONS
from planpulse.services.auth import ambil_hak_akses, daftar_akun, login
from planpulse.utils.keamanan import hash_password


class TestAutentikasi(unittest.TestCase):
    """Menguji logika login, pendaftaran akun, dan hak akses pada services/auth.py."""

    @patch("planpulse.services.auth.ambil_user_theo_email")
    def testLoginBerhasil(self, mockAmbilUser: MagicMock) -> None:
        """Login dengan data login yang valid dan akun aktif mengembalikan dict user & hak akses."""
        passwordHash = hash_password("Rahasia123")
        saltTersimpan = passwordHash.split("$")[0]
        mockAmbilUser.return_value = (
            1,
            "Fadli",
            "fadli@planpulse.id",
            passwordHash,
            saltTersimpan,
            "IT",
            None,
            1,
        )

        mockKoneksi = MagicMock()
        dictUser, pesan = login(mockKoneksi, "fadli@planpulse.id", "Rahasia123")

        self.assertEqual(pesan, "[OK] Berhasil login")
        self.assertIsNotNone(dictUser)
        assert dictUser is not None
        self.assertEqual(dictUser["user_id"], 1)
        self.assertEqual(dictUser["nama"], "Fadli")
        self.assertEqual(dictUser["role"], "IT")
        self.assertTrue(dictUser["permissions"]["kelola_akun"])

    @patch("planpulse.services.auth.ambil_user_theo_email")
    def testLoginAkunNonaktifDitolak(self, mockAmbilUser: MagicMock) -> None:
        """Akun yang berstatus nonaktif (aktif = 0) harus ditolak meskipun password benar."""
        passwordHash = hash_password("Rahasia123")
        saltTersimpan = passwordHash.split("$")[0]
        mockAmbilUser.return_value = (
            2,
            "User Nonaktif",
            "nonaktif@planpulse.id",
            passwordHash,
            saltTersimpan,
            "PIC",
            1,
            0,
        )

        mockKoneksi = MagicMock()
        dictUser, pesan = login(mockKoneksi, "nonaktif@planpulse.id", "Rahasia123")

        self.assertIsNone(dictUser)
        self.assertEqual(pesan, "[GAGAL] Akun pengguna tidak aktif.")

    @patch("planpulse.services.auth.ambil_user_theo_email", return_value=None)
    def testLoginEmailTidakTerdaftar(self, mockAmbilUser: MagicMock) -> None:
        """Email yang tidak ditemukan di database mengembalikan pesan gagal."""
        mockKoneksi = MagicMock()
        dictUser, pesan = login(mockKoneksi, "tidakada@planpulse.id", "Rahasia123")

        self.assertIsNone(dictUser)
        self.assertEqual(pesan, "[GAGAL] Email tidak terdaftar.")
        mockAmbilUser.assert_called_once_with(mockKoneksi, "tidakada@planpulse.id")

    @patch("planpulse.services.auth.ambil_user_theo_email")
    def testLoginPasswordSalah(self, mockAmbilUser: MagicMock) -> None:
        """Password yang tidak cocok mengembalikan pesan gagal beserta info batas percobaan."""
        passwordHash = hash_password("PasswordBenar123")
        saltTersimpan = passwordHash.split("$")[0]
        mockAmbilUser.return_value = (
            3,
            "Staf PIC",
            "pic@planpulse.id",
            passwordHash,
            saltTersimpan,
            "PIC",
            2,
            1,
        )

        mockKoneksi = MagicMock()
        dictUser, pesan = login(mockKoneksi, "pic@planpulse.id", "PasswordSalah")

        self.assertIsNone(dictUser)
        self.assertEqual(pesan, "[GAGAL] Email atau password salah. Maksimal 3 percobaan.")

    @patch("planpulse.services.auth.ambil_user_theo_email")
    def testLoginInputKosongTidakMenyentuhDatabase(
        self, mockAmbilUser: MagicMock
    ) -> None:
        """Input email atau password kosong langsung ditolak sebelum query ke database."""
        mockKoneksi = MagicMock()

        userKosongEmail, pesanEmail = login(mockKoneksi, "   ", "Rahasia123")
        self.assertIsNone(userKosongEmail)
        self.assertIn("[GAGAL]", pesanEmail)

        userKosongPass, pesanPass = login(mockKoneksi, "fadli@planpulse.id", "")
        self.assertIsNone(userKosongPass)
        self.assertIn("[GAGAL]", pesanPass)

        mockAmbilUser.assert_not_called()

    @patch("planpulse.services.auth.tambah_user", return_value=1)
    @patch("planpulse.services.auth.cek_email_terdaftar", return_value=False)
    def testDaftarAkunBerhasil(
        self, mockCekEmail: MagicMock, mockTambahUser: MagicMock
    ) -> None:
        """Pendaftaran akun baru menyimpan password dalam format salt$hash bukan teks biasa."""
        mockKoneksi = MagicMock()
        affectedRows = daftar_akun(
            mockKoneksi,
            nama="Koordinator Baru",
            email="koor@planpulse.id",
            password="PasswordAman123",
            role="KOORDINATOR",
            division_id=1,
        )

        self.assertEqual(affectedRows, 1)
        mockCekEmail.assert_called_once_with(mockKoneksi, "koor@planpulse.id")
        argsTambah = mockTambahUser.call_args[0]
        passwordHashTersimpan = argsTambah[3]
        saltTersimpan = argsTambah[4]
        self.assertNotEqual(passwordHashTersimpan, "PasswordAman123")
        self.assertTrue(passwordHashTersimpan.startswith(f"{saltTersimpan}$"))

    @patch("planpulse.services.auth.cek_email_terdaftar", return_value=True)
    def testDaftarAkunGagalDuplikatAtauInputInvalid(
        self, mockCekEmail: MagicMock
    ) -> None:
        """Pendaftaran ditolak dengan ValueError jika email duplikat, format salah, atau role asing."""
        mockKoneksi = MagicMock()

        with self.assertRaises(ValueError):
            daftar_akun(
                mockKoneksi,
                nama="Duplikat",
                email="sudahada@planpulse.id",
                password="PasswordAman123",
                role="PIC",
            )

        mockCekEmail.return_value = False
        with self.assertRaises(ValueError):
            daftar_akun(
                mockKoneksi,
                nama="Format Salah",
                email="email-tanpa-domain",
                password="PasswordAman123",
                role="PIC",
            )

        with self.assertRaises(ValueError):
            daftar_akun(
                mockKoneksi,
                nama="Role Asing",
                email="valid@planpulse.id",
                password="PasswordAman123",
                role="GUEST",
            )

    def testAmbilHakAksesTidakMemutasiConfig(self) -> None:
        """Perubahan pada dictionary hak akses hasil return tidak mengubah ROLE_PERMISSIONS asli."""
        izinPic = ambil_hak_akses("PIC")
        self.assertTrue(izinPic["update_status"])
        self.assertFalse(izinPic["kelola_event"])

        izinPic["kelola_event"] = True
        self.assertFalse(ROLE_PERMISSIONS["PIC"]["kelola_event"])
        self.assertEqual(ambil_hak_akses("ROLE_TIDAK_DIKENAL"), {})


if __name__ == "__main__":
    unittest.main()