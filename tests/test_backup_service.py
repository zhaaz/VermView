from __future__ import annotations

import json
import sqlite3
import zipfile
from contextlib import closing

import pytest
from sqlalchemy import text

from vermview.database import create_database_engine, run_migrations
from vermview.services.backup_service import BackupError, BackupService


def test_backup_contains_consistent_database_documents_and_manifest(tmp_path) -> None:
    database_path = tmp_path / "data" / "vermview.db"
    documents_path = tmp_path / "documents"
    backups_path = tmp_path / "backups"
    run_migrations(database_path)
    documents_path.mkdir()
    invoice = documents_path / "invoices" / "R-TEST.pdf"
    invoice.parent.mkdir()
    invoice.write_bytes(b"test invoice")

    info = BackupService(database_path, documents_path, backups_path).create_backup()

    assert info.path.is_file()
    assert info.schema_version == "20261202_10"
    assert info.file_count == 2
    with zipfile.ZipFile(info.path) as archive:
        assert set(archive.namelist()) == {
            "data/vermview.db",
            "documents/invoices/R-TEST.pdf",
            "manifest.json",
        }
        manifest = json.loads(archive.read("manifest.json"))
        assert manifest["format_version"] == 1
        assert manifest["schema_version"] == "20261202_10"

        extracted_database = tmp_path / "extracted.db"
        extracted_database.write_bytes(archive.read("data/vermview.db"))
    engine = create_database_engine(extracted_database)
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA integrity_check")).scalar_one() == "ok"
    with closing(sqlite3.connect(database_path)) as connection:
        audit = connection.execute(
            "SELECT action, changes_json FROM audit_events WHERE category = 'backup'"
        ).fetchone()
    assert audit[0] == "created"
    assert info.path.name in audit[1]
    assert str(tmp_path) not in audit[1]


def test_verify_backup_rejects_modified_content(tmp_path) -> None:
    database_path = tmp_path / "data" / "vermview.db"
    run_migrations(database_path)
    service = BackupService(database_path, tmp_path / "documents", tmp_path / "backups")
    info = service.create_backup()

    tampered_path = tmp_path / "tampered.vvbackup"
    with zipfile.ZipFile(info.path) as source, zipfile.ZipFile(tampered_path, "w") as target:
        for name in source.namelist():
            content = b"manipulated" if name == "data/vermview.db" else source.read(name)
            target.writestr(name, content)

    with pytest.raises(BackupError, match="Prüfsumme|Dateigröße"):
        service.verify_backup(tampered_path)


def test_restore_validates_and_replaces_database_and_documents(tmp_path) -> None:
    database_path = tmp_path / "data" / "vermview.db"
    documents_path = tmp_path / "documents"
    backups_path = tmp_path / "backups"
    run_migrations(database_path)
    documents_path.mkdir()
    original_document = documents_path / "offers" / "A-TEST.pdf"
    original_document.parent.mkdir()
    original_document.write_bytes(b"original offer")
    with closing(sqlite3.connect(database_path)) as connection:
        connection.execute("CREATE TABLE restore_marker (value TEXT NOT NULL)")
        connection.execute("INSERT INTO restore_marker VALUES ('original')")
        connection.commit()

    service = BackupService(database_path, documents_path, backups_path)
    backup = service.create_backup()
    with closing(sqlite3.connect(database_path)) as connection:
        connection.execute("UPDATE restore_marker SET value = 'changed'")
        connection.commit()
    original_document.write_bytes(b"changed offer")
    extra_document = documents_path / "invoices" / "extra.pdf"
    extra_document.parent.mkdir()
    extra_document.write_bytes(b"not in backup")

    result = service.restore_backup(backup.path)

    with closing(sqlite3.connect(database_path)) as connection:
        value = connection.execute("SELECT value FROM restore_marker").fetchone()[0]
        restored_audit = connection.execute(
            "SELECT action, changes_json FROM audit_events "
            "WHERE category = 'backup' ORDER BY id DESC LIMIT 1"
        ).fetchone()
    assert value == "original"
    assert original_document.read_bytes() == b"original offer"
    assert not extra_document.exists()
    assert result.safety_backup.path.is_file()
    assert result.safety_backup.path != backup.path
    assert service.verify_backup(result.safety_backup.path).file_count == 3
    assert restored_audit[0] == "restored"
    assert backup.path.name in restored_audit[1]


def test_restore_rejects_tampered_backup_without_changing_live_data(tmp_path) -> None:
    database_path = tmp_path / "data" / "vermview.db"
    documents_path = tmp_path / "documents"
    run_migrations(database_path)
    documents_path.mkdir()
    document = documents_path / "current.txt"
    document.write_text("current", encoding="utf-8")
    service = BackupService(database_path, documents_path, tmp_path / "backups")
    backup = service.create_backup()
    tampered_path = tmp_path / "tampered.vvbackup"
    with zipfile.ZipFile(backup.path) as source, zipfile.ZipFile(tampered_path, "w") as target:
        for name in source.namelist():
            content = b"broken" if name == "data/vermview.db" else source.read(name)
            target.writestr(name, content)

    with pytest.raises(BackupError, match="Prüfsumme|Dateigröße"):
        service.restore_backup(tampered_path)

    assert document.read_text(encoding="utf-8") == "current"
    assert database_path.is_file()


def test_backup_reports_corrupted_database_as_controlled_error(tmp_path) -> None:
    database_path = tmp_path / "data" / "vermview.db"
    database_path.parent.mkdir()
    database_path.write_bytes(b"not a sqlite database")
    service = BackupService(database_path, tmp_path / "documents", tmp_path / "backups")

    with pytest.raises(BackupError, match="nicht lesbar|beschädigt|konsistent"):
        service.create_backup()

    assert not list((tmp_path / "backups").glob("*.vvbackup"))


def test_backup_reports_exclusively_locked_database_without_hanging(tmp_path) -> None:
    database_path = tmp_path / "data" / "vermview.db"
    run_migrations(database_path)
    service = BackupService(database_path, tmp_path / "documents", tmp_path / "backups")

    with closing(sqlite3.connect(database_path)) as blocker:
        blocker.execute("BEGIN EXCLUSIVE")
        with pytest.raises(BackupError, match="konsistent"):
            service.create_backup()

    assert not list((tmp_path / "backups").glob("*.vvbackup"))
