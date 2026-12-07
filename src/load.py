
import uuid

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.extract import SOURCE_TABLES


def load_dataframe(
    engine: Engine,
    table_name: str,
    dataframe: pd.DataFrame,
    primary_key_columns: list[str],
) -> int:
    """
    Load a DataFrame into the staging schema.

    Uses PostgreSQL upsert logic to prevent duplicate records
    when the same source data is loaded more than once.
    """

    if table_name not in SOURCE_TABLES:
        raise ValueError(f"Unsupported source table: {table_name}")

    if dataframe.empty:
        return 0

    if not primary_key_columns:
        raise ValueError("At least one primary key column is required")

    missing_keys = [
        column for column in primary_key_columns
        if column not in dataframe.columns
    ]

    if missing_keys:
        raise ValueError(
            f"Primary key columns missing from data: {missing_keys}"
        )

    if dataframe[primary_key_columns].isnull().any().any():
        raise ValueError("Primary key columns cannot contain NULL values")

    temporary_table = f"tmp_{table_name}_{uuid.uuid4().hex[:8]}"
    schema = "staging"

    preparer = engine.dialect.identifier_preparer

    quoted_schema = preparer.quote(schema)
    quoted_target = preparer.quote(table_name)
    quoted_temp = preparer.quote(temporary_table)

    target_reference = f"{quoted_schema}.{quoted_target}"
    temp_reference = f"{quoted_schema}.{quoted_temp}"

    columns = list(dataframe.columns)

    quoted_columns = [
        preparer.quote(column) for column in columns
    ]

    column_list = ", ".join(quoted_columns)

    quoted_keys = [
        preparer.quote(column) for column in primary_key_columns
    ]

    conflict_columns = ", ".join(quoted_keys)

    update_columns = [
        column for column in columns
        if column not in primary_key_columns
    ]

    if update_columns:
        updates = ", ".join(
            f"{preparer.quote(column)} = "
            f"EXCLUDED.{preparer.quote(column)}"
            for column in update_columns
        )

        conflict_action = f"DO UPDATE SET {updates}"
    else:
        conflict_action = "DO NOTHING"

    with engine.begin() as connection:

        # Load extracted records into a temporary staging table.
        dataframe.to_sql(
            temporary_table,
            con=connection,
            schema=schema,
            if_exists="fail",
            index=False,
        )

        # Create the permanent staging table on its first load.
        connection.execute(
            text(
                f"CREATE TABLE IF NOT EXISTS {target_reference} "
                f"(LIKE {temp_reference} INCLUDING DEFAULTS)"
            )
        )

        # Add the primary key constraint if it does not exist.
        constraint_name = f"pk_{table_name}"
        quoted_constraint = preparer.quote(constraint_name)

        constraint_exists = connection.execute(
            text("""
                SELECT EXISTS (
                    SELECT 1
                    FROM pg_constraint
                    WHERE conname = :constraint_name
                      AND conrelid = to_regclass(:table_reference)
                )
            """),
            {
                "constraint_name": constraint_name,
                "table_reference": f"{schema}.{table_name}",
            },
        ).scalar()

        if not constraint_exists:
            connection.execute(
                text(
                    f"ALTER TABLE {target_reference} "
                    f"ADD CONSTRAINT {quoted_constraint} "
                    f"PRIMARY KEY ({conflict_columns})"
                )
            )

        # Insert new records and update existing records.
        connection.execute(
            text(
                f"INSERT INTO {target_reference} ({column_list}) "
                f"SELECT {column_list} FROM {temp_reference} "
                f"ON CONFLICT ({conflict_columns}) {conflict_action}"
            )
        )

        # Remove the temporary table.
        connection.execute(
            text(f"DROP TABLE {temp_reference}")
        )

    return len(dataframe)
