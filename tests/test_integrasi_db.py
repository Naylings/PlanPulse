"""Uji integrasi dengan MariaDB sungguhan (butuh schema.sql + seed.sql yang baru dimuat).

Dilewati otomatis bila database tidak dapat dihubungi. Uji ini MENGUBAH data demo
(status tugas, riwayat, laporan), jadi muat ulang seed sebelum demo/penilaian:
    mariadb < database/schema.sql && mariadb < database/seed.sql

Jalankan dari root repo dengan DB_* di .env/environment:
    python -m unittest tests.test_integrasi_db -v
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from planpulse.repositories.koneksi import KoneksiMariaDB, load_config  # noqa: E402
from planpulse.repositories.task_repo import ambil_task_theo_id  # noqa: E402
from planpulse.services import audit, event_divisi, laporan, monitoring, notifikasi  # noqa: E402
from planpulse.services.auth import login  # noqa: E402
from planpulse.services.status_kendala import ubah_status_tugas  # noqa: E402
from planpulse.services.tugas import detail_tugas  # noqa: E402

SEED_USERS = {
    "pm@planpulse.test": ("PM", 1),
    "fadli@planpulse.test": ("KOORDINATOR", 2),
    "raihan@planpulse.test": ("PIC", 3),
    "azka@planpulse.test": ("ADMIN", 4),
    "it@planpulse.test": ("IT", 5),
    "humas@planpulse.test": ("KOORDINATOR", 6),
    "sinta@planpulse.test": ("PIC", 7),
}


class DBTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = KoneksiMariaDB(load_config())
        if not cls.db.sambungkan():
            raise unittest.SkipTest("MariaDB tidak tersedia / konfigurasi DB_* belum diatur")
        try:
            jumlah = cls.db.select("SELECT COUNT(*) FROM tasks")[0][0]
        except Exception as exc:  # schema belum dimuat
            raise unittest.SkipTest(f"schema/seed belum dimuat: {exc}") from exc
        if jumlah != 8:
            raise unittest.SkipTest("seed demo tidak dalam keadaan awal (8 tugas)")

    @classmethod
    def tearDownClass(cls):
        cls.db.tutup_koneksi()


class TestLogin(DBTestCase):
    def test_semua_akun_seed_bisa_login(self):
        for email, (role, uid) in SEED_USERS.items():
            with self.subTest(email=email):
                user, pesan = login(self.db, email, "planpulse123")
                self.assertIsNotNone(user, pesan)
                self.assertEqual((user["role"], int(user["user_id"])), (role, uid))
                self.assertNotIn("password_hash", user)  # hash tak bocor ke sesi

    def test_password_salah_dan_email_tak_dikenal_ditolak(self):
        self.assertIsNone(login(self.db, "pm@planpulse.test", "salah")[0])
        self.assertIsNone(login(self.db, "nobody@planpulse.test", "planpulse123")[0])


class TestDashboard(DBTestCase):
    def test_progres_total(self):
        r = monitoring.hitung_progres_total(self.db)
        self.assertEqual((r["total"], r["selesai"], r["persen"]), (8, 1, 12.5))
        self.assertEqual((r["belum"], r["berjalan"], r["tertunda"]), (3, 3, 1))

    def test_progres_per_divisi(self):
        d = monitoring.hitung_progres_per_divisi(self.db)
        self.assertEqual(set(d), {"Acara", "Humas", "Logistik", "Teknis"})
        self.assertEqual((d["Acara"]["total"], d["Acara"]["persen"]), (3, 0.0))
        self.assertEqual((d["Logistik"]["total"], d["Logistik"]["persen"]), (2, 50.0))

    def test_dashboard_dibatasi_divisi(self):
        r = monitoring.hitung_progres_total(self.db, division_id="D001")
        self.assertEqual(r["total"], 3)
        d = monitoring.hitung_progres_per_divisi(self.db, division_id="D001")
        self.assertEqual(list(d), ["Acara"])

    def test_tugas_kritis(self):
        k = monitoring.cari_tugas_kritis(self.db)
        self.assertEqual({r[0] for r in k["terlambat"]}, {"T001", "T005"})
        self.assertEqual({r[0] for r in k["mendekati"]}, {"T003", "T002", "T007"})
        semua = {r[0] for r in k["terlambat"] + k["mendekati"]}
        self.assertNotIn("T004", semua)  # sudah Selesai walau lewat deadline

    def test_tugas_kritis_per_divisi_dan_per_pic(self):
        k = monitoring.cari_tugas_kritis(self.db, division_id="D001")
        self.assertEqual({r[0] for r in k["terlambat"]}, {"T001"})
        self.assertEqual({r[0] for r in k["mendekati"]}, {"T002", "T007"})
        k7 = monitoring.cari_tugas_kritis(self.db, user_id=7)
        self.assertEqual({r[0] for r in k7["terlambat"] + k7["mendekati"]}, {"T005", "T003"})

    def test_tampilkan_dashboard_mencetak_ringkasan(self):
        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            monitoring.tampilkan_dashboard(self.db)
        teks = buf.getvalue()
        self.assertIn("Progres keseluruhan : 12.5 %", teks)
        self.assertIn("Tugas terlambat     : 2 | Mendekati deadline (<= 3 hari): 3", teks)


class TestCariFilterSortir(DBTestCase):
    def test_cari_id_binary_search(self):
        self.assertEqual([r[0] for r in monitoring.cari_tugas(self.db, "id", "T003")], ["T003"])
        self.assertEqual(monitoring.cari_tugas(self.db, "id", "T999"), [])

    def test_cari_nama_linear_search_sebagian_dan_tak_peka_huruf(self):
        hasil = monitoring.cari_tugas(self.db, "nama", "SETUP")
        self.assertEqual([r[0] for r in hasil], ["T007"])
        self.assertEqual(len(hasil[0]), 5)
        banyak = monitoring.cari_tugas(self.db, "nama", "a")  # banyak nama memuat 'a'
        self.assertGreater(len(banyak), 3)

    def test_cari_status_dan_validasi(self):
        self.assertEqual(len(monitoring.cari_tugas(self.db, "status", "Selesai")), 1)
        with self.assertRaises(ValueError):
            monitoring.cari_tugas(self.db, "status", "Ngawur")
        with self.assertRaises(ValueError):
            monitoring.cari_tugas(self.db, "warna", "merah")

    def test_pencarian_dibatasi_divisi(self):
        self.assertEqual(monitoring.cari_tugas(self.db, "id", "T003", division_id="D001"), [])
        self.assertEqual(len(monitoring.cari_tugas(self.db, "id", "T001", division_id="D001")), 1)
        self.assertEqual(monitoring.cari_tugas(self.db, "nama", "peserta", division_id="D001"), [])

    def test_filter_kombinasi(self):
        hasil = monitoring.filter_tugas(self.db, status="Sedang Dikerjakan", division_id="D001")
        self.assertEqual({r[0] for r in hasil}, {"T002", "T007"})
        rentang = monitoring.filter_tugas(self.db, mulai_tgl="2000-01-01", akhir_tgl="2000-12-31")
        self.assertEqual(rentang, [])
        with self.assertRaises(ValueError):
            monitoring.filter_tugas(self.db, status="Ngawur")

    def test_sortir_manual_sama_dengan_numpy(self):
        for kunci in ("deadline", "priority", "nama", "status"):
            with self.subTest(kunci=kunci):
                a = monitoring.sortir_tugas(self.db, theo=kunci, metode="manual")
                b = monitoring.sortir_tugas(self.db, theo=kunci, metode="numpy")
                self.assertEqual(list(a["task_id"]), list(b["task_id"]))
        urut = monitoring.sortir_tugas(self.db, theo="deadline")
        self.assertEqual(urut["task_id"].iloc[0], "T004")  # deadline paling awal
        prio = monitoring.sortir_tugas(self.db, theo="priority")
        self.assertEqual(set(prio["priority"].iloc[:2]), {"Tinggi"})
        with self.assertRaises(ValueError):
            monitoring.sortir_tugas(self.db, theo="warna")

    def test_sortir_dibatasi_divisi(self):
        df = monitoring.sortir_tugas(self.db, division_id="D004")
        self.assertEqual(set(df["divisi"]), {"Teknis"})


class TestDetailTugas(DBTestCase):
    def test_detail(self):
        d = detail_tugas(self.db, "T001")
        self.assertEqual(len(d), 12)
        self.assertEqual((d[0], d[4], d[10]), ("T001", "D001", "Acara"))
        self.assertIsNone(detail_tugas(self.db, "T999"))


class TestUbahStatusHakAkses(DBTestCase):
    def _riwayat(self, task_id):
        return self.db.select("SELECT COUNT(*) FROM change_history WHERE task_id = ?", (task_id,))[0][0]

    def _status(self, task_id):
        return ambil_task_theo_id(self.db, task_id)[8]

    def test_diizinkan(self):
        kasus = [  # (task, status baru, user_id, role, divisi)
            ("T001", "Sedang Dikerjakan", 3, "PIC", "D001"),  # PIC: tugas miliknya
            ("T002", "Selesai", 2, "KOORDINATOR", "D001"),  # koordinator: divisinya
            ("T003", "Tertunda", 1, "PM", None),  # PM: semua
        ]
        asal = {t: self._status(t) for t, *_ in kasus}
        try:
            for task, baru, uid, role, div in kasus:
                with self.subTest(task=task, role=role):
                    sebelum = self._riwayat(task)
                    rows = ubah_status_tugas(self.db, task, baru, uid, role, div)
                    self.assertEqual(rows, 1)
                    self.assertEqual(self._status(task), baru)
                    self.assertEqual(self._riwayat(task), sebelum + 1)  # FR-03
        finally:
            for t, s in asal.items():
                self.db.update("UPDATE tasks SET status = ? WHERE task_id = ?", (s, t))

    def test_ditolak_dan_data_tidak_berubah(self):
        kasus = [
            ("T003", 3, "PIC", "D001"),  # PIC mengubah tugas orang lain (pic 7)
            ("T003", 2, "KOORDINATOR", "D001"),  # koordinator lintas divisi
            ("T001", 4, "ADMIN", None),
            ("T001", 5, "IT", None),
            ("T001", 1, None, None),  # tanpa role
            ("T001", 2, "KOORDINATOR", None),  # koordinator tanpa divisi
        ]
        for task, uid, role, div in kasus:
            with self.subTest(task=task, role=role, uid=uid):
                sebelum, riwayat = self._status(task), self._riwayat(task)
                with self.assertRaises(PermissionError):
                    ubah_status_tugas(self.db, task, "Selesai", uid, role, div)
                self.assertEqual(self._status(task), sebelum)
                self.assertEqual(self._riwayat(task), riwayat)

    def test_status_tidak_valid_dan_tugas_tidak_ada(self):
        with self.assertRaises(ValueError):
            ubah_status_tugas(self.db, "T001", "Ngawur", 1, "PM", None)
        self.assertEqual(ubah_status_tugas(self.db, "T999", "Selesai", 1, "PM", None), 0)


class TestAuditTrail(DBTestCase):
    """FR-03: setiap perubahan tercatat di change_history DAN logs/app.log."""

    def test_aksi_tanpa_tugas_tercatat_dengan_task_null(self):
        try:
            event_divisi.tambah_event(
                self.db, "EV901", "Event Uji Audit", "2026-12-31", actor_id=1, actor_role="PM"
            )
            baris = self.db.select(
                "SELECT user_id, perubahan FROM change_history WHERE task_id IS NULL"
                " AND perubahan LIKE ?",
                ("%EV901%",),
            )
            self.assertEqual(len(baris), 1)
            self.assertEqual(baris[0][0], 1)
        finally:
            self.db.update("DELETE FROM events WHERE event_id = ?", ("EV901",))
            self.db.update("DELETE FROM change_history WHERE perubahan LIKE ?", ("%EV901%",))

    def test_ubah_status_menulis_riwayat_dan_baris_log(self):
        asal = ambil_task_theo_id(self.db, "T001")[8]
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, "app.log")
            try:
                with patch.object(audit, "LOG_PATH", log):
                    ubah_status_tugas(self.db, "T001", "Tertunda", 3, "PIC", "D001")
                isi = Path(log).read_text(encoding="utf-8")
                self.assertEqual(len(isi.strip().splitlines()), 1)  # satu baris per perubahan
                self.assertIn("[User 3] [Task T001] Status diubah menjadi Tertunda", isi)
            finally:
                self.db.update("UPDATE tasks SET status = ? WHERE task_id = ?", (asal, "T001"))


class TestNotifikasiDanLaporan(DBTestCase):
    def test_notifikasi_deadline_tidak_dobel(self):
        notifikasi.buat_notifikasi_deadline(self.db, user_id=3)
        n1 = len(notifikasi.semua_notifikasi(self.db, user_id=3))
        notifikasi.buat_notifikasi_deadline(self.db, user_id=3)
        n2 = len(notifikasi.semua_notifikasi(self.db, user_id=3))
        self.assertEqual(n1, n2)  # panggilan kedua pada hari yang sama tidak menambah

    def test_laporan_csv_dan_pdf_tercatat(self):
        with tempfile.TemporaryDirectory() as tmp:
            for jenis, ekspor, ext in (
                ("Progres", laporan.ekspor_csv, "csv"),
                ("Tugas Selesai", laporan.ekspor_csv, "csv"),
                ("Kendala", laporan.ekspor_pdf, "pdf"),
            ):
                with self.subTest(jenis=jenis, ext=ext):
                    target = os.path.join(tmp, f"{jenis.replace(' ', '_')}.{ext}")
                    path = ekspor(self.db, jenis, dibuat_oleh=1, path_file=target)
                    self.assertTrue(os.path.getsize(path) > 0)
        df = laporan.susun_laporan(self.db, "Tugas Selesai")
        self.assertEqual(list(df["task_id"]), ["T004"])
        self.assertGreaterEqual(self.db.select("SELECT COUNT(*) FROM reports")[0][0], 3)


if __name__ == "__main__":
    unittest.main()
