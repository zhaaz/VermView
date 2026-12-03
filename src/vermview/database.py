from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker


def sqlite_url(database_path: Path) -> str:
    return f"sqlite:///{database_path.as_posix()}"


def migration_config(database_path: Path | None = None) -> Config:
    config = Config()
    config.set_main_option(
        "script_location", str(Path(__file__).resolve().parent / "migrations")
    )
    if database_path is not None:
        config.set_main_option("sqlalchemy.url", sqlite_url(database_path))
    return config


def get_head_revision() -> str:
    revision = ScriptDirectory.from_config(migration_config()).get_current_head()
    if revision is None:
        raise RuntimeError("Keine aktuelle Datenbankmigration gefunden.")
    return revision


def create_database_engine(database_path: Path) -> Engine:
    engine = create_engine(sqlite_url(database_path), future=True)

    @event.listens_for(engine, "connect")
    def configure_sqlite(dbapi_connection, _connection_record) -> None:  # noqa: ANN001
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

    return engine


def run_migrations(database_path: Path) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    command.upgrade(migration_config(database_path), "head")


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False, class_=Session)

