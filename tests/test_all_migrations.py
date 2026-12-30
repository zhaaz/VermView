from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from vermview.database import create_database_engine, run_migrations, sqlite_url

HISTORICAL_REVISIONS = (
    "20261028_01",
    "20261029_02",
    "20261030_03",
    "20261030_04",
    "20261031_05",
    "20261031_06",
    "20261108_07",
    "20261113_08",
    "20261114_09",
    "20261202_10",
)


def _config(database_path: Path) -> Config:
    config = Config()
    config.set_main_option(
        "script_location",
        str(Path(__file__).resolve().parents[1] / "src" / "vermview" / "migrations"),
    )
    config.set_main_option("sqlalchemy.url", sqlite_url(database_path))
    return config


@pytest.mark.parametrize("revision", HISTORICAL_REVISIONS)
def test_every_historical_schema_upgrades_to_current_head(tmp_path, revision: str) -> None:
    database_path = tmp_path / f"schema-{revision}.db"
    command.upgrade(_config(database_path), revision)

    run_migrations(database_path)

    engine = create_database_engine(database_path)
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT version_num FROM alembic_version")) == (
            "20261230_11"
        )
        assert connection.scalar(text("PRAGMA integrity_check")) == "ok"
