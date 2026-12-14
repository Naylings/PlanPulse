"""Fungsi searching dan sorting untuk PlanPulse Versi 1 (MF).

Menerapkan algoritma linear search dan binary search, serta insertion sort
sebagaimana diajarkan di kelas. Fungsi-fungsi ini dirancang untuk
dipakai di layer `services` dan harus terlihat/dapat didemonstrasikan.

Konsep kunci:
- Linear search: pencarian kata kunci bagian-bagian, tidak peka huruf besar/kecil.
- Binary search: hanya pada data yang sudah diurutkan berdasarkan ID.
- Insertion sort: pengurutan manual untuk deadline dan prioritas.
- Fungsi-bawaan NumPy/pandas boleh digunakan tetapi harus dijelaskan fungsinya.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from planpulse.config import STATUS_TUGAS


def linear_search_keyword(data: list[Any], keyword: str) -> int | None:
    """Linear search kata kunci pada data.

    Mencari apakah keyword muncul pada salah satu elemen data.
    Pencarian tidak peka huruf besar/kecil (case-insensitive).

    Args:
        data: List data yang dicari.
        keyword: Kata kunci yang dicari.

    Returns:
        Indeks ditemukan atau None jika tidak ditemukan.
    """
    if not isinstance(keyword, str) or keyword.strip() == "":
        return None
    keyword_lower = keyword.strip().lower()
    for i, item in enumerate(data):
        if isinstance(item, str) and keyword_lower in item.lower():
            return i
    return None


def binary_search_id(data_terurut: list[Any], target_id: Any) -> int | None:
    """Binary search ID pada data yang sudah diurutkan.

    Hanya digunakan jika data sudah diurutkan berdasarkan ID secara ascending.
    Jika data tidak terurut, hasil tidak dipastikan.

    Args:
        data_terurut: List data yang sudah diurutkan menurut ID.
        target_id: ID yang dicari.

    Returns:
        Indeks ditemukan atau None jika tidak ditemukan.
    """
    rendah = 0
    tinggi = len(data_terurut) - 1

    while rendah <= tinggi:
        tengah = (rendah + tinggi) // 2
        mid = data_terurut[tengah]

        try:
            if mid == target_id:
                return tengah
            elif mid < target_id:
                rendah = tengah + 1
            else:
                tinggi = tengah - 1
        except TypeError:
            return None

    return None


def _perlu_geser(kiri: Any, kanan: Any, reverse: bool) -> bool:
    if kiri is None or kanan is None:
        return False
    return bool(kiri < kanan) if reverse else bool(kiri > kanan)


def insertion_sort_data(
    data: list[dict[str, Any]], key: str, reverse: bool = False
) -> list[dict[str, Any]]:
    """Sortir data menggunakan algoritma insertion sort berdasarkan kunci tertentu.

    Digunakan untuk urutan deadline dan prioritas tugas.
    Algoritma ini stabil (stable) dan bekerja baik pada data berukuran kecil.

    Args:
        data: List of dictionaries/data yang akan di-sortir.
        key: Kunci dictionary untuk di-sortir.
        reverse: Jika True, urutan menurun; False, menurut ascending.

    Returns:
        List of dictionaries yang sudah di-sortir.
    """
    hasil = list(data)
    for i in range(1, len(hasil)):
        elemen = hasil[i]
        kunci = elemen.get(key)
        j = i - 1
        while j >= 0 and _perlu_geser(hasil[j].get(key), kunci, reverse):
            hasil[j + 1] = hasil[j]
            j -= 1
        hasil[j + 1] = elemen
    return hasil


def urutkan_dengan_argsort(
    data: list[dict[str, Any]], key: str, reverse: bool = False
) -> list[dict[str, Any]]:
    """Sortir data memakai numpy.argsort (pembanding insertion_sort_data).

    np.argsort mengembalikan urutan indeks yang akan mengurutkan array. Dengan
    kind="stable", elemen bernilai sama tetap pada urutan semula, sama seperti
    insertion sort, sehingga hasil kedua fungsi harus identik.

    Args:
        data: List of dictionaries yang akan disortir.
        key: Kunci dictionary untuk disortir.
        reverse: Jika True, urutan menurun (elemen sama tetap urutan semula).

    Returns:
        List of dictionaries baru yang sudah disortir.
    """
    if not data:
        return []
    nilai = np.array([d.get(key) for d in data], dtype=object)
    if reverse:
        # argsort stabil pada array terbalik, lalu dibalik, menjaga urutan seri
        n = len(data)
        urutan = (n - 1) - np.argsort(nilai[::-1], kind="stable")[::-1]
    else:
        urutan = np.argsort(nilai, kind="stable")
    return [data[int(i)] for i in urutan]


def cek_urutan_status(status: str) -> int:
    """Kembalikan prioritas urutan status untuk sorting kustom.

    Urutan kustom: Belum Dimulai < Sedang Dikerjakan < Selesai < Tertunda
    Fungsi ini digunakan oleh layer services untuk mengurutkan status.

    Args:
        status: Status tugas.

    Returns:
        Urutan numerik status.
    """
    urutan = {status: idx for idx, status in enumerate(STATUS_TUGAS, start=1)}
    return urutan.get(status, 0)
