from __future__ import annotations

import json

from vermview.database import run_migrations
from vermview.paths import AppPaths
from vermview.services.diagnostics_service import create_diagnostic_report


def _paths(root) -> AppPaths:
    return AppPaths(
        root=root,
        data=root / "data",
        documents=root / "documents",
        backups=root / "backups",
        logs=root / "logs",
        exports=root / "exports",
    )


def test_diagnostic_report_contains_technical_data_without_paths_or_contents(tmp_path) -> None:
    paths = _paths(tmp_path / "private-user-name")
    paths.create()
    run_migrations(paths.database)
    (paths.documents / "invoice-with-customer-name.pdf").write_bytes(b"secret document")
    (paths.logs / "vermview.log").write_text("private log contents", encoding="utf-8")

    result = create_diagnostic_report(paths)
    raw_report = result.path.read_text(encoding="utf-8")
    report = json.loads(raw_report)

    assert result.database_status == "ok"
    assert report["storage"]["database"]["schema_version"] == "20261202_10"
    assert report["storage"]["documents"]["file_count"] == 1
    assert "private-user-name" not in raw_report
    assert "invoice-with-customer-name" not in raw_report
    assert "secret document" not in raw_report
    assert "private log contents" not in raw_report


def test_diagnostic_report_handles_corrupted_database(tmp_path) -> None:
    paths = _paths(tmp_path)
    paths.create()
    paths.database.write_bytes(b"not a sqlite database")

    result = create_diagnostic_report(paths)

    assert result.database_status == "nicht lesbar"
