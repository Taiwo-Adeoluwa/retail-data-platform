
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv()

required = [
    "SOURCE_HOST",
    "SOURCE_PORT",
    "SOURCE_DB",
    "SOURCE_USER",
    "SOURCE_PASSWORD",
]

missing = [key for key in required if not os.getenv(key)]

if missing:
    raise ValueError(f"Missing environment variables: {missing}")

url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("SOURCE_USER"),
    password=os.getenv("SOURCE_PASSWORD"),
    host=os.getenv("SOURCE_HOST"),
    port=int(os.getenv("SOURCE_PORT")),
    database=os.getenv("SOURCE_DB"),
)

engine = create_engine(
    url,
    connect_args={"sslmode": "require"},
    pool_pre_ping=True,
)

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

        print("Supabase connection successful!")
        print("Database:", database)
        print("Connected user:", username)
        print("Source tables found:", table_count)
        print("Read-only mode:", read_only)

finally:
    engine.dispose()
