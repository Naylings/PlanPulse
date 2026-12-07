"""PlanPulse CLI Constant Configuration (Version 1 - MVP).

Constants: task status, task priorities, urgency levels, event status,
escalation status, and report types.
"""

from __future__ import annotations

# Standard values for task status, priorities, urgency, event status,
# escalation status, and report types
STATUS_TASKS = ("Belum Mulai", "Sedang Dikerjakan", "Selesai", "Tertunda")
PRIORITAS_TASKS = ("Rendah", "Sedang", "Tinggi")
URGENSI_KENDALA = ("Rendah", "Sedang", "Tinggi")
STATUS_EVENT = ("Persiapan", "Berjalan", "Selesai")
STATUS_ESKALASI = ("Dilaporkan", "Ditindaklanjuti", "Dieskalasi", "Selesai")
JENIS_LAPORAN = ("Progres", "Kendala", "Tugas Selesai")

# Default hours threshold for marking a deadline as near
BATAS_HARI = 3

# Default paths for log file and attachments directory
LOG_PATH = "logs/app.log"
ATTACHMENTS_DIR = "attachments"

# Role-based access control matrix per README Section 4.
# Each role maps to a dictionary of feature permissions (True = allowed, False = denied).
# Per README Section 4 (lines 159-170), only IT_ADMIN manages accounts/roles;
# PIC does not create/manage tasks (kelola_tugas is PM and KOORDINATOR only).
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
