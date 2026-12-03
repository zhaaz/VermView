from __future__ import annotations

from vermview.database import run_migrations
from vermview.paths import AppPaths
from vermview.services import startup_backup


def _paths(root) -> AppPaths:
    return AppPaths(
        root=root,
        data=root / "data",
        documents=root / "documents",
        backups=root / "backups",
        logs=root / "logs",
        exports=root / "exports",
    )


def test_startup_creates_only_one_automatic_backup_per_day(tmp_path) -> None:
    paths = _paths(tmp_path)
    paths.create()

    startup_backup.prepare_database_with_backups(paths)
    startup_backup.prepare_database_with_backups(paths)

    assert len(list(paths.backups.glob("automatisch-*.vvbackup"))) == 1


def test_startup_creates_backup_before_pending_migration(tmp_path, monkeypatch) -> None:
    paths = _paths(tmp_path)
    paths.create()
    run_migrations(paths.database)
    monkeypatch.setattr(startup_backup, "get_head_revision", lambda: "future-revision")
    monkeypatch.setattr(startup_backup, "run_migrations", lambda _database: None)

    startup_backup.prepare_database_with_backups(paths)

    assert len(list(paths.backups.glob("vor-migration-*.vvbackup"))) == 1
    assert len(list(paths.backups.glob("automatisch-*.vvbackup"))) == 1


def test_retention_only_removes_old_automatic_backups(tmp_path) -> None:
    paths = _paths(tmp_path)
    paths.create()
    for day in range(35):
        (paths.backups / f"automatisch-202611{day:02d}-120000-000000.vvbackup").touch()
    manual = paths.backups / "vermview-manuell.vvbackup"
    migration = paths.backups / "vor-migration-20261101-120000-000000.vvbackup"
    manual.touch()
    migration.touch()

    startup_backup.prune_automatic_backups(paths, keep=30)

    automatic = sorted(paths.backups.glob("automatisch-*.vvbackup"))
    assert len(automatic) == 30
    assert automatic[0].name == "automatisch-20261105-120000-000000.vvbackup"
    assert manual.exists()
    assert migration.exists()
