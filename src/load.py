
import uuid

import pandas as pd
from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Integer,
    MetaData,
    Numeric,
    Text,
    text,
)
from sqlalchemy.engine import Engine

from src.extract import SOURCE_TABLES


# Explicit PostgreSQL types based on the source schema.
SOURCE_COLUMN_TYPES = {
    # Categories
    "category_id": Integer(),
    "category_name": Text(),
    "description": Text(),

    # Customers
    "customer_id": BigInteger(),
    "first_name": Text(),
    "last_name": Text(),
    "email": Text(),
    "phone": Text(),
    "signup_date": Date(),
    "is_active": Boolean(),

    # Addresses
    "address_id": BigInteger(),
    "address_type": Text(),
    "address_line": Text(),
    "city": Text(),
    "state": Text(),
    "country": Text(),
    "postal_code": Text(),
    "is_default": Boolean(),

    # Products
    "product_id": BigInteger(),
    "sku": Text(),
    "product_name": Text(),
    "unit_price": Numeric(),
    "cost_price": Numeric(),

    # Orders
    "order_id": BigInteger(),
    "shipping_address_id": BigInteger(),
    "order_date": DateTime(timezone=True),
    "status": Text(),
    "total_amount": Numeric(),

    # Order items
    "order_item_id": BigInteger(),
    "quantity": Integer(),
    "discount_pct": Numeric(),

    # Payments
    "payment_id": BigInteger(),
    "payment_method": Text(),
    "payment_status": Text(),
    "amount": Numeric(),
    "transaction_ref": Text(),
    "paid_at": DateTime(timezone=True),

    # Shared timestamp columns
    "created_at": DateTime(timezone=True),
    "updated_at": DateTime(timezone=True),
}


def load_dataframe(
    engine: Engine,
    table_name: str,
    dataframe: pd.DataFrame,
    primary_key_columns: list[str],
) -> int:
    """
    Load a DataFrame into the warehouse staging schema.

    Uses explicit PostgreSQL data types and ON CONFLICT
    upsert logic to prevent duplicate records.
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

    unknown_columns = [
        column for column in dataframe.columns
        if column not in SOURCE_COLUMN_TYPES
    ]

    if unknown_columns:
        raise ValueError(
            f"No PostgreSQL data type configured for columns: "
            f"{unknown_columns}"
        )

    column_types = {
        column: SOURCE_COLUMN_TYPES[column]
        for column in dataframe.columns
    }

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

        # Create the temporary table with explicit PostgreSQL types.
        dataframe.to_sql(
            temporary_table,
            con=connection,
            schema=schema,
            if_exists="fail",
            index=False,
            dtype=column_types,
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
