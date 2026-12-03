from __future__ import annotations

import json
import platform
import shutil
import sqlite3
import sys
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from vermview import __version__
from vermview.paths import AppPaths


@dataclass(frozen=True, slots=True)
class DiagnosticResult:
    path: Path
    database_status: str


def _package_version(package: str) -> str:
    try:
        return version(package)
    except PackageNotFoundError:
        return "nicht installiert"


def _database_details(database_path: Path) -> dict[str, object]:
    if not database_path.exists():
        return {"exists": False, "status": "fehlt", "size_bytes": 0}
    details: dict[str, object] = {
        "exists": True,
        "status": "nicht geprüft",
        "size_bytes": database_path.stat().st_size,
    }
    try:
        uri = f"file:{database_path.as_posix()}?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=1)) as connection:
            integrity = connection.execute("PRAGMA integrity_check").fetchone()
            revision = connection.execute(
                "SELECT version_num FROM alembic_version"
            ).fetchone()
        details["status"] = "ok" if integrity and integrity[0] == "ok" else "fehlerhaft"
        details["schema_version"] = revision[0] if revision else "unbekannt"
    except sqlite3.Error as exc:
        details["status"] = "nicht lesbar"
        details["error_type"] = type(exc).__name__
    return details


def _directory_summary(directory: Path) -> dict[str, object]:
    if not directory.exists():
        return {"exists": False, "file_count": 0, "size_bytes": 0}
    files = [item for item in directory.rglob("*") if item.is_file()]
    return {
        "exists": True,
        "file_count": len(files),
        "size_bytes": sum(item.stat().st_size for item in files),
    }


def create_diagnostic_report(paths: AppPaths, destination: Path | None = None) -> DiagnosticResult:
    created_at = datetime.now(UTC)
    paths.exports.mkdir(parents=True, exist_ok=True)
    destination = destination or (
        paths.exports / f"vermview-diagnose-{created_at:%Y%m%d-%H%M%S}.json"
    )
    database = _database_details(paths.database)
    disk = shutil.disk_usage(paths.root)
    report = {
        "report_version": 1,
        "created_at": created_at.isoformat(),
        "privacy": (
            "Keine Kunden-, Eigentümer-, Buchungs-, Rechnungsinhalte oder vollständigen "
            "Dateipfade enthalten."
        ),
        "application": {
            "version": __version__,
            "python": platform.python_version(),
            "frozen": bool(getattr(sys, "frozen", False)),
        },
        "system": {
            "os": platform.system(),
            "os_release": platform.release(),
            "architecture": platform.machine(),
        },
        "dependencies": {
            "alembic": _package_version("alembic"),
            "pyside6": _package_version("PySide6"),
            "reportlab": _package_version("reportlab"),
            "sqlalchemy": _package_version("SQLAlchemy"),
        },
        "storage": {
            "free_bytes": disk.free,
            "database": database,
            "documents": _directory_summary(paths.documents),
            "backups": _directory_summary(paths.backups),
            "logs": _directory_summary(paths.logs),
        },
    }
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    try:
        temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return DiagnosticResult(path=destination, database_status=str(database["status"]))
