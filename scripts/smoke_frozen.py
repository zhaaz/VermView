from __future__ import annotations

import argparse
import os
import sqlite3
import subprocess
import tempfile
import time
from contextlib import closing
from pathlib import Path

EXPECTED_SCHEMA = "20261230_11"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("executable", type=Path)
    args = parser.parse_args()
    executable = args.executable.resolve()
    if not executable.is_file():
        raise SystemExit(f"Programmdatei fehlt: {executable}")

    with tempfile.TemporaryDirectory(prefix="vermview-frozen-smoke-") as temp_dir:
        data_root = Path(temp_dir)
        environment = os.environ.copy()
        environment["VERMVIEW_DATA_DIR"] = str(data_root)
        environment.setdefault("QT_QPA_PLATFORM", "offscreen")
        process = subprocess.Popen([str(executable)], env=environment)
        try:
            deadline = time.monotonic() + 20
            database = data_root / "data" / "vermview.db"
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(
                        f"VermView wurde vorzeitig mit Code {process.returncode} beendet."
                    )
                if database.is_file() and list((data_root / "backups").glob("*.vvbackup")):
                    break
                time.sleep(0.25)
            else:
                raise RuntimeError(
                    "VermView hat Datenbank und Sicherung nicht rechtzeitig angelegt."
                )

            with closing(sqlite3.connect(database)) as connection:
                revision = connection.execute(
                    "SELECT version_num FROM alembic_version"
                ).fetchone()[0]
                integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            if revision != EXPECTED_SCHEMA:
                raise RuntimeError(f"Unerwartete Schemaversion: {revision}")
            if integrity != "ok":
                raise RuntimeError(f"Datenbankintegrität nicht bestätigt: {integrity}")
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

