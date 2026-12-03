from datetime import UTC, datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from vermview.database import create_database_engine, run_migrations
from vermview.demo_data import create_demo_data


def test_capacity_migration_recovers_interrupted_batch_with_booking(tmp_path) -> None:
    data_dir = tmp_path / "interrupted-capacity-migration"
    create_demo_data(data_dir)
    database_path = data_dir / "data" / "vermview.db"
    config = _alembic_config(database_path)
    command.downgrade(config, "20261030_03")

    engine = create_database_engine(database_path)
    now = datetime.now(UTC).isoformat()
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO bookings "
                "(booking_number, apartment_id, customer_id, status, arrival_date, "
                "departure_date, total_net, tax_rate, total_gross, guest_count, "
                "billable_nights, payment_status, created_at, updated_at) VALUES "
                "('V-0001', 1, 1, 'reserved', '2027-01-01', '2027-01-03', "
                "100, 0, 100, 1, 2, 'open', :now, :now)"
            ),
            {"now": now},
        )
        connection.execute(text("CREATE TABLE _alembic_tmp_apartments (id INTEGER)"))

    run_migrations(database_path)

    upgraded_engine = create_database_engine(database_path)
    assert "_alembic_tmp_apartments" not in inspect(upgraded_engine).get_table_names()
    with upgraded_engine.connect() as connection:
        assert connection.scalar(text("SELECT version_num FROM alembic_version")) == (
            "20261202_10"
        )
        assert connection.scalar(text("SELECT max_guests FROM apartments WHERE id = 1")) == 1
        assert connection.scalar(text("SELECT COUNT(*) FROM bookings")) == 1


def _alembic_config(database_path: Path) -> Config:
    config = Config()
    config.set_main_option(
        "script_location",
        str(Path(__file__).resolve().parents[1] / "src" / "vermview" / "migrations"),
    )
    config.set_main_option("sqlalchemy.url", f"sqlite:///{database_path.as_posix()}")
    return config
