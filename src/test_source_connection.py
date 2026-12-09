from sqlalchemy import text

from src.db import get_official_source_engine


def main():
    engine = get_official_source_engine()

    try:
        with engine.connect() as connection:
            database = connection.execute(
                text("SELECT current_database()")
            ).scalar()

            username = connection.execute(
                text("SELECT current_user")
            ).scalar()

            table_count = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM information_schema.tables
                    WHERE table_schema = 'shop'
                      AND table_type = 'BASE TABLE'
                """)
            ).scalar()

            read_only = connection.execute(
                text("SHOW transaction_read_only")
            ).scalar()

            print("Official source connection successful!")
            print("Database:", database)
            print("Connected user:", username)
            print("Source tables found:", table_count)
            print("Read-only mode:", read_only)

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
