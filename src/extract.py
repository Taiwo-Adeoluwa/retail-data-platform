
from typing import Iterator

import pandas as pd
from sqlalchemy import MetaData, Table, select
from sqlalchemy.engine import Engine


SOURCE_SCHEMA = "shop"

SOURCE_TABLES = [
    "categories",
    "customers",
    "addresses",
    "products",
    "orders",
    "order_items",
    "payments",
]

DEFAULT_CHUNK_SIZE = 10_000


def extract_table(
    engine: Engine,
    table_name: str,
    updated_after=None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> Iterator[pd.DataFrame]:
    """
    Extract a source table in chunks.

    If updated_after is provided and the table has an updated_at
    column, records updated at or after that timestamp are returned.
    """

    if table_name not in SOURCE_TABLES:
        raise ValueError(f"Unsupported source table: {table_name}")

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")

    metadata = MetaData()

    source_table = Table(
        table_name,
        metadata,
        schema=SOURCE_SCHEMA,
        autoload_with=engine,
    )

    query = select(source_table)

    if updated_after is not None:
        if "updated_at" not in source_table.c:
            raise ValueError(
                f"{table_name} does not have an updated_at column"
            )

        query = query.where(
            source_table.c.updated_at >= updated_after
        )

    with engine.connect() as connection:
        chunks = pd.read_sql_query(
            query,
            connection,
            chunksize=chunk_size,
        )

        for chunk in chunks:
            yield chunk