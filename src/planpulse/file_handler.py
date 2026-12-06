"""Modul untuk operasi file dasar: membaca/menulis CSV dan teks."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import pandas as pd

DATA_DIR = Path(__file__).parent.parent / "data"
SAMPLES_DIR = DATA_DIR / "samples"


def baca_csv(path: Path | str) -> list[dict[str, Any]]:
    """Baca file CSV dan return daftar dictionary.

    Args:
        path: Path ke file CSV.

    Returns:
        Daftar baris data sebagai dictionary.
    """
    path = Path(path)
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)


def tulis_csv(
    path: Path | str, fieldnames: list[str], data: list[dict[str, Any]]
) -> bool:
    """Tulis data ke file CSV.

    Args:
        path: Path file tujuan.
        fieldnames: Nama kolom header.
        data: Daftar dictionary isi.

    Returns:
        True jika berhasil.
    """
    path = Path(path)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)
    return True


def baca_teks(path: Path | str) -> str:
    """Baca konten file teks biasa.

    Args:
        path: Path file.

    Returns:
        Konten file sebagai string.
    """
    path = Path(path)
    if not path.exists():
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def tulis_teks(path: Path | str, konten: str) -> bool:
    """Tulis konten ke file teks.

    Args:
        path: Path file tujuan.
        konten: Konten yang ditulis.

    Returns:
        True jika berhasil.
    """
    path = Path(path)
    with open(path, "w", encoding="utf-8") as f:
        f.write(konten)
    return True


def ekspor_csv_pandas(
    df: pd.DataFrame, path: Path | str, index: bool = False
) -> bool:
    """Ekspor DataFrame pandas ke file CSV.

    Args:
        df: DataFrame pandas.
        path: Path file tujuan.
        index: Tulis indeks ke CSV.

    Returns:
        True jika berhasil.
    """
    path = Path(path)
    df.to_csv(path, index=index, encoding="utf-8")
    return True


def baca_csv_pandas(path: Path | str) -> pd.DataFrame:
    """Baca file CSV menjadi DataFrame pandas.

    Args:
        path: Path file CSV.

    Returns:
        DataFrame pandas.
    """
    path = Path(path)
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path, encoding="utf-8")
