"""Portable backups of the database and invoice PDFs."""

import ntpath
import sqlite3
from contextlib import closing
from datetime import datetime
from uuid import uuid4
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


DATABASE = "data/vermview.db"
INVOICES = "documents/invoices/"


def _invoice_files(connection: sqlite3.Connection) -> dict[int, str]:
    if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("Die Datenbankprüfung ist fehlgeschlagen.")
    files = {}
    seen = set()
    for invoice_id, pdf_path in connection.execute("SELECT id, pdf_path FROM invoices"):
        name = ntpath.basename(pdf_path)
        if not name.lower().endswith(".pdf") or name.casefold() in seen or ":" in name:
            raise ValueError("Ungültiger oder mehrfach verwendeter Rechnungsdateiname.")
        files[invoice_id] = name
        seen.add(name.casefold())
    return files


def create_backup(database: Path, destination: Path) -> None:
    invoice_dir = database.parent.parent / "documents" / "invoices"
    with TemporaryDirectory(dir=destination.parent) as temp:
        snapshot = Path(temp) / "snapshot.db"
        with (
            closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as source,
            closing(sqlite3.connect(snapshot)) as target,
        ):
            source.backup(target)
            files = _invoice_files(target)
        archive = Path(temp) / "backup.zip"
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as output:
            output.write(snapshot, DATABASE)
            for name in files.values():
                output.write(invoice_dir / name, INVOICES + name)
        archive.replace(destination)


def restore_backup(archive: Path, destination: Path) -> None:
    """Verify and restore to a fresh data folder without touching active data."""
    if destination.exists():
        raise FileExistsError("Bitte einen neuen Zielordner wählen.")
    with TemporaryDirectory(dir=destination.parent) as temp, ZipFile(archive) as source:
        staging = Path(temp) / "restore"
        database = staging / DATABASE
        database.parent.mkdir(parents=True)
        invoice_dir = staging / INVOICES
        invoice_dir.mkdir(parents=True)
        with source.open(DATABASE) as entry, database.open("xb") as output:
            copyfileobj(entry, output)
        with closing(sqlite3.connect(database)) as connection, connection:
            files = _invoice_files(connection)
            expected = {DATABASE, *(INVOICES + name for name in files.values())}
            entries = source.namelist()
            if len(entries) != len(expected) or set(entries) != expected:
                raise ValueError("Die Sicherung enthält fehlende oder unerwartete Dateien.")
            for invoice_id, name in files.items():
                with source.open(INVOICES + name) as entry, (invoice_dir / name).open("xb") as output:
                    copyfileobj(entry, output)
                connection.execute(
                    "UPDATE invoices SET pdf_path = ? WHERE id = ?",
                    (str(destination.resolve() / INVOICES / name), invoice_id),
                )
        staging.rename(destination)


def automatic_backup(database: Path, folder: Path, *, keep: int = 14) -> Path:
    """Save a new backup on startup, retaining the most recent automatic versions."""
    folder.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    destination = folder / f"auto-{timestamp}-{uuid4().hex}.zip"
    create_backup(database, destination)
    for old in sorted(folder.glob("auto-*.zip"), reverse=True)[keep:]:
        old.unlink()
    return destination
