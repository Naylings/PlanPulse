import unittest
from planpulse.infrastructure.security import hashPassword, verifyPassword


class TestPasswordHashing(unittest.TestCase):
    """Kumpulan pengujian unit untuk fitur password hashing (PP-020)."""

    def testHashPasswordBerhasil(self) -> None:
        """Memastikan password valid menghasilkan format salt$hash dan bukan plain text."""
        password = "RahasiaUser2026"
        hashed = hashPassword(password)

        self.assertIsInstance(hashed, str)
        self.assertNotEqual(password, hashed)
        self.assertIn("$", hashed)
        self.assertEqual(len(hashed.split("$")), 2)

    def testRandomSaltMenghasilkanHashBerbeda(self) -> None:
        """Memastikan password yang sama menghasilkan hash berbeda karena random salt."""
        password = "PasswordSama123"
        hashPertama = hashPassword(password)
        hashKedua = hashPassword(password)

        self.assertNotEqual(hashPertama, hashKedua)

    def testVerifyPasswordValid(self) -> None:
        """Memastikan verifyPassword mengembalikan True untuk password yang cocok."""
        password = "LoginSukses99!"
        hashed = hashPassword(password)

        hasil = verifyPassword(password, hashed)
        self.assertTrue(hasil)

    def testVerifyPasswordSalah(self) -> None:
        """Memastikan verifyPassword mengembalikan False jika password salah."""
        passwordAsli = "LoginSukses99!"
        passwordSalah = "PasswordKeliru00!"
        hashed = hashPassword(passwordAsli)

        hasil = verifyPassword(passwordSalah, hashed)
        self.assertFalse(hasil)

    def testHashPasswordKosongGagal(self) -> None:
        """Memastikan password kosong atau hanya spasi memicu ValueError."""
        with self.assertRaises(ValueError):
            hashPassword("")

        with self.assertRaises(ValueError):
            hashPassword("   ")

    def testVerifyPasswordFormatRusak(self) -> None:
        """Memastikan format hash yang tidak valid dari database mengembalikan False."""
        self.assertFalse(verifyPassword("Password123", "hash_tanpa_pemisah"))
        self.assertFalse(verifyPassword("Password123", "bukanhex$jugabukanhex"))
        self.assertFalse(verifyPassword("", "a1b2$c3d4"))


if __name__ == "__main__":
    unittest.main()