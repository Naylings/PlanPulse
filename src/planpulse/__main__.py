"""Titik masuk utama aplikasi PlanPulse CLI."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from planpulse.database import KoneksiMariaDB, load_config
from planpulse.division import Division, get_divisions_by_event, insert_division
from planpulse.event import Event, get_all_events, init_db, insert_event
from planpulse.file_handler import (
    baca_csv_pandas,
    baca_teks,
    ekspor_csv_pandas,
    tulis_teks,
)
from planpulse.issue import Issue, get_issues_by_task, insert_issue
from planpulse.menu import dapatkan_pilihan, tampilkan_menu
from planpulse.task import (
    Task,
    get_tasks_by_event,
    insert_task,
    update_task_priority,
    update_task_status,
)


def tampilkan_today() -> None:
    """Menampilkan informasi hari ini."""
    today = datetime.now(ZoneInfo("Asia/Jakarta")).date()
    print(f"Hari ini: {today.strftime('%Y-%m-%d')}")


def fitting_demo() -> None:
    """Demo fitting sederhana."""
    print("\n=== Fitting Demo ===")
    print("Menampilkan contoh data event, divisi, tugas, dan issue.")
    print("========================================================")


def demo_file_operations() -> None:
    """Demo operasi file baca/tulis."""
    print("\n--- Demo File Operations ---")

    tulis_teks(
        Path("data/samples/teks_demo.txt"), "Halo PlanPulse\nIni adalah demo file teks."
    )
    konten = baca_teks(Path("data/samples/teks_demo.txt"))
    print(f"Baca teks: {konten.strip()}")

    df = pd.DataFrame(
        {
            "id": ["T001", "T002", "T003"],
            "nama": ["Task 1", "Task 2", "Task 3"],
            "status": ["Belum Mulai", "Proses", "Selesai"],
        }
    )
    ekspor_csv_pandas(df, Path("data/samples/tasks_demo.csv"))
    df_baca = baca_csv_pandas(Path("data/samples/tasks_demo.csv"))
    print("Data CSV:")
    print(df_baca.to_string())


def demo_database() -> None:
    """Demo koneksi dan CRUD ke MariaDB."""
    print("\n--- Database Demo ---")
    config = load_config()
    print(
        f"Konfigurasi: host={config.get('host', 'localhost')}, db={config.get('name', '-')}"
    )

    db = KoneksiMariaDB(config)
    if db.sambungkan():
        print("Koneksi berhasil!")

        init_db()

        ev = Event(
            event_id="EV001",
            event_name="Demo Event",
            start_date="2026-01-01",
            end_date="2026-12-31",
        )
        rows = insert_event(ev)
        print(f"INSERT Event: {rows} baris")

        div = Division(
            division_id="D001",
            event_id="EV001",
            division_name="Divisi A",
            coordinator="John",
        )
        rows = insert_division(div)
        print(f"INSERT Divisi: {rows} baris")

        task = Task(
            task_id="T001",
            event_id="EV001",
            division_id="D001",
            task_name="Tugas SOP A",
            pic="PIC A",
            deadline="2026-12-15",
            priority="Tinggi",
            status="Belum Mulai",
        )
        rows = insert_task(task)
        print(f"INSERT Tugas: {rows} baris")

        issue = Issue(
            issue_id="I001",
            task_id="T001",
            reported_by="PIC A",
            description="Kendala waktu",
            urgency="Sedang",
        )
        rows = insert_issue(issue)
        print(f"INSERT Issue: {rows} baris")

        events = get_all_events()
        print(f"\nEvents ({len(events)}):")
        for e in events:
            print(f"  {e}")

        divs = get_divisions_by_event("EV001")
        print(f"\nDivisions for EV001 ({len(divs)}):")
        for d in divs:
            print(f"  {d}")

        tasks = get_tasks_by_event("EV001")
        print(f"\nTasks for EV001 ({len(tasks)}):")
        for t in tasks:
            print(f"  {t}")

        issues = get_issues_by_task("T001")
        print(f"\nIssues for T001 ({len(issues)}):")
        for i in issues:
            print(f"  {i}")

        rows = update_task_status("T001", "Proses")
        print(f"\nUPDATE Status T001 jadi Proses: {rows} baris")

        rows = update_task_priority("T001", "Sedang")
        print(f"UPDATE Prioritas T001 jadi Sedang: {rows} baris")

        db.tutup_koneksi()
    else:
        print("Koneksi gagal - pastikan MariaDB running dan konfigurasi benar")


def main() -> None:
    """Titik masuk utama aplikasi."""
    print("================================")
    print("         PlanPulse CLI")
    print(" Event & Task Monitoring System ")
    print("================================")

    while True:
        tampilkan_menu(
            ["Filing Demo", "Database Demo", "Keluar"],
            "PlanPulse — Utama",
        )
        pilihan = dapatkan_pilihan(2)

        if pilihan == 1:
            demo_file_operations()
        elif pilihan == 2:
            demo_database()
        elif pilihan == 0:
            print("Sampai jumpa!")
            break


if __name__ == "__main__":
    main()
