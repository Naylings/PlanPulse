"""Uji logika murni (tanpa database): searching, sorting, hash, NumPy, hak akses.

Jalankan dari folder src/:  python -m unittest discover -s ../tests -t .. -v
"""

from __future__ import annotations

import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402

from planpulse.services import monitoring  # noqa: E402
from planpulse.services.status_kendala import _boleh_ubah_status  # noqa: E402
from planpulse.utils.keamanan import hash_password, verifikasi_password  # noqa: E402
from planpulse.utils.search_sort import (  # noqa: E402
    binary_search_id,
    insertion_sort_data,
    linear_search_keyword,
    urutkan_dengan_argsort,
)


class TestSortSearch(unittest.TestCase):
    def setUp(self):
        self.data = [
            {"id": "T3", "nilai": 5, "grup": "b"},
            {"id": "T1", "nilai": 2, "grup": "a"},
            {"id": "T4", "nilai": 5, "grup": "a"},  # nilai seri dengan T3
            {"id": "T2", "nilai": 9, "grup": "b"},
        ]

    def test_insertion_sort_menaik_dan_stabil(self):
        hasil = insertion_sort_data(self.data, "nilai")
        self.assertEqual([d["id"] for d in hasil], ["T1", "T3", "T4", "T2"])

    def test_insertion_sort_menurun_menjaga_urutan_seri(self):
        hasil = insertion_sort_data(self.data, "nilai", reverse=True)
        self.assertEqual([d["id"] for d in hasil], ["T2", "T3", "T4", "T1"])

    def test_argsort_sama_dengan_insertion_sort(self):
        for key in ("nilai", "id", "grup"):
            for rev in (False, True):
                self.assertEqual(
                    insertion_sort_data(self.data, key, rev),
                    urutkan_dengan_argsort(self.data, key, rev),
                    f"beda untuk key={key} reverse={rev}",
                )

    def test_sort_tidak_mengubah_data_sumber(self):
        salinan = [dict(d) for d in self.data]
        insertion_sort_data(self.data, "nilai")
        urutkan_dengan_argsort(self.data, "nilai")
        self.assertEqual(self.data, salinan)

    def test_sort_data_kosong(self):
        self.assertEqual(insertion_sort_data([], "x"), [])
        self.assertEqual(urutkan_dengan_argsort([], "x"), [])

    def test_binary_search(self):
        ids = ["T001", "T003", "T005", "T007"]
        self.assertEqual(binary_search_id(ids, "T005"), 2)
        self.assertIsNone(binary_search_id(ids, "T004"))
        self.assertIsNone(binary_search_id([], "T001"))

    def test_linear_search_tidak_peka_huruf(self):
        self.assertEqual(linear_search_keyword(["Sewa Tenda", "Cetak Banner"], "BANNER"), 1)
        self.assertIsNone(linear_search_keyword(["Sewa Tenda"], "xyz"))


class TestKeamanan(unittest.TestCase):
    def test_hash_berbeda_untuk_password_sama_dan_terverifikasi(self):
        h1, h2 = hash_password("rahasia"), hash_password("rahasia")
        self.assertNotEqual(h1, h2)  # salt acak
        self.assertTrue(verifikasi_password("rahasia", h1))
        self.assertFalse(verifikasi_password("salah", h1))
        self.assertFalse(verifikasi_password("x", "format-rusak"))


class TestHakAksesStatus(unittest.TestCase):
    # tuple tugas: indeks 4 = division_id, 5 = pic_id
    tugas = ("T001", "n", "d", "EV001", "D001", 3, None, None, None)

    def test_matriks_hak_akses_status(self):
        kasus = [
            ("PM", 1, None, True),
            ("KOORDINATOR", 2, "D001", True),  # divisinya
            ("KOORDINATOR", 6, "D002", False),  # divisi lain
            ("KOORDINATOR", 2, None, False),  # tanpa divisi
            ("PIC", 3, "D001", True),  # tugas miliknya
            ("PIC", 7, "D002", False),  # tugas orang lain
            ("ADMIN", 4, None, False),
            ("IT", 5, None, False),
            (None, 1, None, False),  # tanpa role ditolak
            ("HACKER", 1, None, False),  # role tak dikenal
        ]
        for role, uid, div, harapan in kasus:
            with self.subTest(role=role, uid=uid, div=div):
                self.assertEqual(_boleh_ubah_status(role, uid, div, self.tugas), harapan)


class TestMonitoringNumpy(unittest.TestCase):
    def test_ringkas_data_kosong_tanpa_bagi_nol(self):
        r = monitoring._ringkas(np.array([], dtype=object))
        self.assertEqual((r["total"], r["persen"]), (0, 0))

    def test_ringkas_menghitung_persen(self):
        s = np.array(["Selesai", "Selesai", "Tertunda", "Belum Dimulai"], dtype=object)
        r = monitoring._ringkas(s)
        self.assertEqual((r["total"], r["selesai"], r["tertunda"], r["belum"]), (4, 2, 1, 1))
        self.assertEqual(r["persen"], 50.0)

    def test_tugas_kritis_klasifikasi_batas(self):
        hari = date(2026, 12, 7)

        def baris(i, selisih):
            return (f"T{i}", "n", hari + timedelta(days=selisih), "Acara", "PIC", 3)

        # repository sudah membuang tugas Selesai; di sini cek pemilahan hari
        data = [baris(1, -2), baris(2, -1), baris(3, 0), baris(4, 3)]
        with patch.object(monitoring, "ambil_tasks_kritis", return_value=data):
            hasil = monitoring.cari_tugas_kritis(None, hari_ini=hari)
        self.assertEqual([r[0] for r in hasil["terlambat"]], ["T1", "T2"])
        self.assertEqual([r[0] for r in hasil["mendekati"]], ["T3", "T4"])  # 0 dan 3 hari
        self.assertEqual(hasil["terlambat"][0][-1], -2)

    def test_tugas_kritis_kosong(self):
        with patch.object(monitoring, "ambil_tasks_kritis", return_value=[]):
            self.assertEqual(monitoring.cari_tugas_kritis(None), {"terlambat": [], "mendekati": []})


if __name__ == "__main__":
    unittest.main()
