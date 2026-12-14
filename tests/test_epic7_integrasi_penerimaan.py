"""Uji integrasi CLI menyeluruh (PP-072), keseragaman umpan balik (PP-071), dan penerimaan 12 FR (PP-073)."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

from planpulse.cli import menu_utama, tampilan
from planpulse.services import (
    akun,
    audit,
    auth,
    event_divisi,
    laporan,
    monitoring,
    notifikasi,
    status_kendala,
    tugas,
)
from planpulse.utils.keamanan import hash_password

_ADA_FPDF = importlib.util.find_spec("fpdf") is not None


class TestFeedbackDanIntegrasiCliPP071PP072(unittest.TestCase):
    """Menguji keseragaman pesan [OK]/[GAGAL] (PP-071) dan router menu_utama ke semua role (PP-072)."""

    def test_cetak_ok_dan_gagal_tidak_ganda_prefix(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            tampilan.cetak_ok("Simpan berhasil")
            tampilan.cetak_ok("[OK] Sudah berawalan")
            tampilan.cetak_gagal("Input salah")
            tampilan.cetak_gagal("[GAGAL] Tidak berwenang")
        baris = buf.getvalue().strip().splitlines()
        self.assertEqual(
            baris,
            [
                "[OK] Simpan berhasil",
                "[OK] Sudah berawalan",
                "[GAGAL] Input salah",
                "[GAGAL] Tidak berwenang",
            ],
        )

    def test_integrasi_cli_login_router_lima_role_dan_batas_3x_gagal(self) -> None:
        koneksi_mock = MagicMock()
        koneksi_mock.sambungkan.return_value = True

        # 3x login gagal harus kembali ke menu awal tanpa masuk menu role
        with (
            patch("planpulse.cli.menu_utama.load_config", return_value={}),
            patch("planpulse.cli.menu_utama.KoneksiMariaDB", return_value=koneksi_mock),
            patch(
                "planpulse.cli.menu_utama.login",
                return_value=(None, "[GAGAL] Email atau password salah."),
            ),
            patch(
                "builtins.input",
                side_effect=["1", "a@test", "s1", "a@test", "s2", "a@test", "s3", "0"],
            ),
        ):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                menu_utama.jalankan_aplikasi()
            keluaran = buf.getvalue()
            self.assertIn("[GAGAL] Batas percobaan login (3x) terlampaui", keluaran)
            koneksi_mock.tutup_koneksi.assert_called_once()

        # Setiap role yang berhasil login diarahkan ke menu masing-masing lalu logout bersih
        role_ke_menu = (
            ("PM", "planpulse.cli.menu_utama.jalankan_menu_pm"),
            ("KOORDINATOR", "planpulse.cli.menu_utama.jalankan_menu_koordinator"),
            ("PIC", "planpulse.cli.menu_utama.jalankan_menu_pic"),
            ("ADMIN", "planpulse.cli.menu_utama.jalankan_menu_admin"),
            ("IT", "planpulse.cli.menu_utama.jalankan_menu_it"),
        )
        for role, target_menu in role_ke_menu:
            user_sesi = {
                "user_id": 1,
                "nama": f"User {role}",
                "email": f"{role.lower()}@planpulse.test",
                "role": role,
                "division_id": "D001",
                "permissions": auth.ambil_hak_akses(role),
            }
            with (
                patch("planpulse.cli.menu_utama.tampilkan_notifikasi_login"),
                patch(target_menu) as mock_menu,
            ):
                menu_utama._arahkan_menu_role(koneksi_mock, user_sesi)
                mock_menu.assert_called_once_with(koneksi_mock, user_sesi)


class TestPenerimaan12FrDanHakAksesPP073(unittest.TestCase):
    """Satu skenario penerimaan terverifikasi untuk masing-masing FR-01..FR-12 (PP-073)."""

    def test_fr01_dashboard_progres(self) -> None:
        koneksi = MagicMock()
        with (
            patch(
                "planpulse.services.monitoring.ambil_status_tasks",
                return_value=[("Selesai",), ("Belum Dimulai",)],
            ),
            patch(
                "planpulse.services.monitoring.ambil_status_divisi_tasks",
                return_value=[("Acara", "Selesai"), ("Humas", "Belum Dimulai")],
            ),
        ):
            total = monitoring.hitung_progres_total(koneksi, actor_role="PM")
            per_div = monitoring.hitung_progres_per_divisi(koneksi, actor_role="PM")
            self.assertEqual(total["persen"], 50.0)
            self.assertEqual(per_div["Acara"]["persen"], 100.0)
            self.assertEqual(per_div["Humas"]["persen"], 0.0)

    def test_fr02_filter_dan_pencarian(self) -> None:
        koneksi = MagicMock()
        baris = [
            ("T001", "Siapkan venue", date(2026, 12, 20), "Tinggi", "Belum Dimulai", "Raihan", "Acara"),
            ("T002", "Cetak banner", date(2026, 12, 21), "Rendah", "Selesai", "Sinta", "Humas"),
        ]
        with patch("planpulse.services.monitoring.ambil_tasks_untuk_sortir", return_value=baris):
            hasil_id = monitoring.cari_tugas(koneksi, "id", "T001", actor_role="PM")
            self.assertEqual([r[0] for r in hasil_id], ["T001"])
        with patch("planpulse.services.monitoring.filter_tasks_repo", return_value=[baris[0]]):
            hasil_filter = monitoring.filter_tugas(
                koneksi, status="Belum Dimulai", keyword="venue", actor_role="PM"
            )
            self.assertEqual([r[0] for r in hasil_filter], ["T001"])

    def test_fr03_audit_trail_hanya_baca(self) -> None:
        koneksi = MagicMock()
        with patch("planpulse.services.audit.tambah_history", return_value=1), tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "app.log"
            with patch("planpulse.services.audit.LOG_PATH", str(log_path)):
                audit.catat_perubahan(koneksi, "T001", 3, "Status diubah menjadi Selesai")
                self.assertIn("[User 3] [Task T001]", log_path.read_text(encoding="utf-8"))
        with self.assertRaises(PermissionError):
            audit.tampilkan_riwayat(koneksi, actor_role="PIC")

    def test_fr04_kelola_event_dan_divisi(self) -> None:
        koneksi = MagicMock()
        with (
            patch("planpulse.services.event_divisi.repo_tambah_event", return_value=1),
            patch("planpulse.services.event_divisi.catat_perubahan"),
        ):
            self.assertEqual(
                event_divisi.tambah_event(
                    koneksi, "EV01", "Konferensi", "2026-12-30", actor_id=1, actor_role="PM"
                ),
                1,
            )
        with (
            patch(
                "planpulse.services.event_divisi.ambil_status_aktif_user",
                return_value=("KOORDINATOR", 1),
            ),
            patch("planpulse.services.event_divisi.repo_tambah_divisi", return_value=1),
            patch("planpulse.services.event_divisi.catat_perubahan"),
        ):
            self.assertEqual(
                event_divisi.tambah_divisi(
                    koneksi, "D01", "Acara", coordinator_id=2, actor_id=1, actor_role="PM"
                ),
                1,
            )

    def test_fr05_manajemen_tugas_checklist_dan_lampiran(self) -> None:
        koneksi = MagicMock()
        with tempfile.TemporaryDirectory() as tmp:
            berkas = Path(tmp) / "sop.txt"
            berkas.write_bytes(b"sop-v1")
            with (
                patch("planpulse.services.tugas.ambil_status_aktif_user", return_value=("PIC", 1)),
                patch("planpulse.services.tugas.tambah_task", return_value=1),
                patch("planpulse.services.tugas.repo_tambah_checklist", return_value=1),
                patch("planpulse.services.tugas.ATTACHMENTS_DIR", str(Path(tmp) / "att")),
                patch("planpulse.services.tugas.tambah_attachment", return_value=1) as mock_att,
                patch("planpulse.services.tugas.catat_perubahan"),
            ):
                self.assertEqual(
                    tugas.buat_tugas(
                        koneksi,
                        "T101",
                        "Cek Panggung",
                        "SOP Panggung",
                        "EV01",
                        "D01",
                        3,
                        "2026-12-25",
                        "Tinggi",
                        actor_role="KOORDINATOR",
                        actor_division_id="D01",
                        actor_id=2,
                    ),
                    1,
                )
                self.assertEqual(
                    tugas.tambah_checklist(
                        koneksi, "T101", "Tes mic", actor_role="KOORDINATOR", actor_division_id="D01", actor_id=2
                    ),
                    1,
                )
                self.assertEqual(
                    tugas.tambah_lampiran(
                        koneksi, "T101", "sop.txt", str(berkas), diunggah_oleh=2, actor_role="KOORDINATOR", actor_division_id="D01"
                    ),
                    1,
                )
                path_saved = mock_att.call_args[0][3]
                with patch(
                    "planpulse.services.tugas.ambil_attachment_theo_id",
                    return_value=(1, "T101", "sop.txt", path_saved),
                ):
                    self.assertEqual(tugas.buka_lampiran(koneksi, 1), b"sop-v1")

    def test_fr06_dan_fr07_lihat_dan_ubah_status_tugas_pic(self) -> None:
        koneksi = MagicMock()
        row = ("T001", "Siapkan venue", "Desc", "EV01", "D01", 3, "2026-12-20", "Tinggi", "Belum Dimulai", "Raihan", "Acara")
        with patch("planpulse.services.tugas.ambil_tasks_theo_pic", return_value=[row]):
            self.assertEqual(len(tugas.daftar_tugas_pic(koneksi, 3)), 1)
        with patch("planpulse.services.tugas.ambil_task_pic_theo_id", return_value=row):
            self.assertEqual(tugas.detail_tugas_pic(koneksi, "T001", 3), row)
        with (
            patch("planpulse.services.status_kendala.ambil_task_theo_id", return_value=row),
            patch("planpulse.services.status_kendala.ubah_task", return_value=1),
            patch("planpulse.services.status_kendala.catat_perubahan"),
        ):
            self.assertEqual(
                status_kendala.ubah_status_tugas(koneksi, "T001", "Selesai", 3, "PIC", "D01"),
                1,
            )
            with self.assertRaises(PermissionError):
                status_kendala.ubah_status_tugas(koneksi, "T001", "Selesai", 7, "PIC", "D01")

    def test_fr08_deadline_tugas_kritis_dan_notifikasi(self) -> None:
        koneksi = MagicMock()
        hari = date(2026, 12, 14)
        baris = [("T001", "Telat", hari - timedelta(days=1), "Acara", "Raihan", 3)]
        with (
            patch("planpulse.services.monitoring.ambil_tasks_kritis", return_value=baris),
            patch("planpulse.services.notifikasi.ambil_tasks_kritis", return_value=baris),
            patch("planpulse.services.notifikasi.cek_notifikasi_hari_ini", return_value=False),
            patch("planpulse.services.notifikasi.tambah_notification", return_value=1),
        ):
            kritis = monitoring.cari_tugas_kritis(koneksi, hari_ini=hari)
            self.assertEqual([r[0] for r in kritis["terlambat"]], ["T001"])
            self.assertEqual(notifikasi.buat_notifikasi_deadline(koneksi, user_id=3), 1)

    def test_fr09_lapor_kendala_dan_eskalasi_ke_pm(self) -> None:
        koneksi = MagicMock()
        task_row = ("T001", "Venue", "Desc", "EV01", "D01", 3, "2026-12-20", "Tinggi", "Belum Dimulai", "Raihan", "Acara", 2)
        with (
            patch("planpulse.services.status_kendala.ambil_task_theo_id", return_value=task_row),
            patch("planpulse.services.status_kendala.tambah_issue", return_value=1),
            patch("planpulse.services.status_kendala.tambah_notification", return_value=1),
            patch("planpulse.services.status_kendala.catat_perubahan"),
        ):
            self.assertEqual(
                status_kendala.catat_kendala(koneksi, "T001", 3, "Listrik padam", "Tinggi", actor_role="PIC"),
                1,
            )
        with (
            patch(
                "planpulse.services.status_kendala.ambil_issue_theo_id",
                return_value=("I001", "T001", 3, "Listrik padam", "Tinggi", "Dilaporkan", None, None),
            ),
            patch("planpulse.services.status_kendala.ubah_issue", return_value=1),
            patch("planpulse.services.status_kendala.ambil_pm_aktif", return_value=1),
            patch("planpulse.services.status_kendala.tambah_notification", return_value=1),
            patch("planpulse.services.status_kendala.catat_perubahan"),
        ):
            self.assertEqual(
                status_kendala.eskalasi(koneksi, "I001", 2, "Butuh genset", actor_role="KOORDINATOR"),
                1,
            )

    def test_fr10_dan_fr11_laporan_ekspor_dan_bukti_admin_baca_saja(self) -> None:
        koneksi = MagicMock()
        rows_prog = [("T001", "Venue", "Selesai", "Acara", "Raihan", "2026-12-20")]
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "prog.csv"
            with (
                patch("planpulse.services.laporan.ambil_data_laporan_progres", return_value=rows_prog),
                patch("planpulse.services.laporan.tambah_report", return_value=1),
            ):
                hasil_csv = laporan.ekspor_csv(
                    koneksi, "Progres", dibuat_oleh=4, path_file=str(csv_path), actor_role="ADMIN"
                )
                self.assertTrue(Path(hasil_csv).is_file())
                if _ADA_FPDF:
                    pdf_path = Path(tmp) / "prog.pdf"
                    hasil_pdf = laporan.ekspor_pdf(
                        koneksi, "Progres", dibuat_oleh=4, path_file=str(pdf_path), actor_role="ADMIN"
                    )
                    self.assertTrue(Path(hasil_pdf).read_bytes().startswith(b"%PDF-"))

        with self.assertRaises(PermissionError):
            laporan.susun_laporan(koneksi, "Progres", actor_role="PIC")
        with self.assertRaises(PermissionError):
            tugas.buat_tugas(
                koneksi, "T9", "X", "D", "EV1", "D1", 3, "2026-12-20", "Rendah", actor_role="ADMIN"
            )

    def test_fr12_login_kelola_akun_dan_ubah_role(self) -> None:
        koneksi = MagicMock()
        pw_hash = hash_password("planpulse123")
        with patch(
            "planpulse.services.auth.ambil_user_theo_email",
            return_value=(5, "IT", "it@planpulse.test", pw_hash, pw_hash.split("$")[0], "IT", None, 1),
        ):
            user, pesan = auth.login(koneksi, "it@planpulse.test", "planpulse123")
            self.assertIsNotNone(user, pesan)
        with (
            patch("planpulse.services.akun.ubah_user", return_value=1),
            patch("planpulse.services.akun.catat_perubahan"),
        ):
            self.assertEqual(
                akun.ubah_role_dan_permission(koneksi, 3, "KOORDINATOR", actor_id=5, actor_role="IT"),
                1,
            )


if __name__ == "__main__":
    unittest.main()
