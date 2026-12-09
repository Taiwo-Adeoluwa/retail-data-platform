
from sqlalchemy import URL, create_engine, text
from sqlalchemy.engine import Engine

from src.config import (
    WAREHOUSE_HOST,
    WAREHOUSE_PORT,
    WAREHOUSE_DB,
    WAREHOUSE_USER,
    WAREHOUSE_PASSWORD,
    OFFICIAL_SOURCE_HOST,
    OFFICIAL_SOURCE_PORT,
    OFFICIAL_SOURCE_DB,
    OFFICIAL_SOURCE_USER,
    OFFICIAL_SOURCE_PASSWORD,
)


def get_warehouse_engine() -> Engine:
    """Create a connection engine for the warehouse database."""

    connection_url = URL.create(
        drivername="postgresql+psycopg2",
        username=WAREHOUSE_USER,
        password=WAREHOUSE_PASSWORD,
        host=WAREHOUSE_HOST,
        port=WAREHOUSE_PORT,
        database=WAREHOUSE_DB,
    )

    return create_engine(
        connection_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=2,
    )


def test_warehouse_connection() -> None:
    """Test the warehouse database connection."""

    engine = get_warehouse_engine()

    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT current_database(), current_user, version()")
            )

            database, user, version = result.fetchone()

            print("Warehouse connection successful!")
            print(f"Database: {database}")
            print(f"User: {user}")
            print(f"PostgreSQL: {version.split(',')[0]}")

    finally:
        engine.dispose()

def get_official_source_engine() -> Engine:
    """Create a connection engine for the official capstone source database."""

    connection_url = URL.create(
        drivername="postgresql+psycopg2",
        username=OFFICIAL_SOURCE_USER,
        password=OFFICIAL_SOURCE_PASSWORD,
        host=OFFICIAL_SOURCE_HOST,
        port=OFFICIAL_SOURCE_PORT,
        database=OFFICIAL_SOURCE_DB,
    )

    return create_engine(
        connection_url,
        connect_args={"sslmode": "require"},
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=1,
    )
