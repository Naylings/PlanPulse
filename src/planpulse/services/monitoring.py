"""Modul monitoring: dashboard, filter/cari/sortir, tugas kritis (Proses 4.1 s.d. 4.3).

Perhitungan progres dan deadline memakai array NumPy (FR-01, FR-08); pencarian dan
pengurutan memakai algoritma buatan sendiri di utils/search_sort.py (FR-02).
Seluruh SQL berada di repositories/ (aturan lapisan README bagian 3).

Pembatasan divisi (README bagian 4): KOORDINATOR hanya melihat divisinya, sehingga
fungsi di sini menerima ``division_id`` opsional. PM/ADMIN memanggilnya tanpa divisi.
"""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from planpulse.config import BATAS_HARI, PRIORITAS_TUGAS, STATUS_TUGAS
from planpulse.repositories.task_repo import (
    ambil_status_divisi_tasks,
    ambil_status_tasks,
    ambil_tasks_kritis,
    ambil_tasks_theo_event,
    ambil_tasks_untuk_sortir,
    cari_tasks_theo_kriteria,
    filter_tasks_repo,
)
from planpulse.services.auth import periksa_hak_akses
from planpulse.utils.search_sort import (
    binary_search_id,
    cek_urutan_status,
    insertion_sort_data,
    linear_search_keyword,
    urutkan_dengan_argsort,
)
from planpulse.utils.validators import (
    validasi_bukan_kosong,
    validasi_status_tugas,
    validasi_tanggal_YYYY_MM_DD,
)

# Kolom hasil sortir_tugas (dipakai CLI untuk mencetak tabel)
_KOLOM_SORTIR = ["task_id", "nama", "deadline", "priority", "status", "pic", "divisi"]
_URUTAN_PRIORITAS = {p: idx for idx, p in enumerate(PRIORITAS_TUGAS, start=1)}


def _hitung_status(status: np.ndarray) -> dict[str, int]:
    """Hitung jumlah tugas per status baku dengan np.unique (FR-01)."""
    dasar = {s: 0 for s in STATUS_TUGAS}
    if status.size:
        label, jumlah = np.unique(status, return_counts=True)
        for nama, n in zip(label, jumlah):
            if str(nama) in dasar:
                dasar[str(nama)] = int(n)
    return dasar


def _ringkas(status: np.ndarray) -> dict:
    """Bangun ringkasan progres dari array status satu kelompok tugas."""
    status_belum, status_berjalan, status_selesai, status_tertunda = STATUS_TUGAS
    dasar = _hitung_status(status)
    total = sum(dasar.values())
    # np.mean(status == status_selesai) = proporsi tugas selesai; 0 bila data kosong
    persen = round(float(np.mean(status == status_selesai)) * 100, 1) if total > 0 else 0
    return {
        "total": total,
        "selesai": dasar[status_selesai],
        "berjalan": dasar[status_berjalan],
        "belum": dasar[status_belum],
        "tertunda": dasar[status_tertunda],
        "persen": persen,
    }


def _selesaikan_scope_monitoring(
    koneksi,
    fitur: str,
    division_id: str | None,
    actor_role: str | None,
    actor_division_id: str | None,
    pesan_izin: str,
) -> str | None:
    """Tegakkan hak akses role dan batasi scope divisi untuk KOORDINATOR."""
    if actor_role is None:
        return division_id
    periksa_hak_akses(koneksi, actor_role, fitur, pesan_izin)
    if actor_role == "KOORDINATOR":
        if actor_division_id is None and division_id is None:
            raise PermissionError(
                "[GAGAL] Koordinator belum terhubung ke divisi mana pun."
            )
        if (
            division_id is not None
            and actor_division_id is not None
            and str(division_id) != str(actor_division_id)
        ):
            raise PermissionError(
                "[GAGAL] Koordinator hanya dapat mengakses data divisinya sendiri."
            )
        return str(actor_division_id if actor_division_id is not None else division_id)
    return division_id


def _saring_kata_kunci(
    baris: list[tuple], keyword: str, index_kolom: int = 1
) -> list[tuple]:
    """Saring daftar baris memakai linear_search_keyword pada kolom teks tertentu."""
    daftar_teks = [r[index_kolom] for r in baris]
    hasil: list[tuple] = []
    mulai = 0
    while True:
        posisi = linear_search_keyword(daftar_teks[mulai:], keyword)
        if posisi is None:
            break
        hasil.append(baris[mulai + posisi])
        mulai += posisi + 1
    return hasil


def hitung_progres_total(
    koneksi,
    division_id: str | None = None,
    actor_role: str | None = None,
    actor_division_id: str | None = None,
) -> dict:
    """Hitung progres keseluruhan (FR-01), opsional dibatasi satu divisi.

    Returns:
        Dictionary: total, selesai, berjalan, belum, tertunda, persen.
        Data kosong menghasilkan persen 0 (tanpa pembagian nol).
    """
    division_id = _selesaikan_scope_monitoring(
        koneksi,
        "dashboard",
        division_id,
        actor_role,
        actor_division_id,
        "[GAGAL] Tidak berwenang mengakses dashboard progres.",
    )
    baris = ambil_status_tasks(koneksi, division_id)
    status = np.array([r[0] for r in baris], dtype=object)
    return _ringkas(status)


def hitung_progres_per_divisi(
    koneksi,
    division_id: str | None = None,
    actor_role: str | None = None,
    actor_division_id: str | None = None,
) -> dict:
    """Hitung progres per divisi (FR-01).

    Returns:
        Dictionary nama_divisi -> {total, selesai, berjalan, belum, tertunda, persen}.
    """
    division_id = _selesaikan_scope_monitoring(
        koneksi,
        "dashboard",
        division_id,
        actor_role,
        actor_division_id,
        "[GAGAL] Tidak berwenang mengakses dashboard progres per divisi.",
    )
    baris = ambil_status_divisi_tasks(koneksi, division_id)
    if not baris:
        return {}
    divisi = np.array([r[0] for r in baris], dtype=object)
    status = np.array([r[1] for r in baris], dtype=object)
    hasil: dict[str, dict] = {}
    for nama in sorted({str(d) for d in divisi}):
        # Masking boolean: ambil hanya status milik divisi ini
        hasil[nama] = _ringkas(status[divisi == nama])
    return hasil


def rekap_status(
    koneksi,
    division_id: str | None = None,
    actor_role: str | None = None,
    actor_division_id: str | None = None,
) -> dict:
    """Rekap jumlah tugas per status (FR-01)."""
    return hitung_progres_total(
        koneksi,
        division_id=division_id,
        actor_role=actor_role,
        actor_division_id=actor_division_id,
    )


def _ke_date(nilai) -> date:
    """Pastikan deadline bertipe date (konektor dapat mengembalikan str)."""
    if isinstance(nilai, date):
        return nilai
    return date.fromisoformat(str(nilai)[:10])


def cari_tugas_kritis(
    koneksi,
    user_id: int | None = None,
    division_id: str | None = None,
    hari_ini: date | None = None,
    batas_hari: int = BATAS_HARI,
) -> dict[str, list[tuple]]:
    """Klasifikasikan tugas belum selesai: terlambat dan mendekati deadline (FR-08).

    Sisa hari dihitung sebagai array NumPy lalu dipilah dengan np.where.
    Tugas berstatus Selesai tidak pernah ikut (difilter di repository).

    Returns:
        {"terlambat": [...], "mendekati": [...]}; tiap baris berisi
        (task_id, nama, deadline, nama_divisi, pic_nama, pic_id, sisa_hari).
    """
    baris = ambil_tasks_kritis(
        koneksi, user_id=user_id, division_id=division_id, batas_hari=batas_hari
    )
    baris = [r for r in baris if r[2] is not None]
    if not baris:
        return {"terlambat": [], "mendekati": []}
    acuan = hari_ini or datetime.now(ZoneInfo("Asia/Jakarta")).date()
    sisa = np.array([(_ke_date(r[2]) - acuan).days for r in baris])
    idx_terlambat = np.where(sisa < 0)[0]
    idx_mendekati = np.where((sisa >= 0) & (sisa <= batas_hari))[0]
    return {
        "terlambat": [tuple(baris[i]) + (int(sisa[i]),) for i in idx_terlambat],
        "mendekati": [tuple(baris[i]) + (int(sisa[i]),) for i in idx_mendekati],
    }


def filter_tugas(
    koneksi,
    event_id: str | None = None,
    pic: str | int | None = None,
    status: str | None = None,
    mulai_tgl: str | None = None,
    akhir_tgl: str | None = None,
    division_id: str | None = None,
    keyword: str | None = None,
    actor_role: str | None = None,
    actor_division_id: str | None = None,
) -> list[tuple]:
    """Filter tugas menurut event, divisi, PIC, status, deadline, dan kata kunci (FR-02).

    Kombinasi filter dengan kata kunci menghasilkan irisan dari seluruh kriteria.

    Raises:
        ValueError: status filter atau format tanggal tidak valid.
        PermissionError: aktor tidak berwenang atau Koordinator mengakses divisi lain.
    """
    division_id = _selesaikan_scope_monitoring(
        koneksi,
        "filter_cari",
        division_id,
        actor_role,
        actor_division_id,
        "[GAGAL] Tidak berwenang memfilter tugas.",
    )
    if status is not None:
        valid, pesan = validasi_status_tugas(status)
        if not valid:
            raise ValueError(pesan)
    for tgl, label in ((mulai_tgl, "mulai_tgl"), (akhir_tgl, "akhir_tgl")):
        valid, pesan = validasi_tanggal_YYYY_MM_DD(tgl, label)
        if not valid:
            raise ValueError(pesan)
    if mulai_tgl is not None and akhir_tgl is not None and mulai_tgl > akhir_tgl:
        raise ValueError("Tanggal mulai tidak boleh lebih besar dari tanggal akhir.")

    hasil = filter_tasks_repo(
        koneksi,
        event_id=event_id,
        division_id=division_id,
        pic_id=pic,
        status=status,
        mulai_tgl=mulai_tgl,
        akhir_tgl=akhir_tgl,
    )
    if keyword is not None and keyword.strip():
        return _saring_kata_kunci(hasil, keyword.strip())
    return hasil


def cari_tugas(
    koneksi,
    kriteria: str,
    nilai: str,
    event_id: str | None = None,
    division_id: str | None = None,
    actor_role: str | None = None,
    actor_division_id: str | None = None,
) -> list[tuple]:
    """Cari tugas menurut id, nama, pic, status, atau semua dalam satu event (FR-02).

    - id   : binary search pada ID yang sudah diurutkan.
    - nama : linear search kata kunci (cocok sebagian, tidak peka huruf besar/kecil).
    - pic/status : pencocokan lewat query (pic mendukung ID atau nama).

    Returns:
        Baris (task_id, nama, deadline, prioritas, status).

    Raises:
        ValueError: kriteria tidak didukung, kata kunci kosong, atau status tidak valid.
        PermissionError: aktor tidak berwenang atau Koordinator mengakses divisi lain.
    """
    division_id = _selesaikan_scope_monitoring(
        koneksi,
        "filter_cari",
        division_id,
        actor_role,
        actor_division_id,
        "[GAGAL] Tidak berwenang mencari tugas.",
    )
    kriteria = kriteria.strip().lower()

    if kriteria == "semua" and event_id:
        baris = ambil_tasks_theo_event(koneksi, event_id)
        if division_id is not None:
            baris = [r for r in baris if str(r[4]) == str(division_id)]
        return baris

    valid, pesan = validasi_bukan_kosong(nilai, "nilai pencarian")
    if not valid:
        raise ValueError(pesan)
    nilai_bersih = nilai.strip()

    if kriteria == "id":
        baris = ambil_tasks_untuk_sortir(
            koneksi, event_id=event_id, division_id=division_id
        )
        baris = sorted(baris, key=lambda r: r[0])  # prasyarat binary search
        posisi = binary_search_id([r[0] for r in baris], nilai_bersih)
        return [] if posisi is None else [tuple(baris[posisi][:5])]

    if kriteria == "nama":
        baris = ambil_tasks_untuk_sortir(
            koneksi, event_id=event_id, division_id=division_id
        )
        return [tuple(r[:5]) for r in _saring_kata_kunci(baris, nilai_bersih)]

    if kriteria in ("pic", "status"):
        if kriteria == "status":
            valid, pesan = validasi_status_tugas(nilai_bersih)
            if not valid:
                raise ValueError(pesan)
        return cari_tasks_theo_kriteria(
            koneksi,
            kriteria,
            nilai_bersih,
            division_id=division_id,
            event_id=event_id,
        )

    raise ValueError(
        f"Kriteria pencarian '{kriteria}' tidak didukung. Gunakan: id, nama, pic, status."
    )


def sortir_tugas(
    koneksi,
    event_id: str | None = None,
    theo: str = "deadline",
    division_id: str | None = None,
    metode: str = "manual",
    actor_role: str | None = None,
    actor_division_id: str | None = None,
) -> pd.DataFrame:
    """Urutkan tugas menurut deadline, priority, nama, atau status (FR-02).

    Args:
        theo: deadline (terdekat dulu), priority (Tinggi dulu), nama (A-Z), status.
        metode: "manual" memakai insertion sort buatan sendiri; "numpy" memakai
            np.argsort. Keduanya menghasilkan urutan yang sama.

    Raises:
        ValueError: kriteria sortir atau metode tidak didukung.
        PermissionError: aktor tidak berwenang atau Koordinator mengakses divisi lain.
    """
    division_id = _selesaikan_scope_monitoring(
        koneksi,
        "filter_cari",
        division_id,
        actor_role,
        actor_division_id,
        "[GAGAL] Tidak berwenang mengurutkan tugas.",
    )
    theo_norm = theo.strip().lower()
    if theo_norm == "prioritas":
        theo_norm = "priority"
    if theo_norm not in ("deadline", "priority", "nama", "status"):
        raise ValueError(
            f"Kriteria sorting '{theo}' tidak didukung. "
            "Gunakan: deadline, priority, nama, status."
        )
    metode_norm = metode.strip().lower()
    if metode_norm not in ("manual", "numpy"):
        raise ValueError("Metode sortir harus 'manual' atau 'numpy'.")

    baris = ambil_tasks_untuk_sortir(koneksi, event_id=event_id, division_id=division_id)
    if not baris:
        return pd.DataFrame(columns=_KOLOM_SORTIR)

    data = [dict(zip(_KOLOM_SORTIR, r)) for r in baris]
    if theo_norm == "priority":
        kunci, turun = "_rank", True
        for d in data:
            d["_rank"] = _URUTAN_PRIORITAS.get(d["priority"], 0)
    elif theo_norm == "status":
        kunci, turun = "_rank", False
        for d in data:
            d["_rank"] = cek_urutan_status(d["status"])
    elif theo_norm == "deadline":
        kunci, turun = "_rank", False
        for d in data:
            d["_rank"] = _ke_date(d["deadline"]) if d.get("deadline") is not None else date.max
    else:
        kunci, turun = theo_norm, False

    urut = insertion_sort_data if metode_norm == "manual" else urutkan_dengan_argsort
    terurut = urut(data, kunci, turun)
    return pd.DataFrame(terurut, columns=_KOLOM_SORTIR)


def tampilkan_dashboard(
    koneksi,
    division_id: str | None = None,
    hari_ini: date | None = None,
    actor_role: str | None = None,
    actor_division_id: str | None = None,
) -> None:
    """Cetak dashboard progres (FR-01) dan ringkasan tugas kritis (FR-08).

    division_id membatasi dashboard ke satu divisi (untuk KOORDINATOR).
    """
    division_id = _selesaikan_scope_monitoring(
        koneksi,
        "dashboard",
        division_id,
        actor_role,
        actor_division_id,
        "[GAGAL] Tidak berwenang mengakses dashboard.",
    )
    total = hitung_progres_total(koneksi, division_id)
    per_divisi = hitung_progres_per_divisi(koneksi, division_id)
    kritis = cari_tugas_kritis(koneksi, division_id=division_id, hari_ini=hari_ini)

    print("\n=== DASHBOARD ===")
    print(f"Progres keseluruhan : {total['persen']} %")
    print(
        f"Rekap status        : Belum {total['belum']} | Sedang {total['berjalan']} | "
        f"Selesai {total['selesai']} | Tertunda {total['tertunda']}"
    )
    if per_divisi:
        ringkas = " | ".join(f"{n} {d['persen']} %" for n, d in per_divisi.items())
        print(f"Progres per divisi  : {ringkas}")
    else:
        print("Progres per divisi  : (belum ada data)")
    print(
        f"Tugas terlambat     : {len(kritis['terlambat'])} | "
        f"Mendekati deadline (<= {BATAS_HARI} hari): {len(kritis['mendekati'])}"
    )

    for judul, kunci in (("Terlambat", "terlambat"), ("Mendekati deadline", "mendekati")):
        if kritis[kunci]:
            print(f"\n{judul}:")
            for r in kritis[kunci]:
                print(f"  - {r[0]} {r[1]} (deadline {r[2]}, {r[3]}, PIC: {r[4]})")
