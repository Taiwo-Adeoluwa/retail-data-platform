from sqlalchemy import text

from src.db import get_official_source_engine
from src.extract import SOURCE_TABLES


def main():
    engine = get_official_source_engine()

    try:
        with engine.connect() as connection:
            print("\nOFFICIAL SOURCE DATABASE DIAGNOSTICS")
            print("------------------------------------")

            current_user = connection.execute(
                text("SELECT current_user")
            ).scalar()

            print("Connected user:", current_user)

            for table_name in SOURCE_TABLES:
                query = text(
                    f'SELECT COUNT(*) FROM shop."{table_name}"'
                )

                count = connection.execute(query).scalar()

                print(f"{table_name}: {count} records")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
