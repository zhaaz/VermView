from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime

from vermview.database import get_head_revision, run_migrations
from vermview.paths import AppPaths
from vermview.services.backup_service import BackupService

AUTOMATIC_BACKUPS_TO_KEEP = 30


def _current_revision(paths: AppPaths) -> str:
    with closing(sqlite3.connect(paths.database)) as connection:
        row = connection.execute("SELECT version_num FROM alembic_version").fetchone()
    if row is None:
        raise RuntimeError("Die vorhandene Datenbank hat keine erkennbare Schemaversion.")
    return str(row[0])


def prepare_database_with_backups(paths: AppPaths) -> None:
    service = BackupService(paths.database, paths.documents, paths.backups)
    now = datetime.now().astimezone()

    if paths.database.exists() and _current_revision(paths) != get_head_revision():
        service.create_backup(
            paths.backups / f"vor-migration-{now:%Y%m%d-%H%M%S-%f}.vvbackup"
        )

    run_migrations(paths.database)

    daily_pattern = f"automatisch-{now:%Y%m%d}-*.vvbackup"
    if not any(paths.backups.glob(daily_pattern)):
        service.create_backup(
            paths.backups / f"automatisch-{now:%Y%m%d-%H%M%S-%f}.vvbackup"
        )
    prune_automatic_backups(paths)


def prune_automatic_backups(
    paths: AppPaths, *, keep: int = AUTOMATIC_BACKUPS_TO_KEEP
) -> None:
    if keep < 1:
        raise ValueError("Mindestens eine automatische Sicherung muss erhalten bleiben.")
    backups = sorted(paths.backups.glob("automatisch-*.vvbackup"), reverse=True)
    for expired in backups[keep:]:
        expired.unlink()
