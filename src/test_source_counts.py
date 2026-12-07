
from dotenv import load_dotenv
from sqlalchemy import text

from src.extract import SOURCE_TABLES, get_source_engine


load_dotenv()


def main():
    engine = get_source_engine()

    try:
        with engine.connect() as connection:
            print("\nSOURCE DATABASE DIAGNOSTICS")
            print("---------------------------")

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
