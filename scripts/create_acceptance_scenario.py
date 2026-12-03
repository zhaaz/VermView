from __future__ import annotations

import argparse
from pathlib import Path

from tests.demo_data import create_demo_data


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Erzeugt einen getrennten VermView-Datenbestand für die manuelle Abnahme."
    )
    parser.add_argument("data_dir", type=Path, help="Neues, leeres Zielverzeichnis")
    args = parser.parse_args()
    summary = create_demo_data(args.data_dir, comprehensive=True)
    print(f"Abnahmeszenario erstellt: {args.data_dir.resolve()}")
    print(
        f"{summary.apartments} Unterkünfte, {summary.customers} Kunden, "
        f"{summary.bookings} Vorgänge"
    )
    print("Start in PowerShell:")
    print(f'$env:VERMVIEW_DATA_DIR="{args.data_dir.resolve()}"')
    print(".\\.venv\\Scripts\\python.exe -m vermview")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
