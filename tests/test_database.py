from sqlalchemy import inspect

from vermview.database import create_database_engine, run_migrations


def test_initial_migration_creates_expected_tables(tmp_path) -> None:
    database_path = tmp_path / "vermview-test.db"

    run_migrations(database_path)
    engine = create_database_engine(database_path)

    assert set(inspect(engine).get_table_names()) >= {
        "alembic_version",
        "apartments",
        "audit_events",
        "customers",
        "owners",
    }

