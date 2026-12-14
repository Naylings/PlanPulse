"""Unit dan integration test Epic 5: Dashboard (PP-051), Searching (PP-052),
Sorting (PP-053), Filter + Kata Kunci (PP-054), dan Notifikasi (PP-055/PP-056).
"""

from __future__ import annotations

import contextlib
import io
import unittest
from datetime import date, datetime, timedelta
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

from planpulse.cli import tampilan
from planpulse.repositories import notification_repo, task_repo
from planpulse.repositories.koneksi import KoneksiMariaDB, load_config
from planpulse.services import monitoring, notifikasi
from planpulse.utils.search_sort import linear_search_keyword


class TestDashboardPP051(unittest.TestCase):
    """Menguji dashboard progres keseluruhan, per divisi, data kosong, dan scope Koordinator."""

    def test_dashboard_data_kosong_tanpa_pembagian_nol(self) -> None:
        koneksi = MagicMock()
        with (
            patch("planpulse.services.monitoring.ambil_status_tasks", return_value=[]),
            patch(
                "planpulse.services.monitoring.ambil_status_divisi_tasks",
                return_value=[],
            ),
            patch("planpulse.services.monitoring.ambil_tasks_kritis", return_value=[]),
        ):
            total = monitoring.hitung_progres_total(koneksi, actor_role="PM")
            per_div = monitoring.hitung_progres_per_divisi(koneksi, actor_role="PM")
            rekap = monitoring.rekap_status(koneksi, actor_role="PM")
            self.assertEqual(
                total,
                {
                    "total": 0,
                    "selesai": 0,
                    "berjalan": 0,
                    "belum": 0,
                    "tertunda": 0,
                    "persen": 0,
                },
            )
            self.assertEqual(per_div, {})
            self.assertEqual(rekap, total)

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                monitoring.tampilkan_dashboard(koneksi, actor_role="PM")
            teks = buf.getvalue()
            self.assertIn("Progres keseluruhan : 0 %", teks)
            self.assertIn("Progres per divisi  : (belum ada data)", teks)

    def test_dashboard_koordinator_hanya_melihat_divisinya(self) -> None:
        koneksi = MagicMock()
        with (
            patch(
                "planpulse.services.monitoring.ambil_status_tasks",
                return_value=[("Selesai",), ("Belum Dimulai",)],
            ) as mock_status,
            patch(
                "planpulse.services.monitoring.ambil_status_divisi_tasks",
                return_value=[("Acara", "Selesai"), ("Acara", "Belum Dimulai")],
            ) as mock_div,
        ):
            total = monitoring.hitung_progres_total(
                koneksi, actor_role="KOORDINATOR", actor_division_id="D001"
            )
            per_div = monitoring.hitung_progres_per_divisi(
                koneksi, actor_role="KOORDINATOR", actor_division_id="D001"
            )
            self.assertEqual(total["persen"], 50.0)
            self.assertEqual(list(per_div), ["Acara"])
            mock_status.assert_called_once_with(koneksi, "D001")
            mock_div.assert_called_once_with(koneksi, "D001")

        # Koordinator mengakses divisi lain atau tanpa divisi ditolak
        with self.assertRaises(PermissionError):
            monitoring.hitung_progres_total(
                koneksi,
                division_id="D002",
                actor_role="KOORDINATOR",
                actor_division_id="D001",
            )
        with self.assertRaises(PermissionError):
            monitoring.tampilkan_dashboard(
                koneksi, actor_role="KOORDINATOR", actor_division_id=None
            )
        # PIC/IT tidak berwenang membuka dashboard
        for role_ditolak in ("PIC", "IT", "ADMIN"):
            with self.assertRaises(PermissionError):
                monitoring.hitung_progres_total(koneksi, actor_role=role_ditolak)


class TestSearchingSortingFilterPP052To054(unittest.TestCase):
    """Menguji searching, sorting, dan filter kombinasi + kata kunci."""

    SAMPLE_SORTIR = (
        ("T003", "Registrasi peserta", date(2026, 12, 15), "Rendah", "Belum Dimulai", "PIC Sinta", "Humas"),
        ("T001", "Siapkan venue utama", date(2026, 12, 10), "Tinggi", "Sedang Dikerjakan", "PIC Raihan", "Acara"),
        ("T002", "Konfirmasi pembicara", date(2026, 12, 12), "Sedang", "Selesai", "PIC Raihan", "Acara"),
    )

    def test_linear_search_kosong_dan_cari_tugas(self) -> None:
        self.assertIsNone(linear_search_keyword(["Siapkan venue"], ""))
        self.assertIsNone(linear_search_keyword(["Siapkan venue"], "   "))

        koneksi = MagicMock()
        with patch(
            "planpulse.services.monitoring.ambil_tasks_untuk_sortir",
            return_value=list(self.SAMPLE_SORTIR),
        ) as mock_ambil:
            # Binary search ID tetap bekerja meski data sumber belum urut
            hasil_id = monitoring.cari_tugas(
                koneksi, "id", "T001", event_id="EV001", actor_role="PM"
            )
            self.assertEqual([r[0] for r in hasil_id], ["T001"])
            mock_ambil.assert_called_with(koneksi, event_id="EV001", division_id=None)

            # Tidak ditemukan
            self.assertEqual(
                monitoring.cari_tugas(koneksi, "id", "T999", actor_role="PM"), []
            )

            # Linear search kata kunci case-insensitive
            hasil_nama = monitoring.cari_tugas(
                koneksi, "nama", "VENUE", actor_role="PM"
            )
            self.assertEqual([r[0] for r in hasil_nama], ["T001"])

        with self.assertRaises(ValueError):
            monitoring.cari_tugas(koneksi, "nama", "   ", actor_role="PM")

    def test_cari_pic_mendukung_id_dan_nama(self) -> None:
        koneksi = MagicMock()
        koneksi.select.return_value = []
        task_repo.cari_tasks_theo_kriteria(
            koneksi, "pic", "3", division_id="D001", event_id="EV001"
        )
        sql_id, params_id = koneksi.select.call_args[0]
        self.assertIn("t.pic_id = ?", sql_id)
        self.assertEqual(params_id, (3, "EV001", "D001"))

        task_repo.cari_tasks_theo_kriteria(koneksi, "pic", "Raihan")
        sql_nama, params_nama = koneksi.select.call_args[0]
        self.assertIn("LOWER(u.nama) LIKE LOWER(?)", sql_nama)
        self.assertEqual(params_nama, ("%Raihan%",))

    def test_sortir_manual_dan_numpy_serta_alias_prioritas(self) -> None:
        koneksi = MagicMock()
        with patch(
            "planpulse.services.monitoring.ambil_tasks_untuk_sortir",
            return_value=list(self.SAMPLE_SORTIR),
        ):
            for kriteria in ("deadline", "priority", "prioritas", "nama", "status"):
                df_manual = monitoring.sortir_tugas(
                    koneksi, theo=kriteria, metode="manual", actor_role="PM"
                )
                df_numpy = monitoring.sortir_tugas(
                    koneksi, theo=kriteria, metode="numpy", actor_role="PM"
                )
                self.assertEqual(list(df_manual["task_id"]), list(df_numpy["task_id"]))

            df_dl = monitoring.sortir_tugas(koneksi, theo="deadline", metode="manual")
            self.assertEqual(list(df_dl["task_id"]), ["T001", "T002", "T003"])

            df_prio = monitoring.sortir_tugas(koneksi, theo="prioritas", metode="manual")
            self.assertEqual(list(df_prio["task_id"]), ["T001", "T002", "T003"])

    def test_filter_kombinasi_dan_kata_kunci_menghasilkan_irisan(self) -> None:
        koneksi = MagicMock()
        baris_repo = [
            ("T001", "Siapkan venue", date(2026, 12, 10), "Tinggi", "Sedang Dikerjakan", "PIC Raihan", "Acara"),
            ("T002", "Konfirmasi pembicara", date(2026, 12, 12), "Sedang", "Sedang Dikerjakan", "PIC Raihan", "Acara"),
        ]
        with patch(
            "planpulse.services.monitoring.filter_tasks_repo", return_value=baris_repo
        ) as mock_repo:
            irisan = monitoring.filter_tugas(
                koneksi,
                event_id="EV001",
                pic="Raihan",
                status="Sedang Dikerjakan",
                mulai_tgl="2026-12-01",
                akhir_tgl="2026-12-31",
                division_id="D001",
                keyword="venue",
                actor_role="KOORDINATOR",
                actor_division_id="D001",
            )
            self.assertEqual([r[0] for r in irisan], ["T001"])
            mock_repo.assert_called_once_with(
                koneksi,
                event_id="EV001",
                division_id="D001",
                pic_id="Raihan",
                status="Sedang Dikerjakan",
                mulai_tgl="2026-12-01",
                akhir_tgl="2026-12-31",
            )

        with self.assertRaises(ValueError):
            monitoring.filter_tugas(koneksi, mulai_tgl="10-12-2026")
        with self.assertRaises(ValueError):
            monitoring.filter_tugas(
                koneksi, mulai_tgl="2026-12-20", akhir_tgl="2026-12-10"
            )
        with self.assertRaises(PermissionError):
            monitoring.filter_tugas(
                koneksi,
                division_id="D002",
                actor_role="KOORDINATOR",
                actor_division_id="D001",
            )


class TestNotifikasiPP055AndPP056(unittest.TestCase):
    """Menguji pembuatan pengingat deadline, tampilan login/menu, dan tandai dibaca."""

    def test_buat_notifikasi_deadline_anti_duplikasi(self) -> None:
        koneksi = MagicMock()
        with (
            patch(
                "planpulse.services.notifikasi.ambil_tasks_kritis",
                return_value=[
                    ("T001", "Siapkan venue", date(2026, 12, 12), "Acara", "PIC Raihan", 3),
                    ("T002", "Konfirmasi pembicara", date(2026, 12, 15), "Acara", "PIC Raihan", 3),
                ],
            ),
            patch(
                "planpulse.services.notifikasi.cek_notifikasi_hari_ini",
                side_effect=[True, False],
            ),
            patch(
                "planpulse.services.notifikasi.tambah_notification", return_value=1
            ) as mock_tambah,
        ):
            dibuat = notifikasi.buat_notifikasi_deadline(koneksi, user_id=3)
            self.assertEqual(dibuat, 1)
            mock_tambah.assert_called_once()
            self.assertEqual(mock_tambah.call_args[1]["task_id"], "T002")
            self.assertEqual(mock_tambah.call_args[1]["tipe"], "Deadline")

    def test_tandai_dibaca_cek_kepemilikan_dan_semua(self) -> None:
        koneksi = MagicMock()
        with (
            patch(
                "planpulse.services.notifikasi.ambil_notification_theo_id",
                return_value=[(10, 7, "T003", "Deadline", "Pesan", 0, "2026-12-14")],
            ),
            self.assertRaises(PermissionError),
        ):
            notifikasi.tandai_notifikasi_dibaca(koneksi, 10, user_id=3)

        with (
            patch(
                "planpulse.services.notifikasi.ambil_notification_theo_id",
                return_value=[(10, 3, "T001", "Deadline", "Pesan", 0, "2026-12-14")],
            ),
            patch(
                "planpulse.services.notifikasi.tandai_dibaca", return_value=1
            ) as mock_tandai,
        ):
            self.assertEqual(notifikasi.tandai_notifikasi_dibaca(koneksi, 10, user_id=3), 1)
            mock_tandai.assert_called_once_with(koneksi, 10, user_id=3)

        with patch(
            "planpulse.services.notifikasi.tandai_semua_dibaca", return_value=3
        ) as mock_semua:
            self.assertEqual(notifikasi.tandai_semua_notifikasi_dibaca(koneksi, 3), 3)
            mock_semua.assert_called_once_with(koneksi, 3)

    def test_tampilkan_notifikasi_login_per_role_dan_menu_tandai_dibaca(self) -> None:
        koneksi = MagicMock()
        notif_pic = [(1, 3, "T001", "Deadline", "Tugas T001 terlambat", 0, "2026-12-14")]
        notif_koor = [(2, 2, "T001", "Kendala", "Kendala baru pada T001", 0, "2026-12-14")]
        notif_pm = [(3, 1, "T001", "Eskalasi", "Issue I001 [Dieskalasi]", 0, "2026-12-14")]

        for user, daftar in (
            ({"user_id": 3, "role": "PIC"}, notif_pic),
            ({"user_id": 2, "role": "KOORDINATOR"}, notif_koor),
            ({"user_id": 1, "role": "PM"}, notif_pm),
        ):
            with (
                patch("planpulse.cli.tampilan.buat_notifikasi_deadline", return_value=0),
                patch(
                    "planpulse.cli.tampilan.notifikasi_belum_dibaca", return_value=daftar
                ),
            ):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    tampilan.tampilkan_notifikasi_login(koneksi, user)
                keluaran = buf.getvalue()
                self.assertIn(f"[{daftar[0][3]}] {daftar[0][4]}", keluaran)

        # Uji alur menu notifikasi menandai semua dibaca
        with (
            patch("planpulse.cli.tampilan.buat_notifikasi_deadline", return_value=0),
            patch("planpulse.cli.tampilan.semua_notifikasi", return_value=notif_pm),
            patch("planpulse.cli.tampilan.minta_teks", return_value="semua"),
            patch(
                "planpulse.cli.tampilan.tandai_semua_notifikasi_dibaca", return_value=1
            ) as mock_semua,
        ):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                tampilan.alur_notifikasi(koneksi, {"user_id": 1, "role": "PM"})
            mock_semua.assert_called_once_with(koneksi, 1)
            self.assertIn("[OK] 1 notifikasi ditandai sudah dibaca.", buf.getvalue())


class TestIntegrasiEpic5Database(unittest.TestCase):
    """Uji integrasi langsung ke MariaDB lokal dengan pembersihan data uji."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.db = KoneksiMariaDB(load_config())
        if not cls.db.sambungkan():
            raise unittest.SkipTest("MariaDB tidak tersedia / belum dikonfigurasi")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.db.tutup_koneksi()

    def test_alur_lengkap_epic5_pada_mariadb(self) -> None:
        event_id = "EV599"
        task_ids = ("T599A", "T599B")
        hari_ini = datetime.now(ZoneInfo("Asia/Jakarta")).date()
        dibuat_notif_ids: list[int] = []

        try:
            self.db.insert(
                "INSERT INTO events (event_id, nama_event, tanggal, status) VALUES (?, ?, ?, ?)",
                (event_id, "Event Uji Epic 5", (hari_ini + timedelta(days=20)).isoformat(), "Berjalan"),
            )
            self.db.insert(
                "INSERT INTO tasks (task_id, nama, deskripsi, event_id, division_id, pic_id, deadline, prioritas, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    task_ids[0],
                    "Epic5 Venue Penting",
                    "Deskripsi A",
                    event_id,
                    "D001",
                    3,
                    (hari_ini + timedelta(days=1)).isoformat(),
                    "Tinggi",
                    "Belum Dimulai",
                ),
            )
            self.db.insert(
                "INSERT INTO tasks (task_id, nama, deskripsi, event_id, division_id, pic_id, deadline, prioritas, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    task_ids[1],
                    "Epic5 Dokumentasi Selesai",
                    "Deskripsi B",
                    event_id,
                    "D001",
                    3,
                    (hari_ini - timedelta(days=2)).isoformat(),
                    "Rendah",
                    "Selesai",
                ),
            )

            # 1. Dashboard & NumPy per divisi
            progres_d1 = monitoring.hitung_progres_total(
                self.db, actor_role="KOORDINATOR", actor_division_id="D001"
            )
            self.assertGreaterEqual(progres_d1["total"], 2)

            # 2. Searching binary & linear
            self.assertEqual(
                [r[0] for r in monitoring.cari_tugas(self.db, "id", "T599A", event_id=event_id)],
                ["T599A"],
            )
            self.assertEqual(
                [r[0] for r in monitoring.cari_tugas(self.db, "nama", "venue penting", event_id=event_id)],
                ["T599A"],
            )

            # 3. Sorting manual == numpy
            df_m = monitoring.sortir_tugas(
                self.db, event_id=event_id, theo="priority", metode="manual"
            )
            df_n = monitoring.sortir_tugas(
                self.db, event_id=event_id, theo="priority", metode="numpy"
            )
            self.assertEqual(list(df_m["task_id"]), ["T599A", "T599B"])
            self.assertEqual(list(df_m["task_id"]), list(df_n["task_id"]))

            # 4. Filter kombinasi + kata kunci
            filtered = monitoring.filter_tugas(
                self.db,
                event_id=event_id,
                division_id="D001",
                pic="Raihan",
                status="Belum Dimulai",
                keyword="venue",
            )
            self.assertEqual([r[0] for r in filtered], ["T599A"])

            # 5. Tugas kritis tidak memasukkan T599B (Selesai)
            kritis = monitoring.cari_tugas_kritis(self.db, division_id="D001")
            semua_kritis = {r[0] for r in kritis["terlambat"] + kritis["mendekati"]}
            self.assertIn("T599A", semua_kritis)
            self.assertNotIn("T599B", semua_kritis)

            # 6. Notifikasi dibuat dan ditandai dibaca hanya oleh pemiliknya
            notification_repo.tambah_notification(
                self.db, 3, "T599A", "Deadline", "Uji Notif Epic 5"
            )
            notif_rows = self.db.select(
                "SELECT notification_id FROM notifications WHERE user_id = 3 AND task_id = ?",
                ("T599A",),
            )
            dibuat_notif_ids = [int(r[0]) for r in notif_rows]
            self.assertEqual(len(dibuat_notif_ids), 1)
            nid = dibuat_notif_ids[0]

            with self.assertRaises(PermissionError):
                notifikasi.tandai_notifikasi_dibaca(self.db, nid, user_id=2)
            self.assertEqual(
                notifikasi.tandai_notifikasi_dibaca(self.db, nid, user_id=3), 1
            )
        finally:
            for nid in dibuat_notif_ids:
                self.db.delete(
                    "DELETE FROM notifications WHERE notification_id = ?", (nid,)
                )
            for tid in task_ids:
                self.db.delete("DELETE FROM tasks WHERE task_id = ?", (tid,))
            self.db.delete("DELETE FROM events WHERE event_id = ?", (event_id,))


if __name__ == "__main__":
    unittest.main()
