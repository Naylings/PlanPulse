"""Konfigurasi konstan untuk PlanPulse CLI Versi 1 (MVP)."""

from __future__ import annotations

# Nilai baku untuk status tugas, prioritas, urgensi, status event, eskalasi, dan laporan
STATUS_TUGAS = ("Belum Dimulai", "Sedang Dikerjakan", "Selesai", "Tertunda")
PRIORITAS_TUGAS = ("Rendah", "Sedang", "Tinggi")
URGENSI_KENDALA = ("Rendah", "Sedang", "Tinggi")
STATUS_EVENT = ("Persiapan", "Berjalan", "Selesai")
STATUS_ESKALASI = ("Dilaporkan", "Ditindaklanjuti", "Dieskalasi", "Selesai")
JENIS_LAPORAN = ("Progres", "Kendala", "Tugas Selesai")

# Batas hari untuk menandai deadline yang sudah dekat
BATAS_HARI = 3

# Lokasi default file log aktivitas dan folder lampiran
LOG_PATH = "logs/app.log"
ATTACHMENTS_DIR = "attachments"

# Matriks hak akses tiap role sesuai README bagian 4
ROLE_PERMISSIONS = {
    "PM": {
        "dashboard": True,
        "filter_cari": True,
        "laporan": True,
        "kelola_event": True,
        "kelola_tugas": True,
        "update_status": True,
        "audit_trail": True,
        "ekspor_pdf": True,
        "ekspor_csv": True,
        "kelola_akun": False,
        "ubah_role": False,
    },
    "KOORDINATOR": {
        "dashboard": True,
        "filter_cari": True,
        "laporan": False,
        "kelola_event": True,
        "kelola_tugas": True,
        "update_status": True,
        "audit_trail": False,
        "ekspor_pdf": False,
        "ekspor_csv": False,
        "kelola_akun": False,
        "ubah_role": False,
    },
    "PIC": {
        "dashboard": False,
        "filter_cari": False,
        "laporan": False,
        "kelola_event": False,
        "kelola_tugas": False,
        "update_status": True,
        "audit_trail": False,
        "ekspor_pdf": False,
        "ekspor_csv": False,
        "kelola_akun": False,
        "ubah_role": False,
    },
    "ADMIN": {
        "dashboard": False,
        "filter_cari": False,
        "laporan": True,
        "kelola_event": False,
        "kelola_tugas": False,
        "update_status": False,
        "audit_trail": True,
        "ekspor_pdf": True,
        "ekspor_csv": True,
        "kelola_akun": False,
        "ubah_role": False,
    },
    "IT": {
        "dashboard": False,
        "filter_cari": False,
        "laporan": False,
        "kelola_event": False,
        "kelola_tugas": False,
        "update_status": False,
        "audit_trail": False,
        "ekspor_pdf": False,
        "ekspor_csv": False,
        "kelola_akun": True,
        "ubah_role": True,
    },
}
