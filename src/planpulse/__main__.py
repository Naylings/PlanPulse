"""Titik masuk PlanPulse CLI. Jalankan dari folder src/: python -m planpulse"""

from __future__ import annotations

from planpulse.cli.menu_utama import jalankan_aplikasi


def main() -> None:
    """Mulai aplikasi: login lalu menu sesuai role."""
    jalankan_aplikasi()


if __name__ == "__main__":
    main()
