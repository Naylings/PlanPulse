"""Modul laporan progres & ekspor (Proses 5.1 s.d. 5.3) untuk PlanPulse Versi 1 (MF).

Menyediakan fungsi menyusun laporan dengan pandas, ekspor CSV/PDF,
serta akses bukti penyelesaian dan riwayat perubahan (FR-10, FR-11).
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import cast
from zoneinfo import ZoneInfo

import pandas as pd

from planpulse.config import STATUS_TUGAS
from planpulse.repositories.event_repo import ambil_satu_event_id
from planpulse.repositories.history_repo import (
    ambil_history_theo_task,
    ambil_semua_history,
)
from planpulse.repositories.koneksi import KoneksiMariaDB
from planpulse.repositories.report_repo import (
    ambil_data_laporan_kendala,
    ambil_data_laporan_progres,
    ambil_semua_lampiran_bukti,
    tambah_report,
)
from planpulse.services.auth import periksa_hak_akses
from planpulse.utils.validators import (
    validasi_jenis_laporan,
    validasi_tanggal_YYYY_MM_DD,
)

_PROGRES_COLUMNS = ["task_id", "nama_tugas", "status", "divisi", "pic", "deadline"]
_KENDALA_COLUMNS = [
    "issue_id",
    "task_id",
    "nama_tugas",
    "divisi",
    "pelapor",
    "urgensi",
    "status_eskalasi",
    "tindak_lanjut",
]


def susun_laporan(
    koneksi: KoneksiMariaDB,
    jenis: str,
    event_id: int | str | None = None,
    division_id: int | str | None = None,
    tgl_awal: str | None = None,
    tgl_akhir: str | None = None,
    dibuat_oleh: int | None = None,
    actor_role: str | None = None,
) -> pd.DataFrame:
    """Susun laporan Progres, Kendala, atau Tugas Selesai menggunakan pandas."""
    _ = dibuat_oleh
    if actor_role is not None:
        periksa_hak_akses(
            koneksi,
            actor_role,
            "laporan",
            "[GAGAL] Tidak berwenang menyusun atau membuka laporan.",
        )
    valid, pesan = validasi_jenis_laporan(jenis)
    if not valid:
        raise ValueError(pesan)
    valid, pesan = validasi_tanggal_YYYY_MM_DD(tgl_awal, "tgl_awal")
    if not valid:
        raise ValueError(pesan)
    valid, pesan = validasi_tanggal_YYYY_MM_DD(tgl_akhir, "tgl_akhir")
    if not valid:
        raise ValueError(pesan)

    if jenis == "Kendala":
        rows = ambil_data_laporan_kendala(
            koneksi, event_id=event_id, division_id=division_id
        )
        if not rows:
            return pd.DataFrame(columns=_KENDALA_COLUMNS)
        return pd.DataFrame(rows, columns=_KENDALA_COLUMNS)

    # Untuk jenis Progres dan Tugas Selesai, ambil data tugas dari repository
    rows = ambil_data_laporan_progres(
        koneksi,
        event_id=event_id,
        division_id=division_id,
        tgl_awal=tgl_awal,
        tgl_akhir=tgl_akhir,
    )
    if not rows:
        return pd.DataFrame(columns=_PROGRES_COLUMNS)

    df = pd.DataFrame(rows, columns=_PROGRES_COLUMNS)
    if jenis == "Tugas Selesai":
        # Saring hanya tugas yang sudah berstatus Selesai
        mask = df["status"] == STATUS_TUGAS[2]
        filtered = cast(pd.DataFrame, df.loc[mask])
        return filtered.reset_index(drop=True)
    return df


def _siapkan_path_ekspor(
    koneksi: KoneksiMariaDB,
    jenis: str,
    ext: str,
    path_file: str | None = None,
) -> Path:
    # Bangun nama file berstempel waktu di data/exports/ agar laporan lama tidak tertimpa
    if path_file is not None:
        target = Path(path_file)
    else:
        event_name = ambil_satu_event_id(koneksi) or "unknown"
        timestamp = datetime.now(ZoneInfo("Asia/Jakarta")).strftime("%Y%m%d_%H%M%S")
        jenis_slug = jenis.lower().replace(" ", "_")
        folder = Path("data/exports")
        base = f"laporan_{jenis_slug}_{event_name}_{timestamp}"
        target = folder / f"{base}.{ext}"
        urut = 1
        while target.exists():
            target = folder / f"{base}_{urut}.{ext}"
            urut += 1

    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def ekspor_csv(
    koneksi: KoneksiMariaDB,
    jenis: str,
    event_id: int | str | None = None,
    division_id: int | str | None = None,
    tgl_awal: str | None = None,
    tgl_akhir: str | None = None,
    dibuat_oleh: int | None = None,
    path_file: str | None = None,
    actor_role: str | None = None,
) -> str:
    """Ekspor laporan ke file CSV dan catat metadata ke tabel reports."""
    if actor_role is not None:
        periksa_hak_akses(
            koneksi,
            actor_role,
            "ekspor_csv",
            "[GAGAL] Tidak berwenang mengekspor laporan CSV.",
        )
    df = susun_laporan(
        koneksi,
        jenis,
        event_id,
        division_id,
        tgl_awal,
        tgl_akhir,
        dibuat_oleh,
        actor_role=actor_role,
    )
    if df.empty:
        raise ValueError("Tidak ada data untuk diekspor.")

    target = _siapkan_path_ekspor(koneksi, jenis, "csv", path_file)
    df.to_csv(target, index=False, encoding="utf-8")

    tambah_report(
        koneksi,
        jenis,
        event_id,
        division_id,
        tgl_awal,
        tgl_akhir,
        "CSV",
        str(target),
        dibuat_oleh,
    )
    return str(target)


def ekspor_pdf(
    koneksi: KoneksiMariaDB,
    jenis: str,
    event_id: int | str | None = None,
    division_id: int | str | None = None,
    tgl_awal: str | None = None,
    tgl_akhir: str | None = None,
    dibuat_oleh: int | None = None,
    path_file: str | None = None,
    actor_role: str | None = None,
) -> str:
    """Ekspor laporan ke file PDF menggunakan fpdf2."""
    if actor_role is not None:
        periksa_hak_akses(
            koneksi,
            actor_role,
            "ekspor_pdf",
            "[GAGAL] Tidak berwenang mengekspor laporan PDF.",
        )
    try:
        from fpdf import FPDF
    except ImportError as exc:
        raise ImportError(
            "fpdf2 tidak terinstal. Install dengan: pip install fpdf2"
        ) from exc

    df = susun_laporan(
        koneksi,
        jenis,
        event_id,
        division_id,
        tgl_awal,
        tgl_akhir,
        dibuat_oleh,
        actor_role=actor_role,
    )
    if df.empty:
        raise ValueError("Tidak ada data untuk diekspor ke PDF.")

    target = _siapkan_path_ekspor(koneksi, jenis, "pdf", path_file)

    pdf = FPDF(orientation="L")
    pdf.add_page()
    pdf.set_font("Helvetica", style="B", size=12)
    pdf.cell(
        0, 10, f"Laporan {jenis} PlanPulse", align="C", new_x="LMARGIN", new_y="NEXT"
    )
    pdf.ln(4)

    pdf.set_font("Helvetica", size=9)
    with pdf.table(text_align="LEFT") as table:
        header_row = table.row()
        for col in df.columns:
            header_row.cell(str(col))
        for _, row in df.iterrows():
            data_row = table.row()
            for col in df.columns:
                teks = (
                    str(row[col])
                    .encode("latin-1", errors="replace")
                    .decode("latin-1")
                )
                data_row.cell(teks)

    pdf.output(str(target))

    tambah_report(
        koneksi,
        jenis,
        event_id,
        division_id,
        tgl_awal,
        tgl_akhir,
        "PDF",
        str(target),
        dibuat_oleh,
    )
    return str(target)


def tampilkan_bukti(
    koneksi: KoneksiMariaDB,
    task_id: str | None = None,
    actor_role: str | None = None,
) -> list[tuple]:
    """Ambil daftar lampiran bukti penyelesaian tugas (hanya baca untuk PM/ADMIN)."""
    if actor_role is not None:
        periksa_hak_akses(
            koneksi,
            actor_role,
            "audit_trail",
            "[GAGAL] Tidak berwenang melihat bukti penyelesaian tugas.",
        )
    return ambil_semua_lampiran_bukti(koneksi, task_id=task_id)


def tampilkan_riwayat(
    koneksi: KoneksiMariaDB,
    task_id: str | None = None,
    actor_role: str | None = None,
) -> list[tuple]:
    """Ambil daftar riwayat perubahan tugas (hanya baca untuk PM/ADMIN)."""
    if actor_role is not None:
        periksa_hak_akses(
            koneksi,
            actor_role,
            "audit_trail",
            "[GAGAL] Tidak berwenang melihat riwayat perubahan.",
        )
    if task_id is not None:
        return ambil_history_theo_task(koneksi, task_id)
    return ambil_semua_history(koneksi)
