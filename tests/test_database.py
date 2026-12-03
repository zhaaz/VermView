from sqlalchemy import inspect, text

from vermview.database import create_database_engine, get_head_revision, run_migrations


def test_initial_migration_creates_expected_tables(tmp_path) -> None:
    database_path = tmp_path / "vermview-test.db"

    run_migrations(database_path)
    # A second start must recognize the applied migration instead of trying
    # to create the tables again.
    run_migrations(database_path)
    engine = create_database_engine(database_path)

    assert set(inspect(engine).get_table_names()) >= {
        "alembic_version",
        "apartment_blocks",
        "apartments",
        "audit_events",
        "bookings",
        "business_profiles",
        "customers",
        "invoices",
        "number_sequences",
            "offers",
            "calendar_categories",
        "owners",
        "properties",
    }
    apartment_columns = {
        column["name"]: column for column in inspect(engine).get_columns("apartments")
    }
    assert apartment_columns["owner_id"]["nullable"] is False
    assert apartment_columns["property_id"]["nullable"] is False
    assert apartment_columns["max_guests"]["nullable"] is False
    with engine.connect() as connection:
        revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert revision == "20261202_10"
    assert get_head_revision() == revision


def test_uncommitted_write_is_rolled_back_and_database_reopens_cleanly(tmp_path) -> None:
    database_path = tmp_path / "interrupted-write.db"
    run_migrations(database_path)
    engine = create_database_engine(database_path)
    connection = engine.connect()
    transaction = connection.begin()
    connection.execute(
        text(
            "INSERT INTO number_sequences (name, next_value) "
            "VALUES ('interrupted-test', 99)"
        )
    )

    transaction.rollback()
    connection.close()
    engine.dispose()

    reopened = create_database_engine(database_path)
    with reopened.connect() as verify:
        assert verify.scalar(
            text("SELECT COUNT(*) FROM number_sequences WHERE name = 'interrupted-test'")
        ) == 0
        assert verify.scalar(text("PRAGMA integrity_check")) == "ok"
