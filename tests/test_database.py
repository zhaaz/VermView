from sqlalchemy import inspect, text

from vermview.database import create_database_engine, run_migrations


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
    assert revision == "20261108_07"
