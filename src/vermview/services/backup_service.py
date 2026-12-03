from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from vermview import __version__

BACKUP_FORMAT_VERSION = 1
DATABASE_ARCHIVE_PATH = "data/vermview.db"
MANIFEST_ARCHIVE_PATH = "manifest.json"


class BackupError(RuntimeError):
    """Raised when a backup cannot be created or validated."""


@dataclass(frozen=True, slots=True)
class BackupInfo:
    path: Path
    created_at: datetime
    app_version: str
    schema_version: str
    file_count: int


@dataclass(frozen=True, slots=True)
class RestoreInfo:
    backup: BackupInfo
    safety_backup: BackupInfo


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _schema_version(database_path: Path) -> str:
    try:
        with closing(sqlite3.connect(database_path)) as connection:
            row = connection.execute("SELECT version_num FROM alembic_version").fetchone()
    except sqlite3.Error as exc:
        raise BackupError("Die Datenbank-Schemaversion konnte nicht gelesen werden.") from exc
    if row is None:
        raise BackupError("Die Datenbank enthält keine erkennbare Schemaversion.")
    return str(row[0])


def _check_database(database_path: Path) -> None:
    try:
        with closing(sqlite3.connect(database_path)) as connection:
            result = connection.execute("PRAGMA integrity_check").fetchone()
    except sqlite3.Error as exc:
        raise BackupError("Die Datenbank ist nicht lesbar oder beschädigt.") from exc
    if result is None or result[0] != "ok":
        detail = result[0] if result else "kein Prüfergebnis"
        raise BackupError(f"Die Datenbankintegrität konnte nicht bestätigt werden: {detail}")


class BackupService:
    def __init__(self, database_path: Path, documents_path: Path, backups_path: Path) -> None:
        self.database_path = database_path
        self.documents_path = documents_path
        self.backups_path = backups_path

    def _record_audit(
        self, *, action: str, summary: str, changes: dict[str, object]
    ) -> None:
        try:
            with closing(sqlite3.connect(self.database_path, timeout=1)) as connection:
                connection.execute(
                    "INSERT INTO audit_events "
                    "(occurred_at, category, action, entity_type, entity_id, summary, "
                    "changes_json, app_version) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        datetime.now(UTC).isoformat(),
                        "backup",
                        action,
                        "backup",
                        None,
                        summary,
                        json.dumps(changes, ensure_ascii=False),
                        __version__,
                    ),
                )
                connection.commit()
        except sqlite3.Error as exc:
            raise BackupError("Das Backup-Audit konnte nicht gespeichert werden.") from exc

    def create_backup(self, destination: Path | None = None) -> BackupInfo:
        if not self.database_path.is_file():
            raise BackupError("Die VermView-Datenbank wurde nicht gefunden.")

        created_at = datetime.now(UTC)
        self.backups_path.mkdir(parents=True, exist_ok=True)
        destination = destination or (
            self.backups_path / f"vermview-{created_at:%Y%m%d-%H%M%S}.vvbackup"
        )
        destination = destination.resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory(prefix="vermview-backup-") as temp_dir:
            snapshot = Path(temp_dir) / "vermview.db"
            try:
                with closing(sqlite3.connect(self.database_path, timeout=1)) as source, closing(
                    sqlite3.connect(snapshot)
                ) as target:
                    source.execute("PRAGMA schema_version").fetchone()
                    source.backup(target)
            except sqlite3.Error as exc:
                raise BackupError(
                    "Die Datenbank konnte nicht konsistent gesichert werden."
                ) from exc
            _check_database(snapshot)

            sources: list[tuple[str, Path]] = [(DATABASE_ARCHIVE_PATH, snapshot)]
            if self.documents_path.is_dir():
                for document in sorted(self.documents_path.rglob("*")):
                    if document.is_file() and not document.is_symlink():
                        relative = document.relative_to(self.documents_path).as_posix()
                        sources.append((f"documents/{relative}", document))

            files = [
                {"path": archive_path, "size": path.stat().st_size, "sha256": _sha256(path)}
                for archive_path, path in sources
            ]
            manifest = {
                "format_version": BACKUP_FORMAT_VERSION,
                "app_version": __version__,
                "schema_version": _schema_version(snapshot),
                "created_at": created_at.isoformat(),
                "files": files,
            }
            temporary_archive = destination.with_suffix(destination.suffix + ".tmp")
            try:
                with zipfile.ZipFile(
                    temporary_archive, "w", compression=zipfile.ZIP_DEFLATED
                ) as archive:
                    for archive_path, path in sources:
                        archive.write(path, archive_path)
                    archive.writestr(
                        MANIFEST_ARCHIVE_PATH,
                        json.dumps(manifest, ensure_ascii=False, indent=2),
                    )
                temporary_archive.replace(destination)
            finally:
                temporary_archive.unlink(missing_ok=True)

        info = self.verify_backup(destination)
        self._record_audit(
            action="created",
            summary="Datensicherung erstellt",
            changes={
                "filename": destination.name,
                "file_count": info.file_count,
                "schema_version": info.schema_version,
            },
        )
        return info

    def verify_backup(self, backup_path: Path) -> BackupInfo:
        backup_path = backup_path.resolve()
        try:
            with zipfile.ZipFile(backup_path) as archive:
                manifest = json.loads(archive.read(MANIFEST_ARCHIVE_PATH))
                if manifest.get("format_version") != BACKUP_FORMAT_VERSION:
                    raise BackupError("Das Sicherungsformat wird nicht unterstützt.")
                files = manifest.get("files")
                if not isinstance(files, list) or not files:
                    raise BackupError("Das Backup-Manifest enthält keine Dateien.")

                names = set(archive.namelist())
                for entry in files:
                    archive_path = entry.get("path", "")
                    safe_path = PurePosixPath(archive_path)
                    if (
                        not archive_path
                        or safe_path.is_absolute()
                        or ".." in safe_path.parts
                        or archive_path not in names
                    ):
                        raise BackupError("Das Backup enthält einen ungültigen Dateipfad.")
                    content = archive.read(archive_path)
                    if len(content) != entry.get("size"):
                        raise BackupError(f"Dateigröße stimmt nicht: {archive_path}")
                    if hashlib.sha256(content).hexdigest() != entry.get("sha256"):
                        raise BackupError(f"Prüfsumme stimmt nicht: {archive_path}")

                if DATABASE_ARCHIVE_PATH not in {entry["path"] for entry in files}:
                    raise BackupError("Das Backup enthält keine Datenbank.")
                created_at = datetime.fromisoformat(manifest["created_at"])
                return BackupInfo(
                    path=backup_path,
                    created_at=created_at,
                    app_version=str(manifest["app_version"]),
                    schema_version=str(manifest["schema_version"]),
                    file_count=len(files),
                )
        except (OSError, KeyError, ValueError, zipfile.BadZipFile) as exc:
            raise BackupError(f"Das Backup ist ungültig oder unvollständig: {exc}") from exc

    def restore_backup(self, backup_path: Path) -> RestoreInfo:
        backup = self.verify_backup(backup_path)
        safety_destination = self.backups_path / (
            f"vor-wiederherstellung-{datetime.now(UTC):%Y%m%d-%H%M%S-%f}.vvbackup"
        )
        safety_backup = self.create_backup(safety_destination)
        app_root = self.database_path.parent.parent
        app_root.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory(
            prefix="vermview-restore-check-", dir=app_root
        ) as temp_dir:
            staging_root = Path(temp_dir)
            with zipfile.ZipFile(backup.path) as archive:
                manifest = json.loads(archive.read(MANIFEST_ARCHIVE_PATH))
                for entry in manifest["files"]:
                    relative = PurePosixPath(entry["path"])
                    target = staging_root.joinpath(*relative.parts)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(entry["path"]) as source, target.open("wb") as output:
                        shutil.copyfileobj(source, output)

            staged_database = staging_root / "data" / "vermview.db"
            _check_database(staged_database)
            if _schema_version(staged_database) != backup.schema_version:
                raise BackupError("Die Schemaversion der Sicherung ist widersprüchlich.")

            token = datetime.now(UTC).strftime("%Y%m%d%H%M%S%f")
            previous_database = self.database_path.with_name(
                f".{self.database_path.name}.restore-{token}"
            )
            previous_documents = self.documents_path.with_name(
                f".{self.documents_path.name}.restore-{token}"
            )
            staged_documents = staging_root / "documents"
            database_moved = False
            documents_moved = False
            try:
                self.database_path.parent.mkdir(parents=True, exist_ok=True)
                if self.database_path.exists():
                    self.database_path.replace(previous_database)
                    database_moved = True
                if self.documents_path.exists():
                    self.documents_path.replace(previous_documents)
                    documents_moved = True

                staged_database.replace(self.database_path)
                if staged_documents.exists():
                    staged_documents.replace(self.documents_path)
                else:
                    self.documents_path.mkdir(parents=True, exist_ok=True)
                _check_database(self.database_path)
            except Exception as exc:
                self.database_path.unlink(missing_ok=True)
                if self.documents_path.exists():
                    shutil.rmtree(self.documents_path)
                if database_moved and previous_database.exists():
                    previous_database.replace(self.database_path)
                if documents_moved and previous_documents.exists():
                    previous_documents.replace(self.documents_path)
                if isinstance(exc, BackupError):
                    raise
                raise BackupError(f"Die Wiederherstellung ist fehlgeschlagen: {exc}") from exc
            else:
                previous_database.unlink(missing_ok=True)
                if previous_documents.exists():
                    shutil.rmtree(previous_documents)

        self._record_audit(
            action="restored",
            summary="Datensicherung wiederhergestellt",
            changes={
                "filename": backup.path.name,
                "safety_backup": safety_backup.path.name,
                "schema_version": backup.schema_version,
            },
        )
        return RestoreInfo(backup=backup, safety_backup=safety_backup)
