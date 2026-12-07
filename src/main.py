
from src.db import get_warehouse_engine
from src.extract import SOURCE_TABLES, get_source_engine, extract_table
from src.logger import get_logger
from src.load import load_dataframe


logger = get_logger("retail_pipeline")


def main():
    """Run the retail data ingestion pipeline."""

    logger.info("Starting retail data pipeline")

    source_engine = None
    warehouse_engine = None

    try:
        source_engine = get_source_engine()
        warehouse_engine = get_warehouse_engine()

        logger.info("Database connections initialized")

        for table_name in SOURCE_TABLES:
            logger.info("Starting extraction: %s", table_name)

            extracted_count = 0
            loaded_count = 0

            # Extract records in chunks.
            for chunk in extract_table(
                source_engine,
                table_name,
            ):
                extracted_count += len(chunk)

                # Primary keys will be configured after
                # inspecting the actual source schema.
                logger.info(
                    "Extracted %s records from %s",
                    len(chunk),
                    table_name,
                )

            logger.info(
                "Extraction completed for %s: %s records",
                table_name,
                extracted_count,
            )

            logger.info(
                "Loading configuration for %s is pending "
                "source primary-key inspection",
                table_name,
            )

        logger.info("Pipeline execution completed")

    except Exception:
        logger.exception("Pipeline execution failed")
        raise

    finally:
        if source_engine is not None:
            source_engine.dispose()

        if warehouse_engine is not None:
            warehouse_engine.dispose()

        logger.info("Database connections closed")


if __name__ == "__main__":
    main()
