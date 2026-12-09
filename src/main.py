
import time

import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError

from src.db import get_official_source_engine, get_warehouse_engine
from src.extract import SOURCE_TABLES, extract_table
from src.logger import get_logger
from src.load import load_dataframe


logger = get_logger("retail_pipeline")

PRIMARY_KEYS = {
    "categories": ["category_id"],
    "customers": ["customer_id"],
    "addresses": ["address_id"],
    "products": ["product_id"],
    "orders": ["order_id"],
    "order_items": ["order_item_id"],
    "payments": ["payment_id"],
}

FULL_LOAD_TABLES = {"categories", "products"}
MAX_RETRIES = 3


def is_retryable_error(error):
    """Identify database connection errors that may succeed on retry."""

    return (
        isinstance(error, (OperationalError, DBAPIError))
        and (
            not isinstance(error, DBAPIError)
            or error.connection_invalidated
            or isinstance(error, OperationalError)
        )
    )


def get_watermark(engine, table_name):
    """Retrieve the last successful watermark for a source table."""

    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT last_watermark
                FROM staging.etl_watermarks
                WHERE source_table = :table_name
            """),
            {"table_name": table_name},
        )

        return result.scalar_one_or_none()


def start_run(engine, table_name):
    """Create a running record for a table execution."""

    with engine.begin() as connection:
        result = connection.execute(
            text("""
                INSERT INTO staging.etl_run_log (
                    source_table,
                    run_status
                )
                VALUES (:table_name, 'running')
                RETURNING run_id
            """),
            {"table_name": table_name},
        )

        return result.scalar_one()


def finish_run(
    engine,
    run_id,
    status,
    extracted_count,
    loaded_count,
    error_message=None,
    table_name=None,
    watermark=None,
):
    """Finish a run and save its watermark atomically on success."""

    with engine.begin() as connection:

        if status == "success" and table_name is not None:
            if watermark is not None and pd.notna(watermark):
                connection.execute(
                    text("""
                        INSERT INTO staging.etl_watermarks (
                            source_table,
                            watermark_column,
                            last_watermark,
                            updated_at
                        )
                        VALUES (
                            :table_name,
                            'updated_at',
                            :watermark,
                            CURRENT_TIMESTAMP
                        )
                        ON CONFLICT (source_table)
                        DO UPDATE SET
                            watermark_column = EXCLUDED.watermark_column,
                            last_watermark = EXCLUDED.last_watermark,
                            updated_at = CURRENT_TIMESTAMP
                    """),
                    {
                        "table_name": table_name,
                        "watermark": watermark,
                    },
                )

        connection.execute(
            text("""
                UPDATE staging.etl_run_log
                SET
                    run_status = :status,
                    records_extracted = :extracted_count,
                    records_loaded = :loaded_count,
                    completed_at = CURRENT_TIMESTAMP,
                    error_message = :error_message
                WHERE run_id = :run_id
            """),
            {
                "run_id": run_id,
                "status": status,
                "extracted_count": extracted_count,
                "loaded_count": loaded_count,
                "error_message": error_message,
            },
        )


def process_table(source_engine, warehouse_engine, table_name):
    """Extract and load a table, returning its safe latest watermark."""

    extracted_count = 0
    loaded_count = 0
    latest_watermark = None

    # Get the authoritative current time from the source database.
    with source_engine.connect() as connection:
        source_now = connection.execute(
            text("SELECT CURRENT_TIMESTAMP")
        ).scalar_one()

    if table_name in FULL_LOAD_TABLES:
        updated_after = None
        load_type = "full"

    else:
        stored_watermark = get_watermark(
            warehouse_engine,
            table_name,
        )

        if stored_watermark is not None and stored_watermark > source_now:
            # Recover from a previously saved future watermark.
            updated_after = source_now
            latest_watermark = source_now

            logger.warning(
                "Future watermark detected for %s. "
                "Using source database time instead: %s",
                table_name,
                source_now,
            )
        else:
            updated_after = stored_watermark

        load_type = (
            "incremental"
            if updated_after is not None
            else "initial full"
        )

    logger.info(
        "Starting %s load for %s | Watermark: %s",
        load_type,
        table_name,
        updated_after,
    )

    for chunk in extract_table(
        source_engine,
        table_name,
        updated_after=updated_after,
    ):
        chunk_count = len(chunk)
        extracted_count += chunk_count

        if "updated_at" in chunk.columns and not chunk.empty:
            chunk_watermark = chunk["updated_at"].max()

            if pd.notna(chunk_watermark):
                # Never advance the watermark beyond source database time.
                safe_chunk_watermark = min(
                    chunk_watermark,
                    source_now,
                )

                if (
                    latest_watermark is None
                    or safe_chunk_watermark > latest_watermark
                ):
                    latest_watermark = safe_chunk_watermark

        logger.info(
            "Extracted %s records from %s",
            chunk_count,
            table_name,
        )

        loaded = load_dataframe(
            engine=warehouse_engine,
            table_name=table_name,
            dataframe=chunk,
            primary_key_columns=PRIMARY_KEYS[table_name],
        )

        loaded_count += loaded

        logger.info(
            "Loaded %s records from %s",
            loaded,
            table_name,
        )

    return extracted_count, loaded_count, latest_watermark


def process_table_with_retries(
    source_engine,
    warehouse_engine,
    table_name,
):
    """Process a table with retries and record every attempt."""

    for attempt in range(1, MAX_RETRIES + 1):
        run_id = start_run(warehouse_engine, table_name)

        extracted_count = 0
        loaded_count = 0

        try:
            logger.info(
                "Processing %s | Attempt %s of %s",
                table_name,
                attempt,
                MAX_RETRIES,
            )

            (
                extracted_count,
                loaded_count,
                latest_watermark,
            ) = process_table(
                source_engine,
                warehouse_engine,
                table_name,
            )

            finish_run(
                warehouse_engine,
                run_id,
                "success",
                extracted_count,
                loaded_count,
                table_name=table_name,
                watermark=latest_watermark,
            )

            logger.info(
                "Completed %s | Extracted: %s | Loaded: %s",
                table_name,
                extracted_count,
                loaded_count,
            )

            return

        except Exception as error:
            finish_run(
                warehouse_engine,
                run_id,
                "failed",
                extracted_count,
                loaded_count,
                str(error),
            )

            logger.exception(
                "Failed processing %s on attempt %s of %s",
                table_name,
                attempt,
                MAX_RETRIES,
            )

            if not is_retryable_error(error) or attempt == MAX_RETRIES:
                raise

            delay = 2 ** attempt

            logger.warning(
                "Retrying %s in %s seconds",
                table_name,
                delay,
            )

            time.sleep(delay)


def main():
    """Run the retail data extraction and loading pipeline."""

    logger.info("Starting retail data pipeline")

    source_engine = None
    warehouse_engine = None

    try:
        source_engine = get_official_source_engine()
        warehouse_engine = get_warehouse_engine()

        logger.info("Database connections initialized")

        for table_name in SOURCE_TABLES:
            process_table_with_retries(
                source_engine,
                warehouse_engine,
                table_name,
            )

        logger.info("Retail data pipeline completed successfully")

    except Exception:
        logger.exception("Retail data pipeline failed")
        raise

    finally:
        if source_engine is not None:
            source_engine.dispose()

        if warehouse_engine is not None:
            warehouse_engine.dispose()

        logger.info("Database connections closed")


if __name__ == "__main__":
    main()
