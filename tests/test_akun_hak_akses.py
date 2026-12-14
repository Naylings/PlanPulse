"""Unit test modul kelola akun, role_permissions, dan penegakan hak akses (PP-022, PP-023, PP-024)."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from planpulse.cli.tampilan import saring_opsi_menu
from planpulse.services import audit, event_divisi, laporan, status_kendala, tugas
from planpulse.services.akun import (
    atur_hak_akses,
    nonaktifkan_akun,
    tambah_akun,
    ubah_akun,
    ubah_role_dan_permission,
)
from planpulse.services.auth import ambil_hak_akses, login
from planpulse.utils.keamanan import hash_password


class TestKelolaAkunPP022(unittest.TestCase):
    """Menguji proses 1.2: tambah, ubah, dan nonaktifkan akun (PP-022)."""

    @patch("planpulse.services.akun.catat_perubahan")
    @patch("planpulse.services.akun.tambah_user", return_value=1)
    @patch("planpulse.services.akun.cek_email_terdaftar", return_value=False)
    def test_tambah_akun_it_berhasil_dan_password_terhash(
        self,
        mock_cek_email: MagicMock,
        mock_tambah_user: MagicMock,
        mock_audit: MagicMock,
    ) -> None:
        koneksi = MagicMock()
        rows = tambah_akun(
            koneksi,
            nama="Staf Baru",
            email="staf@planpulse.test",
            password="Rahasia123",
            role="PIC",
            division_id="D001",
            actor_id=5,
            actor_role="IT",
        )
        self.assertEqual(rows, 1)
        mock_cek_email.assert_called_once_with(koneksi, "staf@planpulse.test")
        args = mock_tambah_user.call_args[0]
        self.assertNotEqual(args[3], "Rahasia123")
        self.assertTrue(args[3].startswith(f"{args[4]}$"))
        mock_audit.assert_called_once()

    @patch("planpulse.services.akun.cek_email_terdaftar", return_value=True)
    def test_tambah_akun_duplikat_dan_non_it_ditolak(
        self, _mock_cek_email: MagicMock
    ) -> None:
        koneksi = MagicMock()
        with self.assertRaises(ValueError):
            tambah_akun(
                koneksi,
                nama="Duplikat",
                email="ada@planpulse.test",
                password="Rahasia123",
                role="PIC",
                actor_id=5,
                actor_role="IT",
            )
        with self.assertRaises(PermissionError):
            tambah_akun(
                koneksi,
                nama="Tanpa Izin",
                email="baru@planpulse.test",
                password="Rahasia123",
                role="PIC",
                actor_id=1,
                actor_role="PM",
            )

    @patch("planpulse.services.akun.catat_perubahan")
    @patch("planpulse.services.akun.ubah_user", return_value=1)
    @patch(
        "planpulse.services.akun.ambil_user_theo_email",
        return_value=(99, "Lain", "dipakai@planpulse.test", "h", "s", "PIC", "D001", 1),
    )
    def test_ubah_akun_tolak_email_milik_user_lain(
        self,
        _mock_ambil_email: MagicMock,
        mock_ubah_user: MagicMock,
        _mock_audit: MagicMock,
    ) -> None:
        koneksi = MagicMock()
        with self.assertRaises(ValueError):
            ubah_akun(
                koneksi,
                user_id=3,
                email="dipakai@planpulse.test",
                actor_id=5,
                actor_role="IT",
            )
        mock_ubah_user.assert_not_called()

    @patch("planpulse.services.akun.catat_perubahan")
    @patch("planpulse.services.akun.nonaktifkan_user", return_value=1)
    @patch("planpulse.services.akun.hitung_user_aktif", return_value=2)
    @patch("planpulse.services.akun.ambil_status_aktif_user", return_value=("PIC", 1))
    def test_nonaktifkan_akun_berhasil_dan_tolak_akun_terakhir(
        self,
        _mock_status: MagicMock,
        mock_hitung: MagicMock,
        mock_nonaktif: MagicMock,
        mock_audit: MagicMock,
    ) -> None:
        koneksi = MagicMock()
        rows = nonaktifkan_akun(koneksi, user_id=3, actor_id=5, actor_role="IT")
        self.assertEqual(rows, 1)
        mock_nonaktif.assert_called_once_with(koneksi, 3)
        mock_audit.assert_called_once()

        mock_hitung.return_value = 1
        with self.assertRaises(ValueError):
            nonaktifkan_akun(koneksi, user_id=5, actor_id=5, actor_role="IT")


class TestRolePermissionsPP023(unittest.TestCase):
    """Menguji proses 1.3: ubah role, tabel role_permissions, dan efek ke menu login."""

    @patch("planpulse.services.akun.catat_perubahan")
    @patch("planpulse.services.akun.ubah_user", return_value=1)
    def test_ubah_role_dan_atur_hak_akses(
        self, mock_ubah_user: MagicMock, mock_audit: MagicMock
    ) -> None:
        koneksi = MagicMock()
        self.assertEqual(
            ubah_role_dan_permission(
                koneksi, user_id=3, role_baru="KOORDINATOR", actor_id=5, actor_role="IT"
            ),
            1,
        )
        mock_ubah_user.assert_called_once_with(koneksi, 3, role="KOORDINATOR")
        self.assertEqual(mock_audit.call_count, 1)

        with self.assertRaises(PermissionError):
            ubah_role_dan_permission(
                koneksi, user_id=3, role_baru="PM", actor_id=3, actor_role="PIC"
            )

    @patch("planpulse.services.akun.catat_perubahan")
    @patch("planpulse.services.akun.hapus_role_permission", return_value=1)
    @patch("planpulse.services.akun.tambah_role_permission", return_value=1)
    def test_atur_hak_akses_tambah_hapus_dan_validasi(
        self,
        mock_tambah_perm: MagicMock,
        mock_hapus_perm: MagicMock,
        mock_audit: MagicMock,
    ) -> None:
        koneksi = MagicMock()
        self.assertEqual(
            atur_hak_akses(
                koneksi,
                role="PIC",
                fitur="dashboard",
                aktif=True,
                actor_id=5,
                actor_role="IT",
            ),
            1,
        )
        mock_tambah_perm.assert_called_once_with(koneksi, "PIC", "dashboard")

        self.assertEqual(
            atur_hak_akses(
                koneksi,
                role="ADMIN",
                fitur="laporan",
                aktif=False,
                actor_id=5,
                actor_role="IT",
            ),
            1,
        )
        mock_hapus_perm.assert_called_once_with(koneksi, "ADMIN", "laporan")
        self.assertEqual(mock_audit.call_count, 2)

        with self.assertRaises(ValueError):
            atur_hak_akses(
                koneksi,
                role="PIC",
                fitur="fitur_tidak_ada",
                aktif=True,
                actor_id=5,
                actor_role="IT",
            )

    @patch("planpulse.services.auth.ambil_permissions_role", return_value=["audit_trail"])
    @patch("planpulse.services.auth.hitung_total_role_permissions", return_value=5)
    @patch("planpulse.services.auth.ambil_user_theo_email")
    def test_perubahan_role_permissions_mempengaruhi_login_dan_menu(
        self,
        mock_ambil_user: MagicMock,
        _mock_total: MagicMock,
        _mock_perms_role: MagicMock,
    ) -> None:
        pw_hash = hash_password("Rahasia123")
        mock_ambil_user.return_value = (
            4,
            "Admin",
            "admin@planpulse.test",
            pw_hash,
            pw_hash.split("$")[0],
            "ADMIN",
            None,
            1,
        )
        koneksi = MagicMock()
        user, _pesan = login(koneksi, "admin@planpulse.test", "Rahasia123")
        self.assertIsNotNone(user)
        assert user is not None
        self.assertTrue(user["permissions"]["audit_trail"])
        self.assertFalse(user["permissions"]["laporan"])

        daftar_menu = [
            ("Progres", None, "progres"),
            ("Bukti & Riwayat", "audit_trail", "bukti_riwayat"),
            ("Laporan", "laporan", "laporan"),
        ]
        opsi_aktif = saring_opsi_menu(user, daftar_menu)
        self.assertEqual(
            [item[2] for item in opsi_aktif], ["progres", "bukti_riwayat"]
        )
        self.assertEqual(ambil_hak_akses("ADMIN", koneksi)["laporan"], False)


class TestPenegakanHakAksesServicesPP024(unittest.TestCase):
    """Menguji penegakan hak akses di seluruh services sensitif (PP-024)."""

    def test_pic_tidak_dapat_membuka_laporan_atau_audit_atau_kelola_tugas(self) -> None:
        koneksi = MagicMock()
        with self.assertRaises(PermissionError):
            laporan.susun_laporan(koneksi, "Progres", actor_role="PIC")
        with self.assertRaises(PermissionError):
            laporan.ekspor_csv(koneksi, "Progres", actor_role="PIC")
        with self.assertRaises(PermissionError):
            laporan.ekspor_pdf(koneksi, "Progres", actor_role="PIC")
        with self.assertRaises(PermissionError):
            laporan.tampilkan_bukti(koneksi, actor_role="PIC")
        with self.assertRaises(PermissionError):
            laporan.tampilkan_riwayat(koneksi, actor_role="PIC")
        with self.assertRaises(PermissionError):
            audit.tampilkan_riwayat(koneksi, actor_role="PIC")
        with self.assertRaises(PermissionError):
            tugas.buat_tugas(
                koneksi,
                "T901",
                "Uji",
                "Desc",
                "EV001",
                "D001",
                3,
                "2026-12-20",
                "Tinggi",
                actor_role="PIC",
            )
        with self.assertRaises(PermissionError):
            status_kendala.tindak_lanjut(
                koneksi, "I001", 3, "Keputusan", actor_role="PIC"
            )

    def test_admin_tidak_dapat_mengubah_data_tugas_event_atau_kendala(self) -> None:
        koneksi = MagicMock()
        with self.assertRaises(PermissionError):
            tugas.buat_tugas(
                koneksi,
                "T902",
                "Uji",
                "Desc",
                "EV001",
                "D001",
                3,
                "2026-12-20",
                "Tinggi",
                actor_role="ADMIN",
            )
        with self.assertRaises(PermissionError):
            tugas.ubah_tugas(koneksi, "T001", nama="Baru", actor_role="ADMIN")
        with self.assertRaises(PermissionError):
            tugas.hapus_tugas(koneksi, "T001", actor_role="ADMIN")
        with self.assertRaises(PermissionError):
            tugas.tambah_checklist(koneksi, "T001", "Item", actor_role="ADMIN")
        with self.assertRaises(PermissionError):
            tugas.ubah_checklist(koneksi, "T001", 1, True, actor_role="ADMIN")
        with self.assertRaises(PermissionError):
            tugas.tambah_lampiran(
                koneksi, "T001", "a.txt", "attachments/a.txt", 4, actor_role="ADMIN"
            )
        with self.assertRaises(PermissionError):
            tugas.hapus_lampiran(koneksi, 1, actor_role="ADMIN")
        with self.assertRaises(PermissionError):
            status_kendala.catat_kendala(
                koneksi, "T001", 4, "Kendala", "Tinggi", actor_role="ADMIN"
            )
        with self.assertRaises(PermissionError):
            status_kendala.tindak_lanjut(
                koneksi, "I001", 4, "Keputusan", actor_role="ADMIN"
            )
        with self.assertRaises(PermissionError):
            event_divisi.tambah_event(
                koneksi, "EV901", "Event", "2026-12-20", actor_id=4, actor_role="ADMIN"
            )

    @patch(
        "planpulse.services.tugas.ambil_status_aktif_user",
        return_value=("PIC", 1),
    )
    @patch("planpulse.services.tugas.tambah_task", return_value=1)
    def test_koordinator_hanya_kelola_tugas_divisinya(
        self,
        mock_tambah_task: MagicMock,
        mock_ambil_status_aktif_user: MagicMock,
    ) -> None:
        koneksi = MagicMock()
        self.assertEqual(
            tugas.buat_tugas(
                koneksi,
                "T903",
                "Tugas Divisi Sendiri",
                "Desc",
                "EV001",
                "D001",
                3,
                "2026-12-20",
                "Sedang",
                actor_role="KOORDINATOR",
                actor_division_id="D001",
            ),
            1,
        )
        mock_tambah_task.assert_called_once()

        with self.assertRaises(PermissionError):
            tugas.buat_tugas(
                koneksi,
                "T904",
                "Tugas Divisi Lain",
                "Desc",
                "EV001",
                "D002",
                7,
                "2026-12-20",
                "Sedang",
                actor_role="KOORDINATOR",
                actor_division_id="D001",
            )


class TestKelolaEventDivisiPP030(unittest.TestCase):
    """Menguji validasi kelola event dan divisi (PP-030)."""

    def test_ubah_event_menolak_nama_kosong(self) -> None:
        koneksi = MagicMock()

        with patch(
            "planpulse.services.event_divisi.repo_ubah_event"
        ) as mock_ubah:
            with self.assertRaises(ValueError):
                event_divisi.ubah_event(
                    koneksi,
                    "EV01",
                    nama_event="   ",
                )

        mock_ubah.assert_not_called()

    def test_ubah_divisi_menolak_nama_kosong(self) -> None:
        koneksi = MagicMock()

        with patch(
            "planpulse.services.event_divisi.repo_ubah_divisi"
        ) as mock_ubah:
            with self.assertRaises(ValueError):
                event_divisi.ubah_divisi(
                    koneksi,
                    "D01",
                    nama_divisi="   ",
                )

        mock_ubah.assert_not_called()

    def test_tambah_divisi_menolak_koordinator_tidak_aktif(self) -> None:
        koneksi = MagicMock()

        with patch(
            "planpulse.services.event_divisi.ambil_status_aktif_user",
            return_value=("KOORDINATOR", False),
        ):
            with self.assertRaises(ValueError):
                event_divisi.tambah_divisi(
                    koneksi,
                    "D01",
                    "Acara",
                    coordinator_id=2,
                )

    def test_tambah_divisi_menolak_user_bukan_koordinator(self) -> None:
        koneksi = MagicMock()

        with patch(
            "planpulse.services.event_divisi.ambil_status_aktif_user",
            return_value=("PIC", True),
        ):
            with self.assertRaises(ValueError):
                event_divisi.tambah_divisi(
                    koneksi,
                    "D01",
                    "Acara",
                    coordinator_id=3,
                )


if __name__ == "__main__":
    unittest.main()
